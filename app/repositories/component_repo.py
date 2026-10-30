"""DB access for components. No business logic here."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Component
from app.schemas.catalog import ComponentSpec


def list_all(db: Session, category: str | None = None) -> list[Component]:
    stmt = select(Component).order_by(Component.category, Component.name)
    if category:
        stmt = stmt.where(Component.category == category)
    return list(db.scalars(stmt))


def get_by_name(db: Session, category: str, name: str) -> Component | None:
    stmt = select(Component).where(Component.category == category, Component.name == name)
    return db.scalars(stmt).first()


def upsert_many(db: Session, category: str, specs: list[ComponentSpec]) -> tuple[int, int]:
    """Insert new components, update changed ones. Returns (created, updated)."""
    created = updated = 0
    for s in specs:
        row = get_by_name(db, category, s.name)
        if row is None:
            db.add(Component(category=category, name=s.name,
                             description=s.description, attributes=s.attributes))
            created += 1
        elif row.description != s.description or row.attributes != s.attributes:
            row.description = s.description
            row.attributes = s.attributes
            updated += 1
    db.flush()
    return created, updated
