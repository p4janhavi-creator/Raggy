"""Loads and validates the YAML/JSON data files. Pure functions, no DB access."""
import json
from pathlib import Path

import yaml

from app.schemas.catalog import CATEGORIES, ComponentSpec, RuleSpec
from app.schemas.precedent import PrecedentSeed

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_components(path: Path = DATA_DIR / "components.yaml") -> dict[str, list[ComponentSpec]]:
    raw = yaml.safe_load(path.read_text())
    unknown = set(raw) - set(CATEGORIES)
    if unknown:
        raise ValueError(f"unknown categories in components.yaml: {sorted(unknown)}")
    return {cat: [ComponentSpec(**c) for c in items] for cat, items in raw.items()}


def load_rules(path: Path = DATA_DIR / "rules.yaml") -> list[RuleSpec]:
    return [RuleSpec(**r) for r in yaml.safe_load(path.read_text())]


def load_precedent_seed(path: Path = DATA_DIR / "precedents.seed.json") -> list[PrecedentSeed]:
    raw = json.loads(path.read_text())
    return [PrecedentSeed(**p) for p in raw["precedents"]]
