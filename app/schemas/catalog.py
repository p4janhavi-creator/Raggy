from typing import Any, Literal

from pydantic import BaseModel, Field

Category = Literal["chunker", "embedder", "vector_store", "retriever", "reranker", "llm"]
CATEGORIES: tuple[str, ...] = (
    "chunker", "embedder", "vector_store", "retriever", "reranker", "llm",
)


class ComponentSpec(BaseModel):
    name: str
    description: str
    attributes: dict[str, Any]


class RuleSpec(BaseModel):
    id: str
    description: str
    severity: Literal["block", "warn"]
    type: Literal["compare", "forbid_when"]
    params: dict[str, Any] = Field(default_factory=dict)
