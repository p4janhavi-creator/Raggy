from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.errors import NotFoundError
from app.core.ratelimit import limit_general
from app.repositories import precedent_repo
from app.schemas.recommend import PrecedentOut
from app.services.recommender import to_precedent_out

router = APIRouter(prefix="/precedents", tags=["precedents"], dependencies=[Depends(limit_general)])

# Catalog data changes only when you re-seed, so browsers/CDNs may reuse it briefly.
CACHE_CONTROL = "public, max-age=300"


@router.get("", response_model=list[PrecedentOut])
def list_precedents(response: Response, db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = CACHE_CONTROL
    return [to_precedent_out(p) for p in precedent_repo.list_all(db)]


@router.get("/{precedent_id}", response_model=PrecedentOut)
def get_precedent(precedent_id: int, response: Response, db: Session = Depends(get_db)):
    p = precedent_repo.get(db, precedent_id)
    if p is None:
        raise NotFoundError(f"precedent {precedent_id} not found")
    response.headers["Cache-Control"] = CACHE_CONTROL
    return to_precedent_out(p)
