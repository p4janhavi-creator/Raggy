"""Precompute use-case embeddings for stored precedents, so only the user's query is embedded
at request time. Does not commit; the caller owns the transaction."""
from sqlalchemy.orm import Session

from app.providers.embeddings.base import Embedder
from app.repositories import precedent_repo


def embed_precedents(db: Session, embedder: Embedder, only_missing: bool = True, batch_size: int = 16) -> int:
    rows = precedent_repo.list_missing_embeddings(db) if only_missing else precedent_repo.list_all(db)
    done = 0
    for i in range(0, len(rows), batch_size):
        chunk = rows[i:i + batch_size]
        vectors = embedder.embed([p.use_case for p in chunk])
        for p, v in zip(chunk, vectors):
            precedent_repo.set_embedding(db, p.id, v)
        done += len(chunk)
    return done
