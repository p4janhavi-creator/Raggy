"""Best-effort cache on top of cache_repo. A cache problem must never fail a request:
every operation swallows DB errors (inside a savepoint, so the caller's transaction survives)."""
import hashlib
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories import cache_repo

log = logging.getLogger(__name__)


def make_key(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode())
        h.update(b"\x00")  # separator so ("ab","c") != ("a","bc")
    return h.hexdigest()


def get(db: Session, key: str) -> dict | None:
    if not settings.CACHE_ENABLED:
        return None
    try:
        with db.begin_nested():
            return cache_repo.get(db, key)
    except SQLAlchemyError as e:
        log.warning("cache read failed: %s", e.__class__.__name__)
        return None


def put(db: Session, key: str, kind: str, value: dict, ttl_seconds: int) -> None:
    if not settings.CACHE_ENABLED:
        return
    try:
        with db.begin_nested():
            cache_repo.put(db, key, kind, value, ttl_seconds)
        db.commit()
    except SQLAlchemyError as e:
        log.warning("cache write failed: %s", e.__class__.__name__)
