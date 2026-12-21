"""Shared pyodbc repository helpers (row mapping, SCOPE_IDENTITY, pagination)."""

from __future__ import annotations

from typing import Any

import pyodbc


def fetch_all_dicts(cursor: pyodbc.Cursor) -> list[dict[str, Any]]:
    columns = [col[0] for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def fetch_one_dict(cursor: pyodbc.Cursor) -> dict[str, Any] | None:
    if not cursor.description:
        return None
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))


def execute_scalar_identity(
    cursor: pyodbc.Cursor, insert_sql: str, params: tuple[Any, ...]
) -> int:
    """Execute an INSERT and retrieve the new IDENTITY value via SCOPE_IDENTITY().

    Required on tables with AFTER triggers (intake_load, service_request), where
    SQL Server forbids OUTPUT INSERTED without an INTO clause.
    """
    sql = f"SET NOCOUNT ON; {insert_sql.rstrip().rstrip(';')}; SELECT CAST(SCOPE_IDENTITY() AS INT);"
    cursor.execute(sql, params)
    while cursor.description is None:
        if not cursor.nextset():
            raise RuntimeError("INSERT statement did not return a SCOPE_IDENTITY() result set.")
    row = cursor.fetchone()
    if row is None or row[0] is None:
        raise RuntimeError("SCOPE_IDENTITY() returned NULL after INSERT.")
    return int(row[0])


def fetch_scalar_result_set(cursor: pyodbc.Cursor) -> dict[str, Any] | None:
    """Advance past non-SELECT packets (e.g. from stored procedures) and fetch first row."""
    while cursor.description is None:
        if not cursor.nextset():
            return None
    return fetch_one_dict(cursor)
