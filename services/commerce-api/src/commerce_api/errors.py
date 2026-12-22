"""One error shape for the whole API: {"error": {"code", "message", "details"}}."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An expected refusal, with a stable code that programs can act on."""

    def __init__(self, status: int, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details or {}


def unauthenticated() -> ApiError:
    # One message for missing, wrong, expired and revoked tokens, so nothing leaks.
    return ApiError(401, "UNAUTHENTICATED", "A valid bearer token is required.")


def rate_limited(wait: int) -> ApiError:
    return ApiError(
        429, "RATE_LIMITED", f"Too many requests. Try again in {wait} seconds.", {"retry_after": wait}
    )


def _respond(status: int, code: str, message: str, details: dict[str, Any]) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details}}
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return JSONResponse(body, status_code=status, headers=headers)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_: Request, error: ApiError) -> JSONResponse:
        return _respond(error.status, error.code, error.message, error.details)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
        # Leave out the rejected input: it may be a password.
        fields = [
            {"field": ".".join(str(part) for part in e["loc"][1:]), "problem": e["msg"]}
            for e in error.errors()
        ]
        return _respond(422, "VALIDATION_ERROR", "Some fields are not valid.", {"fields": fields})

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        code = "NOT_FOUND" if error.status_code == 404 else "HTTP_ERROR"
        return _respond(error.status_code, code, str(error.detail), {})

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, error: Exception) -> JSONResponse:
        logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=error)
        return _respond(500, "INTERNAL_ERROR", "Something went wrong on our side.", {})
