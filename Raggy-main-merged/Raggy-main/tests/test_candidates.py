"""Candidate precedents must at least parse and reference real catalog components,
so verified entries can be moved into precedents.seed.json without surprises."""
import json

from app.services.catalog import DATA_DIR, load_components
from app.schemas.precedent import PrecedentSeed


def test_candidates_parse_and_reference_catalog():
    raw = json.loads((DATA_DIR / "precedents.candidates.json").read_text())
    catalog = {cat: {c.name for c in items} for cat, items in load_components().items()}
    assert raw["precedents"]
    for entry in raw["precedents"]:
        p = PrecedentSeed(**entry)
        for cat, name in p.components.items():
            assert name in catalog[cat], f"{p.title}: {cat}={name} missing from catalog"
