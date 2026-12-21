"""Pydantic v2 schemas for authentication, OTP challenges, and audit logs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

OtpPurpose = Literal["LOGIN", "PASSWORD_RESET", "REGISTRATION"]


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    zone_id: int = Field(..., ge=1)
    phone: str | None = Field(default=None, max_length=20)
    street: str | None = Field(default=None, max_length=150)
    city: str | None = Field(default=None, max_length=50)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)


class UserMeResponse(BaseModel):
    user_account_id: int
    username: str
    email: str
    role_code: str
    employee_id: int | None = None
    citizen_id: int | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserMeResponse


class OtpRequestPayload(BaseModel):
    identifier: str = Field(
        ..., min_length=1, max_length=100, description="Username or email address."
    )
    purpose: OtpPurpose = "LOGIN"


class OtpRequestResponse(BaseModel):
    user_account_id: int
    otp_seq_no: int
    purpose: OtpPurpose
    expires_at: datetime
    message: str
    demo_otp: str | None = Field(
        default=None,
        description="Populated only when APP_ENV=development for TA/demo verification.",
    )


class OtpVerifyPayload(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=100)
    purpose: OtpPurpose = "LOGIN"
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")


class OtpVerifyResponse(BaseModel):
    verified: bool
    user_account_id: int
    purpose: OtpPurpose
    consumed_at: datetime


class AuditLogItem(BaseModel):
    audit_log_id: int
    logged_at: datetime
    user_account_id: int | None = None
    actor_email: str
    actor_role_code: str
    table_name: str
    record_pk: str
    action: str
    before_json: str | None = None
    after_json: str | None = None
