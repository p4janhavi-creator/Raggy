"""Loads data files into the DB. Idempotent: safe to run repeatedly.
Does not commit; the caller (script or test) owns the transaction."""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.repositories import component_repo, precedent_repo
from app.services.catalog import load_components, load_precedent_seed


@dataclass
class SeedReport:
    components_created: int = 0
    components_updated: int = 0
    precedents_created: int = 0
    precedents_skipped: int = 0


class SeedError(Exception):
    pass


def seed_all(db: Session) -> SeedReport:
    report = SeedReport()

    for category, specs in load_components().items():
        created, updated = component_repo.upsert_many(db, category, specs)
        report.components_created += created
        report.components_updated += updated

    ids = {(c.category, c.name): c.id for c in component_repo.list_all(db)}

    for seed in load_precedent_seed():
        missing = [(cat, name) for cat, name in seed.components.items() if (cat, name) not in ids]
        if missing:
            raise SeedError(f"'{seed.title}' uses components not in the catalog: {missing}")
        if precedent_repo.exists(db, seed.title, seed.source_url):
            report.precedents_skipped += 1
            continue
        precedent_repo.create_from_seed(db, seed, ids)
        report.precedents_created += 1

    return report
