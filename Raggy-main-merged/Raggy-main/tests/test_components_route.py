from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.main import app
from app.services import seeding


def test_components_endpoint(db):
    seeding.seed_all(db)
    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        all_rows = client.get("/components").json()
        assert len(all_rows) > 20
        only = client.get("/components", params={"category": "reranker"}).json()
        assert {r["category"] for r in only} == {"reranker"}
    finally:
        app.dependency_overrides.clear()
