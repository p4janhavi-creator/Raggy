"""Runs before the server on every deploy: create extension + tables, load data, embed new
precedents, drop expired cache rows. Everything is idempotent. Free hosts give no shell, so this
is how a fresh Supabase database gets set up. Skip with SKIP_PRESTART=1.

DB setup failures abort the start (so the deploy visibly fails); embedding failures only warn,
because the API still works without vectors (use_case text is simply ignored)."""
import logging
import os

from sqlalchemy import text

import app.db.models  # noqa: F401  (registers models on Base)
from app.core.config import settings
from app.core.errors import ProviderError
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.providers.embeddings.factory import get_embedder
from app.repositories import cache_repo
from app.services.embedding_index import embed_precedents
from app.services.seeding import seed_all

log = logging.getLogger("prestart")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s prestart: %(message)s")
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    log.info("schema ready")

    with SessionLocal() as db:
        r = seed_all(db)
        db.commit()
        log.info("seed: %d precedents created, %d skipped", r.precedents_created, r.precedents_skipped)
        log.info("cache: %d expired rows removed", cache_repo.purge_expired(db))
        db.commit()

        embedder = get_embedder()
        if embedder is None:
            log.info("embeddings disabled (EMBEDDING_PROVIDER=none)")
            return
        try:
            n = embed_precedents(db, embedder)
            db.commit()
            log.info("embedded %d precedent(s) with %s", n, embedder.name)
        except ProviderError as e:
            db.rollback()
            log.warning("embedding skipped, use_case ranking will be off until it succeeds: %s", e.message)


if __name__ == "__main__":
    if os.getenv("SKIP_PRESTART") == "1":
        print("prestart: skipped (SKIP_PRESTART=1)")
    else:
        log.info("environment=%s", settings.ENV)
        main()
