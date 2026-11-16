import math
from abc import ABC, abstractmethod

from app.core.errors import ProviderError


class Embedder(ABC):
    """Turns text into unit-length vectors of a fixed size. Synchronous on purpose:
    local models are CPU-bound, and async routes call it through a threadpool."""

    name: str = "unknown"   # goes into cache keys, so changing the model invalidates cached vectors
    dim: int

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]: ...

    def _finish(self, vectors: list[list[float]], expected: int) -> list[list[float]]:
        """Validate count and size, then L2-normalise so cosine distance behaves."""
        if len(vectors) != expected:
            raise ProviderError(f"Embedder returned {len(vectors)} vectors for {expected} texts")
        out = []
        for v in vectors:
            if len(v) != self.dim:
                raise ProviderError(
                    f"Embedder returned {len(v)}-dim vectors but EMBEDDING_DIM={self.dim}. "
                    "Fix EMBEDDING_MODEL / EMBEDDING_DIM (the DB column size must match too)."
                )
            norm = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / norm for x in v])
        return out
