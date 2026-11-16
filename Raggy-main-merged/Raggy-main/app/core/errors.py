"""One error shape for every failure: {"error": <code>, "message": <text>}.
Internals (stack traces, SQL, provider responses) are logged, never returned."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str = "", headers: dict[str, str] | None = None):
        super().__init__(message)
        self.message = message or self.code
        self.headers = headers or {}


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ProviderError(AppError):
    """An upstream LLM / embedding service failed."""
    status_code = 502
    code = "provider_error"


class GroundingError(AppError):
    """LLM output referenced things outside the retrieved precedents."""
    status_code = 502
    code = "ungrounded_output"

    def __init__(self, message: str = "", problems: list[str] | None = None):
        super().__init__(message)
        self.problems = problems or []


class RateLimitError(AppError):
    status_code = 429
    code = "rate_limited"

    def __init__(self, retry_after: float):
        seconds = max(1, int(retry_after + 0.999))
        super().__init__(f"Too many requests. Try again in {seconds}s.",
                         headers={"Retry-After": str(seconds)})
        self.retry_after = seconds


_HTTP_CODES = {400: "bad_request", 404: "not_found", 405: "method_not_allowed"}


def _body(code: str, message: str, request: Request, **extra) -> dict:
    body = {"error": code, "message": message, **extra}
    rid = getattr(request.state, "request_id", None)
    if rid:
        body["request_id"] = rid
    return body


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        if exc.status_code >= 500:
            log.warning("%s: %s", exc.code, exc.message)
        return JSONResponse(status_code=exc.status_code, headers=exc.headers,
                            content=_body(exc.code, exc.message, request))

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError):
        # loc + msg only: never echo the submitted values back
        details = [{"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
                   for e in exc.errors()]
        return JSONResponse(status_code=422,
                            content=_body("validation_error", "Invalid request.", request,
                                          details=details))

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException):
        code = _HTTP_CODES.get(exc.status_code, "http_error")
        return JSONResponse(status_code=exc.status_code, headers=getattr(exc, "headers", None),
                            content=_body(code, str(exc.detail), request))

    @app.exception_handler(SQLAlchemyError)
    async def handle_db(request: Request, exc: SQLAlchemyError):
        log.error("database error: %s", exc.__class__.__name__, exc_info=exc)
        return JSONResponse(status_code=503,
                            content=_body("database_unavailable",
                                          "The database is unavailable. Try again shortly.", request))

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception):
        log.error("unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return JSONResponse(status_code=500,
                            content=_body("internal_error", "Something went wrong on our side.", request))
