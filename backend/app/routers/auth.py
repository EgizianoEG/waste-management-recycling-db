"""Authentication, OTP challenge, and audit-trail routes (M6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.core.database import DatabaseSession, get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.repositories import audit_repo
from app.schemas.auth import (
    AuditLogItem,
    LoginRequest,
    OtpRequestPayload,
    OtpRequestResponse,
    OtpVerifyPayload,
    OtpVerifyResponse,
    RegisterRequest,
    TokenResponse,
    UserMeResponse,
)
from app.schemas.common import PaginatedResponse
from app.services import auth_service

router = APIRouter(tags=["Auth & Audit (M6)"])


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest, db: DatabaseSession = Depends(get_db)
) -> TokenResponse:
    return auth_service.register_citizen(db, payload)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DatabaseSession = Depends(get_db)) -> TokenResponse:
    return auth_service.login_user(db, payload)


@router.get("/auth/me", response_model=UserMeResponse)
def get_me(current_user: CurrentUser = Depends(get_current_user)) -> UserMeResponse:
    return UserMeResponse(
        user_account_id=current_user.user_account_id,
        username=current_user.username,
        email=current_user.email,
        role_code=current_user.role_code,
        employee_id=current_user.employee_id,
        citizen_id=current_user.citizen_id,
    )


@router.post("/auth/otp/request", response_model=OtpRequestResponse)
def request_otp(
    payload: OtpRequestPayload, db: DatabaseSession = Depends(get_db)
) -> OtpRequestResponse:
    return auth_service.request_otp(db, payload)


@router.post("/auth/otp/verify", response_model=OtpVerifyResponse)
def verify_otp(
    payload: OtpVerifyPayload, db: DatabaseSession = Depends(get_db)
) -> OtpVerifyResponse:
    return auth_service.verify_otp(db, payload)


@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogItem])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    table_name: str | None = Query(default=None),
    action: str | None = Query(default=None),
    _admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[AuditLogItem]:
    items, total = audit_repo.list_audit_logs(
        db, limit=limit, offset=offset, table_name=table_name, action=action
    )
    return PaginatedResponse(
        items=[AuditLogItem(**row) for row in items],
        total=total,
        limit=limit,
        offset=offset,
    )
