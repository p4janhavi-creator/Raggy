import json

from app.schemas.precedent import EVIDENCE_LEVELS
from app.services.catalog import DATA_DIR


def test_evidence_levels_are_exactly_the_documented_three():
    assert EVIDENCE_LEVELS == ("reported_results", "reference_implementation", "self_described")


def test_candidate_evidence_levels_match_what_was_reviewed():
    expected = {
        "AutoRAG": "reported_results",
        "Anthropic": "reported_results",
        "Supabase": "reference_implementation",
        "askme": "reference_implementation",
        "rawrag": "self_described",
        "Thomson": "self_described",
    }
    raw = json.loads((DATA_DIR / "precedents.candidates.json").read_text())["precedents"]
    got = {k: next(e["results"]["evidence_level"] for e in raw if e["title"].startswith(k))
           for k in expected}
    assert got == expected
