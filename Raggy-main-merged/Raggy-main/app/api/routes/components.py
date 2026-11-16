from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.ratelimit import limit_general
from app.repositories import component_repo
from app.schemas.catalog import CATEGORIES
from app.schemas.component import ComponentOut

router = APIRouter(prefix="/components", tags=["components"], dependencies=[Depends(limit_general)])

# Catalog data changes only when you re-seed, so browsers/CDNs may reuse it briefly.
CACHE_CONTROL = "public, max-age=300"


@router.get("", response_model=list[ComponentOut])
def list_components(
    response: Response,
    category: str | None = Query(default=None, description=f"One of: {', '.join(CATEGORIES)}"),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = CACHE_CONTROL
    return component_repo.list_all(db, category)
