"""
middleware.py
=============
Custom FastAPI middlewares for production monitoring:

  • RequestIDMiddleware    — injects X-Request-ID header into every request
  • RequestLoggingMiddleware — logs method, path, status, timing per request
  • AnalyticsMiddleware   — in-memory hit counter for endpoint analytics
"""

import time
import uuid
import logging
from collections import defaultdict
from datetime import datetime
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("voxmind.access")

# ── In-memory analytics store ──────────────────────────────────
_endpoint_hits: dict = defaultdict(int)
_error_counts: dict = defaultdict(int)
_response_times: dict = defaultdict(list)
_start_time = datetime.utcnow()


# ── Request ID Middleware ──────────────────────────────────────

class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Injects a unique X-Request-ID into every request and response.
    Makes logs and error reports traceable across services.
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


# ── Request Logging Middleware ─────────────────────────────────

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs every HTTP request with timing info.
    Format: METHOD /path → status_code (time_ms ms) [request_id]
    """
    SKIP_PATHS = {"/api/health", "/favicon.ico", "/robots.txt"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if any(path.startswith(skip) for skip in self.SKIP_PATHS):
            return await call_next(request)

        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", "—")
        client_ip = request.client.host if request.client else "unknown"

        try:
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - start) * 1000

            # Analytics tracking
            _endpoint_hits[path] += 1
            _response_times[path].append(elapsed_ms)
            if len(_response_times[path]) > 100:
                _response_times[path] = _response_times[path][-100:]

            if response.status_code >= 400:
                _error_counts[f"{response.status_code}:{path}"] += 1

            log_level = logging.WARNING if response.status_code >= 400 else logging.INFO
            logger.log(
                log_level,
                f"{request.method} {path} → {response.status_code} "
                f"({elapsed_ms:.1f}ms) [ip:{client_ip}] [rid:{request_id}]"
            )
            return response

        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            _error_counts[f"500:{path}"] += 1
            logger.error(
                f"{request.method} {path} → 500 EXCEPTION ({elapsed_ms:.1f}ms) "
                f"[rid:{request_id}]: {exc}"
            )
            raise


# ── Analytics Query ────────────────────────────────────────────

def get_analytics_summary() -> dict:
    """
    Return current in-memory analytics summary.
    Safe to call from any endpoint.
    """
    total_requests = sum(_endpoint_hits.values())
    total_errors = sum(_error_counts.values())

    # Compute avg response times per endpoint
    avg_times = {
        path: round(sum(times) / len(times), 1)
        for path, times in _response_times.items()
        if times
    }

    top_endpoints = sorted(_endpoint_hits.items(), key=lambda x: -x[1])[:10]
    top_errors    = sorted(_error_counts.items(), key=lambda x: -x[1])[:10]

    uptime_seconds = (datetime.utcnow() - _start_time).total_seconds()

    return {
        "uptime_seconds": int(uptime_seconds),
        "total_requests": total_requests,
        "total_errors": total_errors,
        "error_rate": round(total_errors / max(total_requests, 1), 4),
        "top_endpoints": dict(top_endpoints),
        "top_errors": dict(top_errors),
        "avg_response_times_ms": avg_times,
        "started_at": _start_time.isoformat(),
    }
