from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_embedder, get_llm
from app.core.ratelimit import limit_recommend
from app.providers.embeddings.base import Embedder
from app.providers.llm.base import LLMProvider
from app.schemas.recommend import RecommendRequest, RecommendResponse
from app.services import recommender

router = APIRouter(tags=["recommend"])


@router.post("/recommend", response_model=RecommendResponse, dependencies=[Depends(limit_recommend)])
async def recommend(
    req: RecommendRequest,
    db: Session = Depends(get_db),
    embedder: Embedder | None = Depends(get_embedder),
    llm: LLMProvider = Depends(get_llm),
):
    # DB and embedding work is blocking, so it runs in the threadpool; the LLM call is async.
    resp = await run_in_threadpool(recommender.recommend, db, req, embedder)
    return await recommender.attach_explanation(db, llm, req, resp)
