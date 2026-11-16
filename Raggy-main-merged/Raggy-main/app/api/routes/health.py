from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    # No DB call on purpose: cheap enough for keep-alive pings on free hosts
    return {"status": "ok", "env": settings.ENV, "llm_provider": settings.LLM_PROVIDER}
