"""Need a Postgres with pgvector (TEST_DATABASE_URL), else they skip."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app.core.config import settings
from app.db.models import CacheEntry
from app.repositories import cache_repo, precedent_repo
from app.services import cache, similarity
from app.services.embedding_index import embed_precedents
from tests.fakes import HashEmbedder


# ---------- cache ----------

def test_put_get_roundtrip_and_upsert(db):
    cache_repo.put(db, "k1", "explanation", {"text": "a"}, 60)
    assert cache_repo.get(db, "k1") == {"text": "a"}
    cache_repo.put(db, "k1", "explanation", {"text": "b"}, 60)       # same key again: replaced
    assert cache_repo.get(db, "k1") == {"text": "b"}
    assert db.query(CacheEntry).count() == 1
    assert cache_repo.get(db, "missing") is None


def test_expired_entries_are_invisible_and_purgeable(db):
    cache_repo.put(db, "old", "embedding", {"v": [1]}, 60)
    cache_repo.put(db, "new", "embedding", {"v": [2]}, 60)
    db.execute(text("update cache_entries set expires_at = :t where key = 'old'"),
               {"t": datetime.now(timezone.utc) - timedelta(seconds=1)})
    assert cache_repo.get(db, "old") is None and cache_repo.get(db, "new")
    assert cache_repo.purge_expired(db) == 1
    assert db.query(CacheEntry).count() == 1


def test_cache_service_can_be_switched_off(db, monkeypatch):
    monkeypatch.setattr(settings, "CACHE_ENABLED", False)
    cache.put(db, "k", "explanation", {"x": 1}, 60)
    assert cache.get(db, "k") is None
    monkeypatch.setattr(settings, "CACHE_ENABLED", True)
    assert cache.get(db, "k") is None                    # and nothing was written while off


def test_cache_failures_never_raise_and_keep_the_outer_transaction(db, monkeypatch):
    """A broken cache table must not break the request or roll back the caller's work."""
    precedent_repo.list_all(db)                          # session is usable
    cache.put(db, "ok", "explanation", {"x": 1}, 60)
    with monkeypatch.context() as m:
        m.setattr(cache_repo, "put", lambda *a, **k: db.execute(text("select * from no_such_table")))
        cache.put(db, "bad", "explanation", {"x": 1}, 60)    # swallowed
        m.setattr(cache_repo, "get", lambda *a, **k: db.execute(text("select * from no_such_table")))
        assert cache.get(db, "bad") is None                  # swallowed
    assert cache.get(db, "ok") == {"x": 1}               # earlier work survived the failures


def test_make_key_separates_parts():
    assert cache.make_key("ab", "c") != cache.make_key("a", "bc")
    assert cache.make_key("a", "b") == cache.make_key("a", "b") and len(cache.make_key("a")) == 64


# ---------- similarity ----------

def test_calibrate():
    assert similarity.calibrate(1.0, 0.5) == 1.0
    assert similarity.calibrate(0.75, 0.5) == pytest.approx(0.5)
    assert similarity.calibrate(0.4, 0.5) == 0.0 and similarity.calibrate(-1, 0.5) == 0.0
    assert similarity.calibrate(0.9, 1.0) == 0.0         # degenerate floor does not divide by zero


def test_embed_precedents_stores_vectors_only_for_missing_ones(api):
    n = embed_precedents(api.db, api.embedder)
    assert n == 6 and api.embedder.calls == 1
    assert embed_precedents(api.db, api.embedder) == 0   # idempotent
    assert len(precedent_repo.list_all(api.db)[0].use_case_embedding) == 384
    assert embed_precedents(api.db, api.embedder, only_missing=False) == 6


def test_vector_similarity_ranks_the_matching_use_case_first(api):
    embed_precedents(api.db, api.embedder)
    rows = precedent_repo.list_all(api.db)
    target = next(p for p in rows if p.title.startswith("rawrag"))
    vec = api.embedder.embed([target.use_case])[0]
    raw = precedent_repo.similarities(api.db, vec)
    assert max(raw, key=raw.get) == target.id and raw[target.id] == pytest.approx(1.0, abs=1e-6)


def test_use_case_similarity_fills_missing_with_median_and_reports_none_when_empty(api):
    ids = [p.id for p in precedent_repo.list_all(api.db)]
    assert similarity.use_case_similarity(api.db, api.embedder, "anything", ids) is None  # nothing embedded
    embed_precedents(api.db, api.embedder)
    api.db.execute(text("update precedents set use_case_embedding = null where id = :i"), {"i": ids[0]})
    res = similarity.use_case_similarity(api.db, api.embedder, "local notes", ids)
    assert res.filled == 1 and set(res.by_id) == set(ids)
    others = sorted(v for i, v in res.by_id.items() if i != ids[0])
    assert res.by_id[ids[0]] == pytest.approx(others[len(others) // 2] if len(others) % 2
                                              else sum(others[len(others)//2-1:len(others)//2+1]) / 2)
    assert all(0 <= v <= 1 for v in res.by_id.values())


def test_query_embeddings_are_cached(api):
    similarity.embed_query(api.db, api.embedder, "Local   notes  RAG")
    similarity.embed_query(api.db, api.embedder, "local notes rag")      # same after normalising
    assert api.embedder.calls == 1
    similarity.embed_query(api.db, api.embedder, "something else")
    assert api.embedder.calls == 2
