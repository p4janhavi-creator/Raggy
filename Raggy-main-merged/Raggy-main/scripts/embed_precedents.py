"""Embed each precedent's use_case text and store the vector.
Run: python -m scripts.embed_precedents          (only precedents without a vector)
     python -m scripts.embed_precedents --all    (re-embed everything, e.g. after changing model)"""
import argparse

from app.core.errors import ProviderError
from app.db.session import SessionLocal
from app.providers.embeddings.factory import get_embedder
from app.services.embedding_index import embed_precedents

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    embedder = get_embedder()
    if embedder is None:
        raise SystemExit("EMBEDDING_PROVIDER=none, nothing to do.")
    with SessionLocal() as db:
        try:
            n = embed_precedents(db, embedder, only_missing=not args.all)
        except ProviderError as e:
            db.rollback()
            raise SystemExit(f"Embedding failed: {e.message}")
        db.commit()
    print(f"Embedded {n} precedent(s) with {embedder.name}.")
