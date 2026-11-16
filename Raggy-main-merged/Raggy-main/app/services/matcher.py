"""Matcher: ranks precedents for a user's requirements.

Pipeline per precedent:
  1. hard filters (budget and hosting must be satisfiable)  -> else excluded
  2. compatibility engine run on the precedent's stack against the USER's requirements
     -> blockers exclude it, warnings lower its score and are shown to the user
  3. soft score from data_type / scale / latency / budget fit, optionally blended with
     a use-case text similarity supplied by the caller (embeddings come in a later step)
  4. multiplied by an evidence weight, so measured results outrank self-described stacks

Pure functions: no DB, no network. Tune behaviour through MatchWeights.
"""
from dataclasses import dataclass, field
from typing import Any, Mapping

from app.schemas.catalog import ComponentSpec, RuleSpec
from app.schemas.precedent import EVIDENCE_LEVELS
from app.services.compatibility import Finding, evaluate, stack_from_names

BUDGET_ORDER = {"free": 0, "low": 1, "enterprise": 2}
SCALE_ORDER = {"small": 0, "medium": 1, "large": 2}
LATENCY_ORDER = {"realtime": 0, "interactive": 1, "batch": 2}


@dataclass(frozen=True)
class MatchWeights:
    data_type: float = 0.30
    scale: float = 0.25
    latency: float = 0.25
    budget: float = 0.20
    similarity_blend: float = 0.30          # share of final base score taken from text similarity
    warning_penalty: float = 0.05           # multiplicative-ish: subtracted per warning...
    warning_penalty_cap: float = 0.20       # ...up to this total
    evidence: Mapping[str, float] = field(default_factory=lambda: {
        "reported_results": 1.0,
        "reference_implementation": 0.85,
        "self_described": 0.70,
    })


DEFAULT_WEIGHTS = MatchWeights()


@dataclass(frozen=True)
class Requirements:
    data_type: str
    scale: str
    latency_need: str
    budget_tier: str
    hosting: str

    def as_dict(self) -> dict[str, str]:
        return {"data_type": self.data_type, "scale": self.scale,
                "latency_need": self.latency_need, "budget_tier": self.budget_tier,
                "hosting": self.hosting}


@dataclass(frozen=True)
class PrecedentView:
    """The slice of a precedent the matcher needs. Decoupled from the ORM on purpose."""
    id: int | str
    title: str
    data_type: str
    scale: str
    latency_need: str
    budget_tier: str
    hosting: str
    components: Mapping[str, str]
    evidence_level: str
    source_url: str

    @classmethod
    def from_orm(cls, p: Any) -> "PrecedentView":
        return cls(
            id=p.id, title=p.title, data_type=p.data_type, scale=p.scale,
            latency_need=p.latency_need, budget_tier=p.budget_tier, hosting=p.hosting,
            components={pc.component.category: pc.component.name for pc in p.components},
            evidence_level=(p.results or {}).get("evidence_level", "self_described"),
            source_url=p.source_url,
        )

    @classmethod
    def from_seed(cls, seed: Any, id: int | str | None = None) -> "PrecedentView":
        return cls(
            id=id if id is not None else seed.title, title=seed.title,
            data_type=seed.data_type, scale=seed.scale, latency_need=seed.latency_need,
            budget_tier=seed.budget_tier, hosting=seed.hosting,
            components=dict(seed.components),
            evidence_level=seed.results.get("evidence_level", "self_described"),
            source_url=seed.source_url,
        )


@dataclass(frozen=True)
class Match:
    precedent: PrecedentView
    score: float
    breakdown: Mapping[str, float]
    warnings: tuple[Finding, ...]


@dataclass(frozen=True)
class Excluded:
    precedent: PrecedentView
    reason: str


@dataclass
class MatchResult:
    matches: list[Match]
    excluded: list[Excluded]


def _hosting_ok(user: str, precedent: str) -> bool:
    if user == "hybrid":
        return True
    if user == "local":
        return precedent == "local"
    return precedent in ("cloud", "hybrid")  # user == "cloud"


def hard_filter(p: PrecedentView, req: Requirements) -> str | None:
    """Return a reason string if the precedent can never apply, else None."""
    if BUDGET_ORDER[p.budget_tier] > BUDGET_ORDER[req.budget_tier]:
        return f"needs budget tier '{p.budget_tier}', you have '{req.budget_tier}'"
    if not _hosting_ok(req.hosting, p.hosting):
        return f"is {p.hosting}-hosted, you need {req.hosting}"
    return None


def _ordinal_fit(order: Mapping[str, int], a: str, b: str) -> float:
    d = abs(order[a] - order[b])
    return {0: 1.0, 1: 0.5}.get(d, 0.0)


def _soft_breakdown(p: PrecedentView, req: Requirements) -> dict[str, float]:
    if p.data_type == req.data_type:
        dt = 1.0
    elif "mixed" in (p.data_type, req.data_type):
        dt = 0.5
    else:
        dt = 0.0
    budget = 1.0 if p.budget_tier == req.budget_tier else 0.6  # cheaper than needed still fits
    return {
        "data_type": dt,
        "scale": _ordinal_fit(SCALE_ORDER, p.scale, req.scale),
        "latency": _ordinal_fit(LATENCY_ORDER, p.latency_need, req.latency_need),
        "budget": budget,
    }


def score_precedent(
    p: PrecedentView, req: Requirements, warnings: int,
    similarity: float | None, w: MatchWeights,
) -> tuple[float, dict[str, float]]:
    parts = _soft_breakdown(p, req)
    base = (parts["data_type"] * w.data_type + parts["scale"] * w.scale
            + parts["latency"] * w.latency + parts["budget"] * w.budget)
    base /= (w.data_type + w.scale + w.latency + w.budget)
    if similarity is not None:
        sim = max(0.0, min(1.0, similarity))
        parts["similarity"] = sim
        base = (1 - w.similarity_blend) * base + w.similarity_blend * sim
    penalty = min(w.warning_penalty * warnings, w.warning_penalty_cap)
    evidence_mult = w.evidence.get(p.evidence_level, w.evidence["self_described"])
    parts["evidence"] = evidence_mult
    parts["warning_penalty"] = penalty
    return max(0.0, (base - penalty)) * evidence_mult, parts


def match(
    precedents: list[PrecedentView],
    req: Requirements,
    catalog: Mapping[str, list[ComponentSpec]],
    rules: list[RuleSpec],
    similarity: Mapping[int | str, float] | None = None,
    limit: int = 5,
    weights: MatchWeights = DEFAULT_WEIGHTS,
) -> MatchResult:
    """`similarity` maps precedent id -> 0..1 use-case text similarity, if available."""
    matches: list[Match] = []
    excluded: list[Excluded] = []
    for p in precedents:
        reason = hard_filter(p, req)
        if reason:
            excluded.append(Excluded(p, reason))
            continue
        try:
            stack = stack_from_names(catalog, p.components)
        except KeyError as e:
            excluded.append(Excluded(p, f"data problem: {e.args[0]}"))
            continue
        report = evaluate(stack, req.as_dict(), rules)
        if report.blocked:
            excluded.append(Excluded(p, "violates a rule for your requirements: "
                                        + "; ".join(f.message for f in report.blockers)))
            continue
        sim = None if similarity is None else similarity.get(p.id)
        score, parts = score_precedent(p, req, len(report.warnings), sim, weights)
        matches.append(Match(p, round(score, 4), parts, tuple(report.warnings)))
    matches.sort(key=lambda m: (-m.score, str(m.precedent.id)))
    return MatchResult(matches[:limit], excluded)
