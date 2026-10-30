"""DB access for the cache table. No business logic, no error swallowing (services decide that)."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import CacheEntry


def get(db: Session, key: str) -> dict | None:
    stmt = select(CacheEntry.value).where(
        CacheEntry.key == key, CacheEntry.expires_at > datetime.now(timezone.utc)
    )
    return db.scalars(stmt).first()


def put(db: Session, key: str, kind: str, value: dict, ttl_seconds: int) -> None:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=ttl_seconds)
    stmt = insert(CacheEntry).values(key=key, kind=kind, value=value, created_at=now, expires_at=expires)
    stmt = stmt.on_conflict_do_update(
        index_elements=[CacheEntry.key],
        set_={"kind": kind, "value": value, "created_at": now, "expires_at": expires},
    )
    db.execute(stmt)


def purge_expired(db: Session) -> int:
    res = db.execute(delete(CacheEntry).where(CacheEntry.expires_at <= datetime.now(timezone.utc)))
    return res.rowcount or 0
