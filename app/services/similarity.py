"""Use-case text -> per-precedent similarity in 0..1, for the matcher's `similarity` argument.

Query vectors are cached (sha256 of model + normalised text) so repeated queries cost no
embedding call. Precedent vectors are precomputed by scripts.embed_precedents."""
import statistics
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import settings
from app.providers.embeddings.base import Embedder
from app.repositories import precedent_repo
from app.services import cache


def calibrate(cosine: float, floor: float) -> float:
    """Stretch the useful part of the cosine range onto 0..1. bge models score even unrelated
    text around 0.5-0.6, so raw cosine would barely move the ranking."""
    if floor >= 1.0:
        return 1.0 if cosine >= 1.0 else 0.0
    return max(0.0, min(1.0, (cosine - floor) / (1.0 - floor)))


def _normalise(text: str) -> str:
    return " ".join(text.split())


def embed_query(db: Session, embedder: Embedder, text: str) -> list[float]:
    text = _normalise(text)
    key = cache.make_key("embedding", embedder.name, text.casefold())
    hit = cache.get(db, key)
    if hit and len(hit.get("v", [])) == embedder.dim:
        return hit["v"]
    vector = embedder.embed([text])[0]
    cache.put(db, key, "embedding", {"v": vector}, settings.EMBEDDING_CACHE_TTL_SECONDS)
    return vector


@dataclass
class SimilarityResult:
    by_id: dict[int, float]   # calibrated, covers every id asked for
    filled: int               # ids that had no embedding and got the median


def use_case_similarity(db: Session, embedder: Embedder, text: str,
                        precedent_ids: list[int]) -> SimilarityResult | None:
    """None when no precedent has an embedding yet (nothing to compare against)."""
    raw = precedent_repo.similarities(db, embed_query(db, embedder, text))
    scored = {i: calibrate(raw[i], settings.SIMILARITY_FLOOR) for i in precedent_ids if i in raw}
    if not scored:
        return None
    # A precedent with no vector gets the median so it is neither boosted nor penalised.
    median = statistics.median(scored.values())
    missing = [i for i in precedent_ids if i not in scored]
    return SimilarityResult({**scored, **{i: median for i in missing}}, len(missing))
