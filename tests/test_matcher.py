import json
from types import SimpleNamespace

from app.schemas.precedent import PrecedentSeed
from app.services.catalog import DATA_DIR, load_components, load_rules
from app.services.matcher import (MatchWeights, PrecedentView, Requirements, hard_filter, match)

CATALOG, RULES = load_components(), load_rules()


def candidates():
    raw = json.loads((DATA_DIR / "precedents.candidates.json").read_text())
    return [PrecedentView.from_seed(PrecedentSeed(**e)) for e in raw["precedents"]]


def view(**kw):
    base = dict(id="p", title="p", data_type="mixed", scale="small", latency_need="interactive",
                budget_tier="free", hosting="local",
                components={"embedder": "bge-small-en-v1.5", "vector_store": "chroma"},
                evidence_level="reported_results", source_url="https://example.com")
    base.update(kw)
    return PrecedentView(**base)


def run(precedents, req, **kw):
    return match(precedents, req, CATALOG, RULES, **kw)


FREE_LOCAL = Requirements("mixed", "small", "interactive", "free", "local")


def test_free_local_user_only_gets_free_local_precedents():
    res = run(candidates(), FREE_LOCAL)
    titles = {m.precedent.title.split(" (")[0].split(":")[0] for m in res.matches}
    assert titles == {"askme", "rawrag"}
    assert len(res.excluded) == 4
    assert all("budget" in e.reason or "hosted" in e.reason for e in res.excluded)


def test_cloud_paid_user_excludes_local_precedents():
    res = run(candidates(), Requirements("pdf_docs", "small", "batch", "low", "cloud"))
    names = [m.precedent.title for m in res.matches]
    assert names and names[0].startswith("AutoRAG")          # same data type, scale, latency
    assert not any("askme" in n or "rawrag" in n for n in names)


def test_hybrid_user_accepts_any_hosting():
    assert hard_filter(view(hosting="cloud"), Requirements("mixed", "small", "interactive", "free", "hybrid")) is None


def test_hard_filter_budget_direction():
    assert hard_filter(view(budget_tier="free"), Requirements("mixed", "small", "interactive", "enterprise", "local")) is None
    assert "budget" in hard_filter(view(budget_tier="low"), FREE_LOCAL)


def test_evidence_level_breaks_ties():
    a = view(id="a", evidence_level="self_described")
    b = view(id="b", evidence_level="reported_results")
    res = run([a, b], FREE_LOCAL)
    assert [m.precedent.id for m in res.matches] == ["b", "a"]
    assert res.matches[0].score > res.matches[1].score


def test_better_profile_fit_ranks_higher():
    near = view(id="near", data_type="mixed", scale="small")
    far = view(id="far", data_type="code", scale="large", latency_need="batch")
    assert run([far, near], FREE_LOCAL).matches[0].precedent.id == "near"


def test_similarity_can_reorder():
    a = view(id="a", data_type="code")      # worse profile fit
    b = view(id="b", data_type="mixed")
    req = Requirements("mixed", "small", "interactive", "free", "local")
    without = run([a, b], req).matches[0].precedent.id
    with_sim = run([a, b], req, similarity={"a": 1.0, "b": 0.0},
                   weights=MatchWeights(similarity_blend=0.9)).matches[0].precedent.id
    assert without == "b" and with_sim == "a"


def test_warnings_lower_score_and_are_reported():
    clean = view(id="clean")
    warned = view(id="warned", hosting="cloud",
                  components={"embedder": "bge-small-en-v1.5", "vector_store": "qdrant"})  # freemium
    res = run([warned, clean], Requirements("mixed", "small", "interactive", "free", "hybrid"))
    by_id = {m.precedent.id: m for m in res.matches}
    assert by_id["warned"].warnings and not by_id["clean"].warnings
    assert by_id["warned"].score < by_id["clean"].score


def test_rule_blockers_exclude_with_reason():
    bad = view(id="bad", components={"embedder": "all-MiniLM-L6-v2", "chunker": "fixed_size"})
    res = run([bad], FREE_LOCAL)
    assert not res.matches and "chunk" in res.excluded[0].reason.lower()


def test_unknown_component_is_excluded_not_a_crash():
    res = run([view(components={"embedder": "does-not-exist"})], FREE_LOCAL)
    assert not res.matches and "data problem" in res.excluded[0].reason


def test_limit_and_deterministic_order():
    ps = [view(id=str(i)) for i in range(8)]
    res = run(ps, FREE_LOCAL, limit=3)
    assert [m.precedent.id for m in res.matches] == ["0", "1", "2"]


def test_from_orm_reads_components_and_evidence():
    comp = lambda cat, name: SimpleNamespace(component=SimpleNamespace(category=cat, name=name))
    orm = SimpleNamespace(id=7, title="t", data_type="code", scale="small", latency_need="batch",
                          budget_tier="free", hosting="local", source_url="https://x",
                          results={"evidence_level": "reported_results"},
                          components=[comp("embedder", "bge-m3"), comp("vector_store", "qdrant")])
    v = PrecedentView.from_orm(orm)
    assert v.components == {"embedder": "bge-m3", "vector_store": "qdrant"}
    assert v.evidence_level == "reported_results"
    orm.results = {}
    assert PrecedentView.from_orm(orm).evidence_level == "self_described"
