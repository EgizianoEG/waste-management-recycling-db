"""Repository for user_account, role, citizen registration, and otp_verification."""

from __future__ import annotations

from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.repositories.base import (
    execute_scalar_identity,
    fetch_one_dict,
    fetch_scalar_result_set,
)


# --- User accounts & login ---

def get_role_id_by_code(cursor: pyodbc.Cursor, role_code: str) -> int | None:
    cursor.execute("SELECT role_id FROM dbo.role WHERE role_code = ?", (role_code,))
    row = cursor.fetchone()
    return int(row[0]) if row else None


def zone_exists_active(cursor: pyodbc.Cursor, zone_id: int) -> bool:
    cursor.execute(
        "SELECT 1 FROM dbo.zone WHERE zone_id = ? AND deleted_at IS NULL", (zone_id,)
    )
    return cursor.fetchone() is not None


def get_user_for_login(db: DatabaseSession, identifier: str) -> dict[str, Any] | None:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                ua.user_account_id,
                ua.username,
                ua.email,
                ua.password_hash,
                ua.password_salt,
                ua.is_active,
                ua.failed_login_count,
                ua.locked_until,
                r.role_code,
                e.employee_id,
                c.citizen_id,
                CASE
                    WHEN ua.locked_until IS NOT NULL AND ua.locked_until > SYSUTCDATETIME() THEN 1
                    ELSE 0
                END AS is_currently_locked
            FROM dbo.user_account AS ua
            INNER JOIN dbo.role AS r
                ON r.role_id = ua.role_id
            LEFT OUTER JOIN dbo.employee AS e
                ON e.user_account_id = ua.user_account_id
               AND e.deleted_at IS NULL
            LEFT OUTER JOIN dbo.citizen AS c
                ON c.user_account_id = ua.user_account_id
               AND c.deleted_at IS NULL
            WHERE (ua.username = ? OR ua.email = ?)
              AND ua.deleted_at IS NULL
            """,
            (identifier, identifier),
        )
        return fetch_one_dict(cursor)
    finally:
        cursor.close()


def insert_user_account(
    cursor: pyodbc.Cursor,
    *,
    username: str,
    email: str,
    password_hash: str,
    password_salt: str,
    role_id: int,
) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.user_account
            (username, email, password_hash, password_salt, role_id, is_active, failed_login_count)
        VALUES (?, ?, ?, ?, ?, 1, 0)
        """,
        (username, email, password_hash, password_salt, role_id),
    )


def insert_citizen_profile(
    cursor: pyodbc.Cursor,
    *,
    first_name: str,
    last_name: str,
    phone: str | None,
    email: str,
    street: str | None,
    city: str | None,
    zone_id: int,
    user_account_id: int,
) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.citizen
            (first_name, last_name, phone, email, street, city, zone_id, user_account_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (first_name, last_name, phone, email, street, city, zone_id, user_account_id),
    )


def record_failed_login(
    cursor: pyodbc.Cursor, user_account_id: int, new_count: int, lock_account: bool
) -> None:
    if lock_account:
        cursor.execute(
            """
            UPDATE dbo.user_account
            SET failed_login_count = ?, locked_until = DATEADD(MINUTE, 15, SYSUTCDATETIME())
            WHERE user_account_id = ?
            """,
            (new_count, user_account_id),
        )
    else:
        cursor.execute(
            """
            UPDATE dbo.user_account
            SET failed_login_count = ?
            WHERE user_account_id = ?
            """,
            (new_count, user_account_id),
        )


def record_successful_login(cursor: pyodbc.Cursor, user_account_id: int) -> None:
    cursor.execute(
        """
        UPDATE dbo.user_account
        SET failed_login_count = 0, locked_until = NULL, last_login_at = SYSUTCDATETIME()
        WHERE user_account_id = ?
        """,
        (user_account_id,),
    )


# --- OTP verification challenges ---

def invalidate_open_otps(cursor: pyodbc.Cursor, user_account_id: int, purpose: str) -> None:
    cursor.execute(
        """
        UPDATE dbo.otp_verification
        SET expires_at = created_at
        WHERE user_account_id = ?
          AND purpose = ?
          AND consumed_at IS NULL
          AND expires_at > SYSUTCDATETIME()
        """,
        (user_account_id, purpose),
    )


def next_otp_seq_no(cursor: pyodbc.Cursor, user_account_id: int) -> int:
    cursor.execute(
        """
        SELECT ISNULL(MAX(otp_seq_no), 0) + 1
        FROM dbo.otp_verification WITH (UPDLOCK, HOLDLOCK)
        WHERE user_account_id = ?
        """,
        (user_account_id,),
    )
    return int(cursor.fetchone()[0])


def insert_otp(
    cursor: pyodbc.Cursor,
    *,
    user_account_id: int,
    otp_seq_no: int,
    purpose: str,
    code_hash: str,
) -> dict[str, Any]:
    cursor.execute(
        """
        DECLARE @now DATETIME2(0) = SYSUTCDATETIME();
        DECLARE @exp DATETIME2(0) = DATEADD(MINUTE, 5, @now);
        INSERT INTO dbo.otp_verification
            (user_account_id, otp_seq_no, purpose, code_hash, expires_at, attempt_count, created_at)
        VALUES (?, ?, ?, ?, @exp, 0, @now);
        SELECT @exp AS expires_at;
        """,
        (user_account_id, otp_seq_no, purpose, code_hash),
    )
    row = fetch_scalar_result_set(cursor)
    if row is None:
        raise RuntimeError("OTP insert did not return expires_at.")
    return row


def get_latest_open_otp_for_update(
    cursor: pyodbc.Cursor, user_account_id: int, purpose: str
) -> dict[str, Any] | None:
    cursor.execute(
        """
        SELECT TOP 1
            user_account_id,
            otp_seq_no,
            purpose,
            code_hash,
            expires_at,
            consumed_at,
            attempt_count,
            CASE WHEN expires_at <= SYSUTCDATETIME() THEN 1 ELSE 0 END AS is_expired
        FROM dbo.otp_verification WITH (UPDLOCK, HOLDLOCK)
        WHERE user_account_id = ?
          AND purpose = ?
          AND consumed_at IS NULL
        ORDER BY otp_seq_no DESC
        """,
        (user_account_id, purpose),
    )
    return fetch_one_dict(cursor)


def increment_otp_attempt(
    cursor: pyodbc.Cursor, user_account_id: int, otp_seq_no: int
) -> None:
    cursor.execute(
        """
        UPDATE dbo.otp_verification
        SET attempt_count = attempt_count + 1
        WHERE user_account_id = ? AND otp_seq_no = ?
        """,
        (user_account_id, otp_seq_no),
    )


def mark_otp_consumed(
    cursor: pyodbc.Cursor, user_account_id: int, otp_seq_no: int
) -> dict[str, Any]:
    cursor.execute(
        """
        UPDATE dbo.otp_verification
        SET consumed_at = SYSUTCDATETIME(), attempt_count = attempt_count + 1
        WHERE user_account_id = ? AND otp_seq_no = ?;
        SELECT consumed_at
        FROM dbo.otp_verification
        WHERE user_account_id = ? AND otp_seq_no = ?;
        """,
        (user_account_id, otp_seq_no, user_account_id, otp_seq_no),
    )
    row = fetch_scalar_result_set(cursor)
    if row is None:
        raise RuntimeError("OTP consume did not return consumed_at.")
    return row
