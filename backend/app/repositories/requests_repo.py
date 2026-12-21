"""Repository for service_request, request_status_history, and sp_escalate_overdue_requests."""

from __future__ import annotations

from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.repositories.base import (
    execute_scalar_identity,
    fetch_all_dicts,
    fetch_one_dict,
    fetch_scalar_result_set,
)

_SELECT_COLS = """
    request_id, request_code, citizen_id, zone_id, bin_id, category,
    priority, description, photo_url, submitted_at, sla_due_at,
    assigned_employee_id, status, resolved_at, resolution_notes,
    duplicate_of_request_id, is_sla_met, is_escalated, csat_score
"""


def list_requests(
    db: DatabaseSession,
    *,
    citizen_id: int | None,
    zone_id: int | None,
    req_status: str | None,
    priority: str | None,
    is_escalated: bool | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if citizen_id is not None:
        clauses.append("citizen_id = ?")
        params.append(citizen_id)
    if zone_id is not None:
        clauses.append("zone_id = ?")
        params.append(zone_id)
    if req_status:
        clauses.append("status = ?")
        params.append(req_status)
    if priority:
        clauses.append("priority = ?")
        params.append(priority)
    if is_escalated is not None:
        clauses.append("is_escalated = ?")
        params.append(1 if is_escalated else 0)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM dbo.service_request {where_sql}", tuple(params))
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT {_SELECT_COLS}
            FROM dbo.service_request
            {where_sql}
            ORDER BY submitted_at DESC, request_id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_request_by_id(
    cursor: pyodbc.Cursor, request_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"SELECT {_SELECT_COLS} FROM dbo.service_request {hint} WHERE request_id = ?",
        (request_id,),
    )
    return fetch_one_dict(cursor)


def insert_request(
    cursor: pyodbc.Cursor,
    *,
    request_code: str,
    citizen_id: int,
    zone_id: int,
    bin_id: int | None,
    category: str,
    priority: str,
    description: str | None,
    photo_url: str | None,
    duplicate_of_request_id: int | None,
) -> int:
    # Uses SCOPE_IDENTITY() because dbo.service_request has AFTER trigger trg_service_request_audit_guard.
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.service_request
            (request_code, citizen_id, zone_id, bin_id, category, priority,
             description, photo_url, duplicate_of_request_id, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, N'OPEN')
        """,
        (
            request_code,
            citizen_id,
            zone_id,
            bin_id,
            category,
            priority,
            description,
            photo_url,
            duplicate_of_request_id,
        ),
    )


def update_request(
    cursor: pyodbc.Cursor,
    request_id: int,
    updates: dict[str, Any],
    *,
    set_resolved_now: bool = False,
) -> None:
    set_parts = [f"{col} = ?" for col in updates]
    params: list[Any] = list(updates.values())
    if set_resolved_now:
        set_parts.append(
            "resolved_at = CASE WHEN SYSUTCDATETIME() >= submitted_at THEN SYSUTCDATETIME() ELSE submitted_at END"
        )
    if not set_parts:
        return
    params.append(request_id)
    cursor.execute(
        f"UPDATE dbo.service_request SET {', '.join(set_parts)} WHERE request_id = ?",
        tuple(params),
    )


def next_history_seq_no(cursor: pyodbc.Cursor, request_id: int) -> int:
    cursor.execute(
        """
        SELECT ISNULL(MAX(history_seq_no), 0) + 1
        FROM dbo.request_status_history WITH (UPDLOCK, HOLDLOCK)
        WHERE request_id = ?
        """,
        (request_id,),
    )
    return int(cursor.fetchone()[0])


def insert_history(
    cursor: pyodbc.Cursor,
    *,
    request_id: int,
    history_seq_no: int,
    status_from: str | None,
    status_to: str,
    actor_user_id: int,
    note: str | None,
) -> None:
    cursor.execute(
        """
        INSERT INTO dbo.request_status_history
            (request_id, history_seq_no, status_from, status_to, actor_user_id, note)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (request_id, history_seq_no, status_from, status_to, actor_user_id, note),
    )


def list_history(db: DatabaseSession, request_id: int) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT request_id, history_seq_no, status_from, status_to, changed_at, actor_user_id, note
            FROM dbo.request_status_history
            WHERE request_id = ?
            ORDER BY history_seq_no ASC
            """,
            (request_id,),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def exec_escalate_overdue(db: DatabaseSession, actor_user_id: int) -> int:
    with db.transaction() as cursor:
        cursor.execute(
            "EXEC dbo.sp_escalate_overdue_requests @actor_user_id = ?",
            (actor_user_id,),
        )
        row = fetch_scalar_result_set(cursor)
        return int(row["escalated_request_count"]) if row else 0
