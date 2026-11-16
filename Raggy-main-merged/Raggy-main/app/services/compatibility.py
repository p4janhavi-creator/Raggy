"""Compatibility engine: checks a candidate stack against the rules in rules.yaml.

Pure functions, no DB or network. A stack maps category -> StackComponent.
Rules are data (see data/rules.yaml); this module only interprets them.
"""
import operator
from dataclasses import dataclass, field
from typing import Any, Mapping

from app.schemas.catalog import ComponentSpec, RuleSpec

_OPS = {"<=": operator.le, ">=": operator.ge, "==": operator.eq}
_SEVERITY_ORDER = {"block": 0, "warn": 1}


@dataclass(frozen=True)
class StackComponent:
    name: str
    attributes: Mapping[str, Any]


Stack = Mapping[str, StackComponent]


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str  # "block" | "warn"
    message: str
    components: tuple[str, ...]


@dataclass
class CompatibilityReport:
    findings: list[Finding] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return any(f.severity == "block" for f in self.findings)

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warn"]

    @property
    def blockers(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "block"]


def stack_from_names(
    catalog: Mapping[str, list[ComponentSpec]], names: Mapping[str, str]
) -> dict[str, StackComponent]:
    """Build a Stack from {category: component_name}. Raises KeyError on unknown names."""
    stack: dict[str, StackComponent] = {}
    for category, name in names.items():
        match = next((c for c in catalog.get(category, []) if c.name == name), None)
        if match is None:
            raise KeyError(f"{category}={name!r} is not in the catalog")
        stack[category] = StackComponent(match.name, match.attributes)
    return stack


def _check_compare(rule: RuleSpec, stack: Stack) -> list[Finding]:
    p = rule.params
    left = stack.get(p["left"]["category"])
    right = stack.get(p["right"]["category"])
    if left is None or right is None:
        return []
    lv = left.attributes.get(p["left"]["attr"])
    rv = right.attributes.get(p["right"]["attr"])
    if lv is None or rv is None:
        return []  # unknown facts never produce a violation
    if _OPS[p["op"]](lv, rv):
        return []

    severity, note = rule.severity, ""
    dg = p.get("downgrade_if")
    if dg:
        comp = stack.get(dg["category"])
        if comp is not None and comp.attributes.get(dg["attr"]) == dg["equals"]:
            severity = "warn"
            note = " " + p.get("downgrade_note", "")
    message = (
        f"{rule.description} {left.name} {p['left']['attr']}={lv} "
        f"vs {right.name} {p['right']['attr']}={rv}.{note}"
    )
    return [Finding(rule.id, severity, message, (left.name, right.name))]


def _condition_holds(cond: Mapping[str, Any], requirements: Mapping[str, Any]) -> bool:
    value = requirements.get(cond["field"])
    if "equals" in cond:
        return value == cond["equals"]
    if "not_equals" in cond:
        # an unknown requirement must not trigger a rule
        return value is not None and value != cond["not_equals"]
    raise ValueError(f"condition needs equals or not_equals: {dict(cond)}")


def _check_forbid_when(
    rule: RuleSpec, stack: Stack, requirements: Mapping[str, Any]
) -> list[Finding]:
    p = rule.params
    conditions = p["when"] if isinstance(p["when"], list) else [p["when"]]
    if not all(_condition_holds(c, requirements) for c in conditions):
        return []
    cat, attr, bad = p["component"]["category"], p["component"]["attr"], p["component"]["equals"]
    targets = list(stack.items()) if cat == "any" else (
        [(cat, stack[cat])] if cat in stack else []
    )
    out = []
    for category, comp in targets:
        if comp.attributes.get(attr) == bad:
            msg = f"{rule.description} Offending: {comp.name} ({category}, {attr}={bad})."
            out.append(Finding(rule.id, rule.severity, msg, (comp.name,)))
    return out


def evaluate(
    stack: Stack, requirements: Mapping[str, Any], rules: list[RuleSpec]
) -> CompatibilityReport:
    findings: list[Finding] = []
    for rule in rules:
        if rule.type == "compare":
            findings += _check_compare(rule, stack)
        elif rule.type == "forbid_when":
            findings += _check_forbid_when(rule, stack, requirements)
        else:
            raise ValueError(f"unknown rule type {rule.type!r} in rule {rule.id}")
    findings.sort(key=lambda f: (_SEVERITY_ORDER[f.severity], f.rule_id))
    return CompatibilityReport(findings)
