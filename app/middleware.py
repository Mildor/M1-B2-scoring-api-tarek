"""Logging middleware with request_id and latency tracking.

Adds X-Request-ID to every response and logs structured JSON to file.
"""
from __future__ import annotations

import time
import uuid
from collections import Counter

from fastapi import Request
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from starlette.types import ASGIApp


class LoggingMiddleware(BaseHTTPMiddleware):
    """Log each request: method, path, status, latency, request_id."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)
        self.endpoint_counts: Counter[str] = Counter()

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        start = time.perf_counter()
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception:
            logger.bind(request_id=request_id).exception(
                "Unhandled exception in request"
            )
            raise

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        route = request.scope.get("route")
        endpoint = route.path if route is not None else request.url.path
        self.endpoint_counts[endpoint] += 1
        log_level = (
            "INFO" if status_code < 400
            else "WARNING" if status_code < 500
            else "ERROR"
        )

        logger.bind(request_id=request_id).log(
            log_level,
            "{method} {path} {status} {latency_ms}ms",
            method=request.method,
            path=request.url.path,
            endpoint=endpoint,
            endpoint_count=self.endpoint_counts[endpoint],
            status=status_code,
            latency_ms=latency_ms,
        )

        response.headers["X-Request-ID"] = request_id
        return response
