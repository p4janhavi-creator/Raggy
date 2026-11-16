"""DB tests need a Postgres with pgvector. Set TEST_DATABASE_URL to run them; otherwise they skip.
Each test runs inside a transaction that is rolled back."""
import json
import os
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

import app.db.models  # noqa: F401
from app.api.deps import get_db, get_embedder, get_llm
from app.core.config import settings
from app.core.ratelimit import reset_limiters
from app.db.base import Base
from app.main import app
from app.repositories import component_repo, precedent_repo
from app.schemas.precedent import PrecedentSeed
from app.services import seeding
from app.services.catalog import DATA_DIR
from tests.fakes import FakeLLM, HashEmbedder

TEST_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(autouse=True)
def _no_rate_limits_by_default(monkeypatch):
    """Rate-limit tests opt in by setting their own limits."""
    for name in ("RATE_LIMIT_RECOMMEND_PER_MINUTE", "RATE_LIMIT_GENERAL_PER_MINUTE",
                 "LLM_MAX_CALLS_PER_MINUTE"):
        monkeypatch.setattr(settings, name, 0)
    reset_limiters()
    yield
    reset_limiters()


@pytest.fixture(scope="session")
def test_engine():
    if not TEST_URL:
        pytest.skip("TEST_DATABASE_URL not set")
    url = TEST_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db(test_engine):
    conn = test_engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, autoflush=False, expire_on_commit=False)
    yield session
    session.close()
    trans.rollback()
    conn.close()


@pytest.fixture()
def api(db):
    """Catalog + the 6 candidate precedents loaded, API wired to the test transaction, with a
    fake LLM and a hash embedder (precedents NOT embedded yet). Returns a namespace."""
    seeding.seed_all(db)
    ids = {(c.category, c.name): c.id for c in component_repo.list_all(db)}
    raw = json.loads((DATA_DIR / "precedents.candidates.json").read_text())["precedents"]
    for entry in raw:
        precedent_repo.create_from_seed(db, PrecedentSeed(**entry), ids)
    llm, embedder = FakeLLM(), HashEmbedder()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_embedder] = lambda: embedder
    yield SimpleNamespace(client=TestClient(app), llm=llm, embedder=embedder, db=db)
    app.dependency_overrides.clear()
