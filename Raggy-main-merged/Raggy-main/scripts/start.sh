#!/bin/sh
# Container entrypoint: prestart (schema, seed, embeddings) then the server.
# One worker on purpose: the rate limiter keeps its counters in process memory.
# Client IPs for rate limiting come from TRUSTED_PROXY_HOPS (see app/core/ratelimit.py), so
# uvicorn's own proxy-header rewriting stays off.
set -e
python -m scripts.prestart
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
