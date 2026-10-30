"""Load components.yaml and precedents.seed.json into the DB.
Run: python -m scripts.seed_db   (safe to re-run)"""
from app.db.session import SessionLocal
from app.services.seeding import SeedError, seed_all

if __name__ == "__main__":
    with SessionLocal() as db:
        try:
            r = seed_all(db)
        except SeedError as e:
            db.rollback()
            raise SystemExit(f"Seed failed: {e}")
        db.commit()
    print(
        f"Components: {r.components_created} created, {r.components_updated} updated | "
        f"Precedents: {r.precedents_created} created, {r.precedents_skipped} skipped"
    )
