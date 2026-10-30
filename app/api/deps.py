from functools import lru_cache

from app.db.session import get_db  # re-exported so routes import from one place
from app.providers.embeddings.base import Embedder
from app.providers.embeddings.factory import get_embedder as _build_embedder
from app.providers.llm.base import LLMProvider
from app.providers.llm.factory import get_llm as _build_llm

__all__ = ["get_db", "get_llm", "get_embedder"]


@lru_cache(maxsize=1)
def get_llm() -> LLMProvider:
    """FastAPI dependency. Tests override it with a fake: app.dependency_overrides[get_llm]."""
    return _build_llm()


@lru_cache(maxsize=1)
def get_embedder() -> Embedder | None:
    """FastAPI dependency; built once so a local model loads once. None = embeddings disabled."""
    return _build_embedder()
