"""FastAPI application entry point for the Waste Management & Recycling System."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import open_connection
from app.core.errors import AppError, register_exception_handlers
from app.core.logging import configure_logging
from app.routers import auth, bins, fleet, recycling, reference, reports, requests, trips
from app.schemas.common import ErrorEnvelope, HealthResponse

settings = get_settings()
configure_logging(settings.app_log_level)
request_logger = logging.getLogger("app.http")

app = FastAPI(
    title="Waste Management & Recycling System API",
    description=(
        "Unversioned REST API (CNC314 Fall 2026) backed by Microsoft SQL Server via raw "
        "parameterized pyodbc queries. Provides 6-module MVP CRUD, views/synonyms, "
        "PBKDF2/JWT auth, standalone OTP, stored procedures, and RPT-01..10 reporting."
    ),
    version="1.0.0",
    responses={
        401: {"model": ErrorEnvelope},
        403: {"model": ErrorEnvelope},
        404: {"model": ErrorEnvelope},
        409: {"model": ErrorEnvelope},
        422: {"model": ErrorEnvelope},
        500: {"model": ErrorEnvelope},
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    request_logger.info(
        "http_request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


register_exception_handlers(app)


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    try:
        conn = open_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
        finally:
            conn.close()
    except Exception as exc:
        raise AppError(
            "Database connectivity check failed.",
            code="DATABASE_UNAVAILABLE",
            status_code=503,
        ) from exc

    return HealthResponse(
        status="ok",
        database="connected",
        environment=settings.app_env,
    )


app.include_router(auth.router)
app.include_router(reference.router)
app.include_router(bins.router)
app.include_router(fleet.router)
app.include_router(trips.router)
app.include_router(recycling.router)
app.include_router(requests.router)
app.include_router(reports.router)
