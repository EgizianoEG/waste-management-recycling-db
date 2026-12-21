"""Repository for dbo.audit_log writes and dbo.vw_audit_trail_expanded reads."""

from __future__ import annotations

from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.repositories.base import fetch_all_dicts


def insert_audit_log(
    cursor: pyodbc.Cursor,
    *,
    user_account_id: int | None,
    table_name: str,
    record_pk: str,
    action: str,
    before_json: str | None,
    after_json: str | None,
) -> None:
    cursor.execute(
        """
        INSERT INTO dbo.audit_log
            (user_account_id, table_name, record_pk, action, before_json, after_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_account_id, table_name, str(record_pk), action, before_json, after_json),
    )


def list_audit_logs(
    db: DatabaseSession,
    *,
    limit: int,
    offset: int,
    table_name: str | None = None,
    action: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if table_name:
        clauses.append("table_name = ?")
        params.append(table_name)
    if action:
        clauses.append("action = ?")
        params.append(action)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(
            f"SELECT COUNT(*) AS total FROM dbo.vw_audit_trail_expanded {where_sql}",
            tuple(params),
        )
        total = int(cursor.fetchone()[0])

        cursor.execute(
            f"""
            SELECT
                audit_log_id,
                logged_at,
                user_account_id,
                actor_email,
                actor_role_code,
                table_name,
                record_pk,
                action,
                before_json,
                after_json
            FROM dbo.vw_audit_trail_expanded
            {where_sql}
            ORDER BY logged_at DESC, audit_log_id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()
