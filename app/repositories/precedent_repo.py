"""DB access for precedents. No business logic here."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Precedent, PrecedentComponent
from app.schemas.precedent import PrecedentSeed


def list_all(db: Session) -> list[Precedent]:
    return list(db.scalars(select(Precedent).order_by(Precedent.id)))


def get(db: Session, precedent_id: int) -> Precedent | None:
    return db.get(Precedent, precedent_id)


def exists(db: Session, title: str, source_url: str) -> bool:
    stmt = select(Precedent.id).where(Precedent.title == title, Precedent.source_url == source_url)
    return db.scalars(stmt).first() is not None


def create_from_seed(
    db: Session, seed: PrecedentSeed, component_ids: dict[tuple[str, str], int]
) -> Precedent:
    """component_ids maps (category, name) -> components.id"""
    p = Precedent(
        title=seed.title,
        use_case=seed.use_case,
        data_type=seed.data_type,
        scale=seed.scale,
        latency_need=seed.latency_need,
        budget_tier=seed.budget_tier,
        hosting=seed.hosting,
        results=seed.results,
        source_url=seed.source_url,
        source_type=seed.source_type,
    )
    p.components = [
        PrecedentComponent(component_id=component_ids[(cat, name)])
        for cat, name in seed.components.items()
    ]
    db.add(p)
    db.flush()
    return p


def set_embedding(db: Session, precedent_id: int, vector: list[float]) -> None:
    p = db.get(Precedent, precedent_id)
    if p is not None:
        p.use_case_embedding = vector
        db.flush()


def similarities(db: Session, vector: list[float]) -> dict[int, float]:
    """Raw cosine similarity (-1..1) between `vector` and each precedent's use-case embedding.
    Precedents without an embedding are absent from the result."""
    sim = (1 - Precedent.use_case_embedding.cosine_distance(vector)).label("sim")
    stmt = select(Precedent.id, sim).where(Precedent.use_case_embedding.is_not(None))
    return {pid: float(s) for pid, s in db.execute(stmt)}


def list_missing_embeddings(db: Session) -> list[Precedent]:
    stmt = select(Precedent).where(Precedent.use_case_embedding.is_(None)).order_by(Precedent.id)
    return list(db.scalars(stmt))
