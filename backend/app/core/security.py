"""PBKDF2-HMAC-SHA256 password hashing, salted SHA-256 OTP hashing, and HS256 JWT auth."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.database import DatabaseSession, get_db
from app.core.errors import ForbiddenError, UnauthorizedError
from app.repositories.base import fetch_one_dict

PBKDF2_ITERATIONS = 200_000
JWT_ALGORITHM = "HS256"

# Shared RBAC role groups imported by domain routers.
ROLES_ADMIN_ONLY = ("APP_ADMIN",)
ROLES_ADMIN_DISPATCH = ("APP_ADMIN", "APP_DISPATCHER")
ROLES_INSPECTOR_ADMIN = ("APP_ADMIN", "APP_INSPECTOR")
ROLES_TRIP_ACTORS = ("APP_ADMIN", "APP_DISPATCHER", "APP_DRIVER")
ROLES_REQUEST_VIEWERS = ("APP_ADMIN", "APP_DISPATCHER", "APP_CITIZEN")
ROLES_STAFF = ("APP_ADMIN", "APP_DISPATCHER", "APP_DRIVER", "APP_INSPECTOR")
ROLES_STAFF_AND_ANALYST = ("APP_ADMIN", "APP_DISPATCHER", "APP_DRIVER", "APP_INSPECTOR", "APP_ANALYST")

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    user_account_id: int
    username: str
    email: str
    role_code: str
    employee_id: int | None
    citizen_id: int | None


def generate_salt(nbytes: int = 16) -> str:
    return secrets.token_hex(nbytes)


def hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return dk.hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    computed = hash_password(password, salt)
    return hmac.compare_digest(computed, expected_hash)


def hash_otp(code: str, salt: str) -> str:
    digest = hashlib.sha256(f"{salt}:{code}".encode("utf-8")).hexdigest()
    return f"{salt}:{digest}"


def verify_otp_hash(code: str, stored_code_hash: str) -> bool:
    if ":" not in stored_code_hash:
        return False
    salt, expected_digest = stored_code_hash.split(":", 1)
    computed = hashlib.sha256(f"{salt}:{code}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(computed, expected_digest)


def create_access_token(user_account_id: int, username: str, role_code: str) -> tuple[str, int]:
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.jwt_expire_minutes)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_account_id),
        "username": username,
        "role": role_code,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=JWT_ALGORITHM)
    return token, settings.jwt_expire_minutes * 60


def decode_access_token(token: str) -> dict[str, object]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Authentication token has expired.", code="TOKEN_EXPIRED") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid authentication token.", code="INVALID_TOKEN") from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: DatabaseSession = Depends(get_db),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Bearer authentication token required.")

    payload = decode_access_token(credentials.credentials)
    try:
        user_account_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise UnauthorizedError("Malformed authentication token.", code="INVALID_TOKEN") from exc

    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                ua.user_account_id,
                ua.username,
                ua.email,
                ua.is_active,
                r.role_code,
                e.employee_id,
                c.citizen_id
            FROM dbo.user_account AS ua
            INNER JOIN dbo.role AS r
                ON r.role_id = ua.role_id
            LEFT OUTER JOIN dbo.employee AS e
                ON e.user_account_id = ua.user_account_id
               AND e.deleted_at IS NULL
            LEFT OUTER JOIN dbo.citizen AS c
                ON c.user_account_id = ua.user_account_id
               AND c.deleted_at IS NULL
            WHERE ua.user_account_id = ?
              AND ua.deleted_at IS NULL
            """,
            (user_account_id,),
        )
        row = fetch_one_dict(cursor)
    finally:
        cursor.close()

    if row is None or not bool(row["is_active"]):
        raise UnauthorizedError("User account is inactive or no longer exists.")

    return CurrentUser(
        user_account_id=int(row["user_account_id"]),
        username=str(row["username"]),
        email=str(row["email"]),
        role_code=str(row["role_code"]),
        employee_id=int(row["employee_id"]) if row["employee_id"] is not None else None,
        citizen_id=int(row["citizen_id"]) if row["citizen_id"] is not None else None,
    )


def require_roles(*allowed_roles: str) -> Callable[..., CurrentUser]:
    allowed = set(allowed_roles)

    def _dependency(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role_code not in allowed:
            raise ForbiddenError(
                f"Role '{current_user.role_code}' is not permitted to perform this action.",
                code="ROLE_FORBIDDEN",
            )
        return current_user

    return _dependency
