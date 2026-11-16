from typing import Any, Literal

from pydantic import BaseModel, field_validator, model_validator

from app.schemas.catalog import CATEGORIES

DataType = Literal["pdf_docs", "web_pages", "code", "tabular", "chat_logs", "mixed"]
Scale = Literal["small", "medium", "large"]
LatencyNeed = Literal["realtime", "interactive", "batch"]
BudgetTier = Literal["free", "low", "enterprise"]
Hosting = Literal["local", "cloud", "hybrid"]
SourceType = Literal["paper", "repo", "blog", "docs"]

# Stored as results["evidence_level"] so no DB migration is needed.
#   reported_results         the source reports measured outcomes
#   reference_implementation a documented/recommended stack with no outcomes
#   self_described           a project describing its own stack, no outcomes
EVIDENCE_LEVELS = ("reported_results", "reference_implementation", "self_described")


class PrecedentSeed(BaseModel):
    title: str
    use_case: str
    data_type: DataType
    scale: Scale
    latency_need: LatencyNeed
    budget_tier: BudgetTier
    hosting: Hosting
    components: dict[str, str]
    results: dict[str, Any] = {}
    source_url: str
    source_type: SourceType = "blog"

    @field_validator("source_url")
    @classmethod
    def source_must_be_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("source_url must be a real http(s) URL")
        return v

    @model_validator(mode="after")
    def no_placeholders_and_valid_components(self):
        for field in ("title", "use_case", "source_url"):
            if "TODO" in getattr(self, field):
                raise ValueError(f"{field} still contains a TODO placeholder")
        if self.results.get("evidence_level") not in EVIDENCE_LEVELS:
            raise ValueError(f"results.evidence_level must be one of {EVIDENCE_LEVELS}")
        bad = set(self.components) - set(CATEGORIES)
        if bad:
            raise ValueError(f"unknown component categories: {sorted(bad)}")
        if len(self.components) < 2:
            raise ValueError("a precedent must list at least 2 components")
        return self
