import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from starlette.requests import Request

from app.core.config import settings
from app.core.ratelimit import SlidingWindowLimiter, client_key, reset_limiters
from app.main import app, create_app

FREE_LOCAL = {"data_type": "mixed", "scale": "small", "latency_need": "interactive",
              "budget_tier": "free", "hosting": "local"}


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


# ---------- limiter ----------

def test_allows_up_to_limit_then_blocks_with_retry_after():
    clock = Clock()
    lim = SlidingWindowLimiter(3, 60, clock)
    assert [lim.check("a")[0] for _ in range(3)] == [True] * 3
    ok, retry = lim.check("a")
    assert not ok and retry == pytest.approx(60)
    clock.t += 45
    ok, retry = lim.check("a")
    assert not ok and retry == pytest.approx(15)


def test_window_slides_and_keys_are_independent():
    clock = Clock()
    lim = SlidingWindowLimiter(2, 60, clock)
    lim.check("a"); clock.t += 30; lim.check("a")
    assert lim.check("b")[0]                      # other client unaffected
    clock.t += 31                                  # first hit has aged out, second has not
    assert lim.check("a")[0] and not lim.check("a")[0]


def test_blocked_requests_do_not_extend_the_block():
    clock = Clock()
    lim = SlidingWindowLimiter(1, 60, clock)
    lim.check("a")
    for _ in range(50):
        clock.t += 1
        lim.check("a")
    clock.t += 10
    assert lim.check("a")[0]                       # 61s after the only recorded hit


def test_zero_limit_means_unlimited():
    lim = SlidingWindowLimiter(0)
    assert all(lim.check("a")[0] for _ in range(1000))


def test_memory_is_bounded_by_max_keys():
    clock = Clock()
    lim = SlidingWindowLimiter(5, 60, clock, max_keys=100)
    for i in range(1000):
        lim.check(f"ip{i}")
    assert len(lim._hits) <= 100


def request_with(headers: dict, host="9.9.9.9") -> Request:
    return Request({"type": "http", "headers": [(k.encode(), v.encode()) for k, v in headers.items()],
                    "client": (host, 1234)})


def test_client_key_ignores_forwarded_for_unless_proxies_are_trusted(monkeypatch):
    r = request_with({"x-forwarded-for": "6.6.6.6, 1.2.3.4"})
    monkeypatch.setattr(settings, "TRUSTED_PROXY_HOPS", 0)
    assert client_key(r) == "9.9.9.9"
    monkeypatch.setattr(settings, "TRUSTED_PROXY_HOPS", 1)
    assert client_key(r) == "1.2.3.4"              # the entry our proxy appended, not the forged one
    monkeypatch.setattr(settings, "TRUSTED_PROXY_HOPS", 2)
    assert client_key(r) == "6.6.6.6"
    monkeypatch.setattr(settings, "TRUSTED_PROXY_HOPS", 3)
    assert client_key(r) == "9.9.9.9"              # header shorter than expected: fall back


# ---------- through the API (no DB needed: 429 fires before any handler body) ----------

def test_recommend_is_limited_per_client_and_health_is_exempt(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_RECOMMEND_PER_MINUTE", 2)
    monkeypatch.setattr(settings, "RATE_LIMIT_GENERAL_PER_MINUTE", 1)
    reset_limiters()
    c = TestClient(app, raise_server_exceptions=False)
    # invalid bodies still count: the limit protects the endpoint before validation runs
    assert [c.post("/recommend", json={}).status_code for _ in range(2)] == [422, 422]
    r = c.post("/recommend", json={})
    assert r.status_code == 429
    assert r.json()["error"] == "rate_limited" and int(r.headers["Retry-After"]) >= 1
    assert all(c.get("/health").status_code == 200 for _ in range(5))


def test_general_limit_covers_catalog_routes(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_GENERAL_PER_MINUTE", 1)
    reset_limiters()
    c = TestClient(app, raise_server_exceptions=False)
    c.get("/components")                           # may be 200 or a DB error; either way it counts
    assert c.get("/components").status_code == 429
    assert c.get("/precedents/1").status_code == 429


# ---------- error shapes ----------

def test_unknown_route_and_wrong_method_use_the_error_shape():
    c = TestClient(app)
    r = c.get("/nope")
    assert r.status_code == 404 and r.json()["error"] == "not_found" and r.headers["X-Request-ID"]
    r = c.get("/recommend")
    assert r.status_code == 405 and r.json()["error"] == "method_not_allowed"


def test_validation_errors_list_fields_and_never_echo_input():
    c = TestClient(app)
    r = c.post("/recommend", json={**FREE_LOCAL, "scale": "SECRET-VALUE", "limit": 99})
    body = r.json()
    assert r.status_code == 422 and body["error"] == "validation_error"
    assert {d["field"] for d in body["details"]} == {"scale", "limit"}
    assert "SECRET-VALUE" not in r.text


def test_use_case_length_is_capped():
    r = TestClient(app).post("/recommend", json={**FREE_LOCAL, "use_case": "x" * 1001})
    assert r.status_code == 422


_boom = APIRouter()


@_boom.get("/_test/boom")
def _boom_route():
    raise RuntimeError("secret internal detail")


@_boom.get("/_test/db")
def _db_route():
    from sqlalchemy.exc import OperationalError
    raise OperationalError("select 1", {}, Exception("password=hunter2 at db.internal"))


def _app_with_boom():
    fresh = create_app()          # a separate app, so the shared one never gets test-only routes
    fresh.include_router(_boom)
    return fresh


def test_unexpected_errors_return_500_without_internals():
    c = TestClient(_app_with_boom(), raise_server_exceptions=False)
    r = c.get("/_test/boom")
    body = r.json()
    assert r.status_code == 500 and body["error"] == "internal_error"
    assert "secret" not in r.text and body["request_id"]


def test_database_errors_return_503_without_internals():
    r = TestClient(_app_with_boom(), raise_server_exceptions=False).get("/_test/db")
    assert r.status_code == 503 and r.json()["error"] == "database_unavailable"
    assert "hunter2" not in r.text and "internal" not in r.json()["message"]
