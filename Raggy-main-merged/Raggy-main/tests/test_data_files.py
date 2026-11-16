import pytest

from app.db.models import ComponentCategory
from app.schemas.catalog import CATEGORIES
from app.services.catalog import load_components, load_precedent_seed, load_rules

COMPARE_OPS = {"<=", ">=", "=="}


def test_categories_match_db_enum():
    assert set(CATEGORIES) == {c.value for c in ComponentCategory}


def test_component_attributes_are_valid_when_known():
    for cat, items in load_components().items():
        names = [c.name for c in items]
        assert len(names) == len(set(names)), f"duplicate names in {cat}"
        for c in items:
            # Missing values mean the source did not establish the attribute.
            # Do not invent cost/hosting metadata just to satisfy the test.
            if "cost_tier" in c.attributes:
                assert c.attributes["cost_tier"] in {"free", "freemium", "paid"}, c.name
            if "hosting" in c.attributes:
                assert c.attributes["hosting"] in {"local", "api", "either"}, c.name


def test_every_category_has_options():
    assert set(load_components()) == set(CATEGORIES)


def test_rules_are_well_formed():
    components = load_components()
    all_attrs = {a for items in components.values() for c in items for a in c.attributes}
    ids = set()
    for r in load_rules():
        assert r.id not in ids, f"duplicate rule id {r.id}"
        ids.add(r.id)
        if r.type == "compare":
            assert r.params["op"] in COMPARE_OPS
            for side in ("left", "right"):
                assert r.params[side]["category"] in CATEGORIES
                assert r.params[side]["attr"] in all_attrs, f"{r.id}: unknown attr"
            relax = r.params.get("relax_if")
            if relax:
                assert relax["category"] in CATEGORIES and relax["attr"] in all_attrs, f"{r.id}: bad relax_if"
        else:
            whens = r.params["when"] if isinstance(r.params["when"], list) else [r.params["when"]]
            for w in whens:
                assert w["field"] in {"budget_tier", "hosting", "latency_need", "scale", "data_type"}
                assert ("equals" in w) != ("not_equals" in w), f"{r.id}: one of equals/not_equals"
            cat = r.params["component"]["category"]
            assert cat == "any" or cat in CATEGORIES
            assert r.params["component"]["attr"] in all_attrs, f"{r.id}: unknown attr"


def test_seed_precedents_reference_real_components():
    components = load_components()
    for p in load_precedent_seed():
        for cat, name in p.components.items():
            assert name in {c.name for c in components[cat]}, f"{p.title}: {cat}={name} not in catalog"


def test_template_is_rejected_until_filled_in():
    from app.services.catalog import DATA_DIR
    with pytest.raises(ValueError):
        load_precedent_seed(DATA_DIR / "precedents.template.json")
