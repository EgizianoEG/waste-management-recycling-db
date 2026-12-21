"""Authentication, registration, lockout, and standalone OTP workflows (FR-22, FR-23)."""

from __future__ import annotations

import logging
import secrets

from app.core.config import get_settings
from app.core.database import DatabaseSession
from app.core.errors import (
    AccountLockedError,
    BusinessRuleError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    generate_salt,
    hash_otp,
    hash_password,
    verify_otp_hash,
    verify_password,
)
from app.repositories import auth_repo
from app.schemas.auth import (
    LoginRequest,
    OtpRequestPayload,
    OtpRequestResponse,
    OtpVerifyPayload,
    OtpVerifyResponse,
    RegisterRequest,
    TokenResponse,
    UserMeResponse,
)
from app.services import audit_service

logger = logging.getLogger("app.auth")

MAX_FAILED_LOGINS = 10
MAX_OTP_ATTEMPTS = 5


def register_citizen(db: DatabaseSession, payload: RegisterRequest) -> TokenResponse:
    salt = generate_salt(16)
    pwd_hash = hash_password(payload.password, salt)

    with db.transaction() as cursor:
        if not auth_repo.zone_exists_active(cursor, payload.zone_id):
            raise NotFoundError(f"Zone {payload.zone_id} does not exist.")

        role_id = auth_repo.get_role_id_by_code(cursor, "APP_CITIZEN")
        if role_id is None:
            raise BusinessRuleError("APP_CITIZEN role is missing from dbo.role.")

        user_account_id = auth_repo.insert_user_account(
            cursor,
            username=payload.username.strip(),
            email=payload.email.strip().lower(),
            password_hash=pwd_hash,
            password_salt=salt,
            role_id=role_id,
        )
        citizen_id = auth_repo.insert_citizen_profile(
            cursor,
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            email=payload.email.strip().lower(),
            street=payload.street.strip() if payload.street else None,
            city=payload.city.strip() if payload.city else None,
            zone_id=payload.zone_id,
            user_account_id=user_account_id,
        )
        audit_service.log_mutation(
            cursor,
            actor_user_id=user_account_id,
            table_name="user_account",
            record_pk=user_account_id,
            action="INSERT",
            after={
                "username": payload.username.strip(),
                "role_code": "APP_CITIZEN",
                "citizen_id": citizen_id,
            },
        )

    token, expires_in = create_access_token(user_account_id, payload.username.strip(), "APP_CITIZEN")
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserMeResponse(
            user_account_id=user_account_id,
            username=payload.username.strip(),
            email=payload.email.strip().lower(),
            role_code="APP_CITIZEN",
            employee_id=None,
            citizen_id=citizen_id,
        ),
    )


def login_user(db: DatabaseSession, payload: LoginRequest) -> TokenResponse:
    user = auth_repo.get_user_for_login(db, payload.username.strip())
    if user is None or not bool(user["is_active"]):
        raise UnauthorizedError("Invalid credentials.", code="INVALID_CREDENTIALS")

    if bool(user["is_currently_locked"]):
        raise AccountLockedError(
            "Account is temporarily locked due to too many failed login attempts. Try again later."
        )

    user_account_id = int(user["user_account_id"])
    if not verify_password(payload.password, str(user["password_salt"]), str(user["password_hash"])):
        new_count = int(user["failed_login_count"]) + 1
        should_lock = new_count >= MAX_FAILED_LOGINS
        # Commit failed login counter before raising so the rollback handler does not undo it.
        with db.transaction() as cursor:
            auth_repo.record_failed_login(cursor, user_account_id, new_count, should_lock)
        if should_lock:
            raise AccountLockedError(
                "Account locked for 15 minutes after 10 consecutive failed login attempts."
            )
        raise UnauthorizedError("Invalid credentials.", code="INVALID_CREDENTIALS")

    with db.transaction() as cursor:
        auth_repo.record_successful_login(cursor, user_account_id)

    token, expires_in = create_access_token(
        user_account_id, str(user["username"]), str(user["role_code"])
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserMeResponse(
            user_account_id=user_account_id,
            username=str(user["username"]),
            email=str(user["email"]),
            role_code=str(user["role_code"]),
            employee_id=int(user["employee_id"]) if user["employee_id"] is not None else None,
            citizen_id=int(user["citizen_id"]) if user["citizen_id"] is not None else None,
        ),
    )


def request_otp(db: DatabaseSession, payload: OtpRequestPayload) -> OtpRequestResponse:
    settings = get_settings()
    user = auth_repo.get_user_for_login(db, payload.identifier.strip())
    if user is None or not bool(user["is_active"]):
        raise NotFoundError("No active account found for the given identifier.")

    user_account_id = int(user["user_account_id"])
    code = f"{secrets.randbelow(1_000_000):06d}"
    salt = generate_salt(8)
    code_hash = hash_otp(code, salt)

    with db.transaction() as cursor:
        auth_repo.invalidate_open_otps(cursor, user_account_id, payload.purpose)
        seq_no = auth_repo.next_otp_seq_no(cursor, user_account_id)
        inserted = auth_repo.insert_otp(
            cursor,
            user_account_id=user_account_id,
            otp_seq_no=seq_no,
            purpose=payload.purpose,
            code_hash=code_hash,
        )

    demo_otp: str | None = None
    if settings.app_env == "development":
        demo_otp = code
        logger.info(
            "Development OTP generated user_account_id=%s purpose=%s demo_otp=%s",
            user_account_id,
            payload.purpose,
            code,
        )

    return OtpRequestResponse(
        user_account_id=user_account_id,
        otp_seq_no=seq_no,
        purpose=payload.purpose,
        expires_at=inserted["expires_at"],
        message="OTP generated successfully (valid for 5 minutes, max 5 attempts).",
        demo_otp=demo_otp,
    )


def verify_otp(db: DatabaseSession, payload: OtpVerifyPayload) -> OtpVerifyResponse:
    user = auth_repo.get_user_for_login(db, payload.identifier.strip())
    if user is None or not bool(user["is_active"]):
        raise NotFoundError("No active account found for the given identifier.")

    user_account_id = int(user["user_account_id"])
    error_to_raise: BusinessRuleError | None = None
    consumed_at = None

    with db.transaction() as cursor:
        otp_row = auth_repo.get_latest_open_otp_for_update(
            cursor, user_account_id, payload.purpose
        )
        if otp_row is None:
            error_to_raise = BusinessRuleError(
                "No active OTP challenge found. Request a new OTP.", code="OTP_NOT_FOUND"
            )
        elif bool(otp_row["is_expired"]):
            error_to_raise = BusinessRuleError(
                "OTP challenge has expired. Request a new OTP.", code="OTP_EXPIRED"
            )
        elif int(otp_row["attempt_count"]) >= MAX_OTP_ATTEMPTS:
            error_to_raise = BusinessRuleError(
                "Maximum OTP verification attempts exceeded (5). Request a new OTP.",
                code="OTP_MAX_ATTEMPTS",
            )
        elif not verify_otp_hash(payload.code, str(otp_row["code_hash"])):
            auth_repo.increment_otp_attempt(
                cursor, user_account_id, int(otp_row["otp_seq_no"])
            )
            error_to_raise = BusinessRuleError("Invalid OTP code.", code="OTP_INVALID")
        else:
            result = auth_repo.mark_otp_consumed(
                cursor, user_account_id, int(otp_row["otp_seq_no"])
            )
            consumed_at = result["consumed_at"]

    if error_to_raise is not None:
        raise error_to_raise

    return OtpVerifyResponse(
        verified=True,
        user_account_id=user_account_id,
        purpose=payload.purpose,
        consumed_at=consumed_at,
    )
