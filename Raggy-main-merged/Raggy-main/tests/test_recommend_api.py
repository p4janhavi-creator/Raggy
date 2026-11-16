"""End-to-end API tests. Need a Postgres with pgvector (TEST_DATABASE_URL), else they skip."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db, get_llm
from app.main import app
from app.services import recommender
from tests.fakes import FakeLLM

FREE_LOCAL = {"data_type": "mixed", "scale": "small", "latency_need": "interactive",
              "budget_tier": "free", "hosting": "local"}


@pytest.fixture()
def client(api):
    """Catalog seeded + the 6 candidate precedents loaded (see conftest.api)."""
    return api.client


def test_recommend_free_local_returns_ranked_matches_and_exclusions(client):
    r = client.post("/recommend", json=FREE_LOCAL)
    assert r.status_code == 200
    body = r.json()
    titles = [m["title"] for m in body["matches"]]
    assert len(titles) == 2 and titles[0].startswith("askme") and titles[1].startswith("rawrag")
    assert body["matches"][0]["score"] > body["matches"][1]["score"]
    assert len(body["excluded"]) == 4 and all(e["reason"] for e in body["excluded"])
    assert body["matches"][0]["stack"]["vector_store"] == "weaviate"
    assert body["matches"][0]["source_url"].startswith("https://")
    assert body["note"] is None


def test_recommend_cloud_pdf_user_gets_autorag_first_with_dim_warning_on_supabase(client):
    body = client.post("/recommend", json={
        "data_type": "pdf_docs", "scale": "small", "latency_need": "batch",
        "budget_tier": "low", "hosting": "cloud"}).json()
    assert body["matches"][0]["title"].startswith("AutoRAG")
    supa = next(m for m in body["matches"] if m["title"].startswith("Supabase"))
    assert any(w["rule_id"] == "embedder-dim-fits-index" for w in supa["warnings"])


def test_recommend_limit_is_applied(client):
    body = client.post("/recommend", json={**FREE_LOCAL, "budget_tier": "enterprise",
                                           "hosting": "hybrid", "limit": 2}).json()
    assert len(body["matches"]) == 2


@pytest.mark.parametrize("bad", [{**FREE_LOCAL, "scale": "huge"}, {**FREE_LOCAL, "limit": 0},
                                 {k: v for k, v in FREE_LOCAL.items() if k != "hosting"}])
def test_recommend_rejects_invalid_input(client, bad):
    assert client.post("/recommend", json=bad).status_code == 422


def test_precedents_list_and_detail(client):
    rows = client.get("/precedents").json()
    assert len(rows) == 6 and all(r["evidence_level"] for r in rows)
    one = client.get(f"/precedents/{rows[0]['id']}").json()
    assert one["stack"] and one["source_url"] and one["use_case"]


def test_precedent_not_found_uses_error_shape(client):
    r = client.get("/precedents/999999")
    assert r.status_code == 404 and r.json()["error"] == "not_found"


def test_empty_database_gives_helpful_note(db):
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_llm] = lambda: FakeLLM()
    try:
        body = TestClient(app).post("/recommend", json=FREE_LOCAL).json()
    finally:
        app.dependency_overrides.clear()
    assert body["matches"] == [] and "No precedents are loaded" in body["note"]


def test_recommender_service_without_db(monkeypatch):
    """The service logic works on any ORM-shaped objects, no database needed."""
    comp = lambda cat, name: SimpleNamespace(component=SimpleNamespace(category=cat, name=name))
    fake = SimpleNamespace(
        id=1, title="fake", use_case="u", data_type="mixed", scale="small",
        latency_need="interactive", budget_tier="free", hosting="local", source_url="https://x",
        source_type="repo", results={"evidence_level": "reported_results"},
        components=[comp("embedder", "bge-small-en-v1.5"), comp("vector_store", "chroma")])
    monkeypatch.setattr(recommender.precedent_repo, "list_all", lambda db: [fake])
    from app.schemas.recommend import RecommendRequest
    out = recommender.recommend(None, RecommendRequest(**FREE_LOCAL))
    assert [m.title for m in out.matches] == ["fake"] and out.matches[0].score == 1.0
