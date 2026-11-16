import json

from app.repositories import component_repo, precedent_repo
from app.schemas.precedent import PrecedentSeed
from app.services import catalog, seeding


def test_seed_components_is_idempotent(db):
    first = seeding.seed_all(db)
    total = sum(len(v) for v in catalog.load_components().values())
    assert first.components_created == total

    second = seeding.seed_all(db)
    assert second.components_created == 0
    assert second.components_updated == 0
    assert len(component_repo.list_all(db)) == total


def test_component_filter_by_category(db):
    seeding.seed_all(db)
    stores = component_repo.list_all(db, "vector_store")
    assert stores and all(c.category == "vector_store" for c in stores)
    assert component_repo.get_by_name(db, "vector_store", "pgvector").attributes["max_index_dim"] == 2000


def _sample_seed() -> PrecedentSeed:
    return PrecedentSeed(
        title="Test stack", use_case="A test use case.", data_type="pdf_docs", scale="small",
        latency_need="interactive", budget_tier="free", hosting="cloud",
        components={"embedder": "bge-small-en-v1.5", "vector_store": "pgvector"},
        results={"evidence_level": "self_described", "note": "unit test"}, source_url="https://example.com/test",
    )


def test_precedent_roundtrip_and_embedding(db):
    seeding.seed_all(db)
    ids = {(c.category, c.name): c.id for c in component_repo.list_all(db)}
    p = precedent_repo.create_from_seed(db, _sample_seed(), ids)

    assert precedent_repo.exists(db, "Test stack", "https://example.com/test")
    assert {pc.component.name for pc in p.components} == {"bge-small-en-v1.5", "pgvector"}

    precedent_repo.set_embedding(db, p.id, [0.1] * 384)
    db.expire_all()
    assert len(precedent_repo.get(db, p.id).use_case_embedding) == 384


def test_seed_rejects_unknown_component(db, tmp_path, monkeypatch):
    bad = {"precedents": [json.loads(_sample_seed().model_dump_json()) | {"components": {"embedder": "nope", "llm": "x"}}]}
    f = tmp_path / "seed.json"
    f.write_text(json.dumps(bad))
    monkeypatch.setattr(seeding, "load_precedent_seed", lambda: catalog.load_precedent_seed(f))
    import pytest
    with pytest.raises(seeding.SeedError):
        seeding.seed_all(db)
