import logging
import time
import uuid

from fastapi import FastAPI, Request

log = logging.getLogger("app.access")


def register_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(request: Request, call_next):
        # A fresh id per request (incoming ids are ignored so they cannot be forged into logs)
        request.state.request_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        # Path and status only: never log request bodies (use_case text is user input)
        log.info("%s %s -> %s in %.0fms", request.method, request.url.path,
                 response.status_code, (time.perf_counter() - start) * 1000)
        return response
