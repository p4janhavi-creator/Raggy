from datetime import datetime
from enum import Enum

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import settings
from app.db.base import Base


class ComponentCategory(str, Enum):
    CHUNKER = "chunker"
    EMBEDDER = "embedder"
    VECTOR_STORE = "vector_store"
    RETRIEVER = "retriever"
    RERANKER = "reranker"
    LLM = "llm"


class Component(Base):
    __tablename__ = "components"
    __table_args__ = (UniqueConstraint("category", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(32), index=True)  # ComponentCategory value
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    # free-form facts the rules engine can read: {"max_dim": 2000, "self_hosted": true, ...}
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)


class PrecedentComponent(Base):
    """Link table: which components a precedent used."""
    __tablename__ = "precedent_components"

    precedent_id: Mapped[int] = mapped_column(
        ForeignKey("precedents.id", ondelete="CASCADE"), primary_key=True
    )
    component_id: Mapped[int] = mapped_column(
        ForeignKey("components.id", ondelete="CASCADE"), primary_key=True
    )

    component: Mapped[Component] = relationship(lazy="joined")


class Precedent(Base):
    __tablename__ = "precedents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(256))
    use_case: Mapped[str] = mapped_column(Text)

    # requirement profile, used for hard filters
    data_type: Mapped[str] = mapped_column(String(64), index=True)       # e.g. "pdf_docs", "code", "tabular"
    scale: Mapped[str] = mapped_column(String(32), index=True)           # small | medium | large
    latency_need: Mapped[str] = mapped_column(String(32), index=True)    # realtime | interactive | batch
    budget_tier: Mapped[str] = mapped_column(String(32), index=True)     # free | low | enterprise
    hosting: Mapped[str] = mapped_column(String(32), index=True)         # local | cloud | hybrid

    results: Mapped[dict] = mapped_column(JSON, default=dict)            # reported metrics, as published
    source_url: Mapped[str] = mapped_column(String(512))                 # required: no unsourced precedents
    source_type: Mapped[str] = mapped_column(String(32), default="blog") # paper | repo | blog | docs

    use_case_embedding: Mapped[list[float] | None] = mapped_column(
        Vector(settings.EMBEDDING_DIM), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    components: Mapped[list[PrecedentComponent]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )


class CacheEntry(Base):
    """Generic key/value cache for LLM explanations and query embeddings (free-tier API limits)."""
    __tablename__ = "cache_entries"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)   # sha256 hex
    kind: Mapped[str] = mapped_column(String(32), index=True)        # explanation | embedding
    value: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
