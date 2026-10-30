from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.precedent import BudgetTier, DataType, Hosting, LatencyNeed, Scale


class RecommendRequest(BaseModel):
    data_type: DataType
    scale: Scale
    latency_need: LatencyNeed
    budget_tier: BudgetTier
    hosting: Hosting
    limit: int = Field(default=5, ge=1, le=10)
    # Free text describing the project. Embedded and compared with each precedent's use case,
    # so it can reorder matches; it never overrides the hard filters or compatibility rules.
    use_case: str | None = Field(default=None, max_length=1000)
    explain: bool = True   # set false to skip the LLM and get matches only

    @field_validator("use_case")
    @classmethod
    def blank_means_none(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        return v or None


class FindingOut(BaseModel):
    rule_id: str
    severity: str
    message: str
    components: list[str]


class MatchOut(BaseModel):
    precedent_id: int | str
    title: str
    score: float
    evidence_level: str
    source_url: str
    stack: dict[str, str]
    breakdown: dict[str, float]
    warnings: list[FindingOut]


class ExcludedOut(BaseModel):
    precedent_id: int | str
    title: str
    reason: str


class CitationOut(BaseModel):
    ref: int                      # the [n] used in the explanation text
    precedent_id: int | str
    title: str
    source_url: str


class ExplanationOut(BaseModel):
    text: str
    source: Literal["llm", "template"]   # template = deterministic fallback built from the data
    citations: list[CitationOut]
    cached: bool = False
    attempts: int = 0                    # LLM tries used (0 for template / cache hit)
    note: str | None = None              # why the template was used, when it was


class RecommendResponse(BaseModel):
    requirements: dict[str, str]
    matches: list[MatchOut]
    excluded: list[ExcludedOut]
    note: str | None = None
    similarity_used: bool = False
    notices: list[str] = []              # degradations, e.g. embeddings unavailable
    explanation: ExplanationOut | None = None


class PrecedentOut(BaseModel):
    id: int
    title: str
    use_case: str
    data_type: str
    scale: str
    latency_need: str
    budget_tier: str
    hosting: str
    stack: dict[str, str]
    results: dict[str, Any]
    evidence_level: str
    source_url: str
    source_type: str
