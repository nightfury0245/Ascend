"""One error format for every client: {"error": {"code", "message", "details"}}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.errors import DomainError, DuplicateAward, InvalidTransition, PriorityLimit, ValidationFailed


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, **details: object) -> None:
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details


class NotFound(ApiError):
    def __init__(self, what: str = "Resource") -> None:
        super().__init__(404, "not_found", f"{what} not found.")


class Conflict(ApiError):
    def __init__(self, message: str, code: str = "conflict", **details: object) -> None:
        super().__init__(409, code, message, **details)


def _body(code: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


_DOMAIN_STATUS = {InvalidTransition: 409, DuplicateAward: 409, PriorityLimit: 409, ValidationFailed: 400}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(_: Request, exc: ApiError):
        return JSONResponse(_body(exc.code, exc.message, exc.details), status_code=exc.status)

    @app.exception_handler(DomainError)
    async def _domain(_: Request, exc: DomainError):
        status = next((s for t, s in _DOMAIN_STATUS.items() if isinstance(exc, t)), 400)
        details = {k: (v if isinstance(v, (str, int, float, bool, type(None))) else str(v)) for k, v in exc.details.items()}
        return JSONResponse(_body(exc.code, exc.message, details), status_code=status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        issues = [{"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]} for e in exc.errors()]
        return JSONResponse(_body("invalid_request", "Some fields are missing or invalid.", {"issues": issues}), 422)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        code = {401: "unauthorized", 403: "forbidden", 404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        return JSONResponse(_body(code, str(exc.detail)), status_code=exc.status_code)

    @app.exception_handler(OperationalError)
    async def _db_down(_: Request, exc: OperationalError):
        logging.getLogger("db").error("database unavailable", extra={"fields": {"error": type(exc).__name__}})
        return JSONResponse(_body("service_unavailable", "The database is unavailable. Try again shortly."), 503)
