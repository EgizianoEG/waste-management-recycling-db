"""Domain exceptions, ODBC error translation, and unified JSON error handlers."""

from __future__ import annotations

import logging
import re
from typing import Any

import pyodbc
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.errors")

_SQL_SERVER_MSG_RE = re.compile(r"\[SQL Server\](.*?)(?:\s*\(\d+\)\s*\(SQL\w+\))?$", re.DOTALL)


class AppError(Exception):
    """Base application error rendered via the unified JSON error envelope."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.details = details


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "UNAUTHORIZED"


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "FORBIDDEN"


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "NOT_FOUND"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = "CONFLICT"


class BusinessRuleError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    code = "BUSINESS_RULE_VIOLATION"


class AccountLockedError(AppError):
    status_code = status.HTTP_423_LOCKED
    code = "ACCOUNT_LOCKED"


def error_response(status_code: int, code: str, message: str, details: Any = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


def _extract_sql_error(exc: pyodbc.Error) -> tuple[int | None, str]:
    raw_msg = str(exc.args[1]) if len(exc.args) > 1 else str(exc)
    code_match = re.search(r"\((\d{3,6})\)", raw_msg)
    sql_code = int(code_match.group(1)) if code_match else None
    msg_match = _SQL_SERVER_MSG_RE.search(raw_msg)
    clean_msg = msg_match.group(1).strip() if msg_match else raw_msg.strip()
    return sql_code, clean_msg


def translate_pyodbc_error(exc: pyodbc.Error) -> AppError:
    sql_code, clean_msg = _extract_sql_error(exc)

    if sql_code in (2627, 2601):
        return ConflictError(
            "A record with the same unique key already exists.",
            code="DUPLICATE_RESOURCE",
        )
    if sql_code == 547:
        if "CHECK constraint" in clean_msg:
            return BusinessRuleError(
                "One or more values violate a database check constraint.",
                code="CHECK_VIOLATION",
            )
        return ConflictError(
            "Operation blocked by a foreign key relationship or dependent records.",
            code="CONSTRAINT_CONFLICT",
        )
    if sql_code in (50004, 50009, 50020):
        return BusinessRuleError(clean_msg, code="DOMAIN_RULE_VIOLATION")
    if sql_code == 229:
        return ForbiddenError(
            "Database principal lacks permission for this operation.",
            code="DB_PERMISSION_DENIED",
        )
    return AppError(
        "A database error occurred while processing the request.",
        code="DATABASE_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", ())),
                "message": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return error_response(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "VALIDATION_ERROR",
            "Request validation failed.",
            details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        if exc.status_code == 401:
            code = "UNAUTHORIZED"
        elif exc.status_code == 403:
            code = "FORBIDDEN"
        return error_response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(pyodbc.Error)
    async def handle_pyodbc_error(request: Request, exc: pyodbc.Error) -> JSONResponse:
        translated = translate_pyodbc_error(exc)
        if translated.status_code >= 500:
            logger.error(
                "Unhandled pyodbc error",
                extra={
                    "request_id": getattr(request.state, "request_id", None),
                    "error_code": translated.code,
                },
                exc_info=exc,
            )
        return error_response(
            translated.status_code, translated.code, translated.message, translated.details
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled server exception",
            extra={"request_id": getattr(request.state, "request_id", None)},
            exc_info=exc,
        )
        return error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_ERROR",
            "An unexpected internal server error occurred.",
        )
