"""Create the pgvector extension and all tables. Run: python -m scripts.init_db
(Swap for Alembic migrations once the schema stabilises.)"""
from sqlalchemy import text

import app.db.models  # noqa: F401  (registers models on Base)
from app.db.base import Base
from app.db.session import engine

if __name__ == "__main__":
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    print("DB ready.")
