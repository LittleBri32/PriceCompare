"""
Request ID tracking middleware for distributed tracing
"""
import uuid
import time
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add unique request ID to each request for tracking

    The request ID can be:
    1. Passed from client via X-Request-ID header
    2. Auto-generated if not provided

    The request ID is:
    - Added to request.state for use in endpoints
    - Added to response headers
    - Included in all log messages for the request
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get or generate request ID
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

        # Store in request state for access in endpoints
        request.state.request_id = request_id

        # Bind request ID to logger context
        with logger.contextualize(request_id=request_id):
            # Log request start
            start_time = time.time()

            logger.info(
                f"Request started: {request.method} {request.url.path}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "query_params": str(request.query_params),
                    "client": request.client.host if request.client else "unknown"
                }
            )

            try:
                # Process request
                response = await call_next(request)

                # Calculate processing time
                process_time = time.time() - start_time

                # Add headers to response
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Process-Time"] = str(round(process_time, 4))

                # Log request completion
                logger.info(
                    f"Request completed: {request.method} {request.url.path}",
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "process_time": round(process_time, 4)
                    }
                )

                return response

            except Exception as e:
                # Log error
                process_time = time.time() - start_time

                logger.error(
                    f"Request failed: {request.method} {request.url.path}",
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "error": str(e),
                        "process_time": round(process_time, 4)
                    }
                )

                # Re-raise to let exception handlers deal with it
                raise
