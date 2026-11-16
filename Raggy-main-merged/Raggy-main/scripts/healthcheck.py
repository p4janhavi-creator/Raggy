"""Container health probe: exit 0 if GET /health answers. Used by the Dockerfile HEALTHCHECK."""
import os
import sys
import urllib.request

try:
    urllib.request.urlopen(f"http://127.0.0.1:{os.getenv('PORT', '8000')}/health", timeout=4)
except Exception:
    sys.exit(1)
