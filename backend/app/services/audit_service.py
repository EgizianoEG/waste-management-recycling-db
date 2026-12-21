"""Audit logging helper that skips trigger-audited tables to prevent duplicates (D-6)."""

from __future__ import annotations

import json
from typing import Any

import pyodbc

from app.repositories import audit_repo

# Skip manual audit inserts here; DB AFTER triggers in 04_triggers.sql already log them.
TRIGGER_AUDITED_TABLES: frozenset[str] = frozenset({"intake_load", "service_request"})


def _serialize(payload: dict[str, Any] | None) -> str | None:
    if payload is None:
        return None
    return json.dumps(payload, default=str, ensure_ascii=False)


def log_mutation(
    cursor: pyodbc.Cursor,
    *,
    actor_user_id: int | None,
    table_name: str,
    record_pk: str | int,
    action: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    if table_name in TRIGGER_AUDITED_TABLES and action in {"INSERT", "UPDATE"}:
        return
    audit_repo.insert_audit_log(
        cursor,
        user_account_id=actor_user_id,
        table_name=table_name,
        record_pk=str(record_pk),
        action=action,
        before_json=_serialize(before),
        after_json=_serialize(after),
    )
