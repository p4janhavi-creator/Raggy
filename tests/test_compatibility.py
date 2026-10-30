import json

import pytest

from app.schemas.precedent import PrecedentSeed
from app.services.catalog import DATA_DIR, load_components, load_rules
from app.services.compatibility import evaluate, stack_from_names

CATALOG = load_components()
RULES = load_rules()


def check(names: dict, **req):
    return evaluate(stack_from_names(CATALOG, names), req, RULES)


def ids(findings):
    return {f.rule_id for f in findings}


def test_clean_free_local_stack_has_no_findings():
    r = check(
        {"chunker": "recursive_character", "embedder": "bge-small-en-v1.5",
         "vector_store": "chroma", "retriever": "dense", "reranker": "none",
         "llm": "llama-3.2-3b-ollama"},
        budget_tier="free", hosting="local", latency_need="interactive",
    )
    assert r.findings == [] and not r.blocked


def test_chunk_larger_than_embedder_window_blocks():
    r = check({"chunker": "fixed_size", "embedder": "all-MiniLM-L6-v2"})  # 512 > 256
    assert r.blocked and "chunk-fits-embedder-window" in ids(r.blockers)


def test_dimension_over_index_limit_blocks_when_not_reducible():
    r = check({"embedder": "nomic-embed-text", "vector_store": "pgvector"})  # 768 fits
    assert not r.blocked
    # bge-base is 768 as well; force a failing case with a hand-made stack
    from app.services.compatibility import StackComponent
    stack = {"embedder": StackComponent("big", {"dim": 4096}),
             "vector_store": StackComponent("pgvector", {"max_index_dim": 2000})}
    assert evaluate(stack, {}, RULES).blocked


def test_reducible_embedder_is_downgraded_to_warning_not_blocked():
    r = check({"embedder": "openai-text-embedding-3-large", "vector_store": "pgvector"})
    assert not r.blocked
    (w,) = [f for f in r.warnings if f.rule_id == "embedder-dim-fits-index"]
    assert "Shorten the embedding output dimension" in w.message


def test_free_budget_blocks_paid_and_warns_freemium():
    r = check({"embedder": "openai-text-embedding-3-small", "vector_store": "qdrant"},
              budget_tier="free", hosting="cloud")
    assert "free-budget-forbids-paid" in ids(r.blockers)
    assert "free-budget-freemium-rate-limits" in ids(r.warnings)


def test_local_hosting_blocks_api_components():
    r = check({"vector_store": "pinecone", "embedder": "bge-small-en-v1.5"}, hosting="local")
    assert [f.components for f in r.blockers] == [("pinecone",)]


def test_either_hosting_is_allowed_locally():
    assert not check({"vector_store": "pgvector"}, hosting="local").blocked


def test_realtime_warnings():
    r = check({"reranker": "bge-reranker-v2-m3", "retriever": "multi_query"},
              latency_need="realtime")
    assert ids(r.warnings) == {"realtime-slow-reranker", "realtime-extra-llm-call"}
    assert not r.blocked


def test_missing_attributes_never_create_findings():
    # faiss has no max_index_dim; contextual_chunks has no default_chunk_tokens
    r = check({"embedder": "bge-m3", "vector_store": "faiss", "chunker": "contextual_chunks"})
    assert r.findings == []


def test_requirements_that_do_not_match_trigger_nothing():
    r = check({"embedder": "openai-text-embedding-3-small"}, budget_tier="enterprise", hosting="cloud")
    assert r.findings == []


def test_blockers_sort_before_warnings():
    r = check({"embedder": "openai-text-embedding-3-small", "vector_store": "qdrant"},
              budget_tier="free", hosting="cloud")
    assert [f.severity for f in r.findings] == ["block", "warn"]


def test_unknown_component_name_raises():
    with pytest.raises(KeyError):
        stack_from_names(CATALOG, {"embedder": "nope"})


def test_unknown_rule_type_raises():
    from app.schemas.catalog import RuleSpec
    bad = RuleSpec(id="x", description="", severity="warn", type="compare", params={})
    bad = bad.model_copy(update={"type": "mystery"})
    with pytest.raises(ValueError):
        evaluate({}, {}, [bad])


def test_no_candidate_precedent_blocks_against_its_own_profile():
    """Data-quality check: a real stack should not violate a block rule for its own requirements."""
    raw = json.loads((DATA_DIR / "precedents.candidates.json").read_text())
    for entry in raw["precedents"]:
        p = PrecedentSeed(**entry)
        report = evaluate(
            stack_from_names(CATALOG, p.components),
            {"budget_tier": p.budget_tier, "hosting": p.hosting,
             "latency_need": p.latency_need, "scale": p.scale, "data_type": p.data_type},
            RULES,
        )
        assert not report.blocked, (p.title, [f.message for f in report.blockers])


def test_freemium_warning_skipped_when_everything_runs_locally():
    stack = {"vector_store": "qdrant", "embedder": "bge-m3"}
    assert check(stack, budget_tier="free", hosting="local").findings == []
    assert "free-budget-freemium-rate-limits" in ids(check(stack, budget_tier="free", hosting="cloud").warnings)
    # unknown hosting must not trigger a not_equals rule
    assert check(stack, budget_tier="free").findings == []
