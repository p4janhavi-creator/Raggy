from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import components, health, precedents, recommend
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging import setup_logging
from app.core.middleware import register_middleware


def create_app() -> FastAPI:
    setup_logging(settings.ENV)
    app = FastAPI(title=settings.APP_NAME)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_middleware(app)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(components.router)
    app.include_router(precedents.router)
    app.include_router(recommend.router)
    return app


app = create_app()
