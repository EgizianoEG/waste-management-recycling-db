"""Repository for incoming trips view, intake_load, processing_batch, and processed_material_output."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.repositories.base import (
    execute_scalar_identity,
    fetch_all_dicts,
    fetch_one_dict,
    fetch_scalar_result_set,
)


# --- Incoming trips & scale-house intake loads ---
def list_incoming_trips(db: DatabaseSession) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                trip_id, trip_date, trip_status, started_at, completed_at,
                route_code, route_name, stream_code, stream_name,
                truck_id, plate_number, tare_weight_kg, total_collected_kg
            FROM dbo.vw_incoming_recycling_trips
            ORDER BY trip_date DESC, trip_id DESC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def get_center_max_contamination(cursor: pyodbc.Cursor, center_id: int) -> Decimal | None:
    cursor.execute(
        """
        SELECT max_contamination_pct
        FROM dbo.recycling_center
        WHERE center_id = ? AND deleted_at IS NULL
        """,
        (center_id,),
    )
    row = cursor.fetchone()
    return Decimal(str(row[0])) if row is not None else None


def list_intake_loads(
    db: DatabaseSession,
    *,
    center_id: int | None,
    batch_id: int | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if center_id is not None:
        clauses.append("center_id = ?")
        params.append(center_id)
    if batch_id is not None:
        clauses.append("batch_id = ?")
        params.append(batch_id)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM dbo.intake_load {where_sql}", tuple(params))
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT
                intake_load_id, trip_id, center_id, inspector_id, batch_id,
                gross_weight_kg, tare_weight_kg, net_weight_kg, rejected_weight_kg,
                accepted_weight_kg, contamination_pct, has_prohibitive_item,
                inspection_decision, weighed_at, created_at
            FROM dbo.intake_load
            {where_sql}
            ORDER BY intake_load_id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_intake_load_by_id(cursor: pyodbc.Cursor, intake_load_id: int) -> dict[str, Any] | None:
    cursor.execute(
        """
        SELECT
            intake_load_id, trip_id, center_id, inspector_id, batch_id,
            gross_weight_kg, tare_weight_kg, net_weight_kg, rejected_weight_kg,
            accepted_weight_kg, contamination_pct, has_prohibitive_item,
            inspection_decision, weighed_at, created_at
        FROM dbo.intake_load
        WHERE intake_load_id = ?
        """,
        (intake_load_id,),
    )
    return fetch_one_dict(cursor)


def insert_intake_load(
    cursor: pyodbc.Cursor,
    *,
    trip_id: int,
    center_id: int,
    inspector_id: int,
    batch_id: int | None,
    gross_weight_kg: Decimal,
    tare_weight_kg: Decimal,
    rejected_weight_kg: Decimal,
    contamination_pct: Decimal | None,
    has_prohibitive_item: bool,
    inspection_decision: str,
    weighed_at: datetime,
) -> int:
    # Uses SCOPE_IDENTITY() because dbo.intake_load has AFTER trigger trg_intake_load_audit_sync.
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.intake_load
            (trip_id, center_id, inspector_id, batch_id, gross_weight_kg, tare_weight_kg,
             rejected_weight_kg, contamination_pct, has_prohibitive_item, inspection_decision, weighed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            trip_id,
            center_id,
            inspector_id,
            batch_id,
            gross_weight_kg,
            tare_weight_kg,
            rejected_weight_kg,
            contamination_pct,
            1 if has_prohibitive_item else 0,
            inspection_decision,
            weighed_at,
        ),
    )


# --- Processing batches ---
def list_batches(
    db: DatabaseSession,
    *,
    center_id: int | None,
    batch_status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if center_id is not None:
        clauses.append("pb.center_id = ?")
        params.append(center_id)
    if batch_status:
        clauses.append("pb.batch_status = ?")
        params.append(batch_status)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(
            f"SELECT COUNT(*) FROM dbo.processing_batch AS pb {where_sql}", tuple(params)
        )
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            WITH intake_totals AS (
                SELECT batch_id, SUM(accepted_weight_kg) AS total_accepted_kg
                FROM dbo.intake_load
                WHERE batch_id IS NOT NULL
                GROUP BY batch_id
            ),
            output_totals AS (
                SELECT batch_id, SUM(output_weight_kg) AS total_output_kg
                FROM dbo.processed_material_output
                GROUP BY batch_id
            )
            SELECT
                pb.batch_id,
                pb.center_id,
                pb.inspector_id,
                pb.batch_status,
                pb.opened_at,
                pb.completed_at,
                COALESCE(it.total_accepted_kg, 0.00) AS total_accepted_kg,
                COALESCE(ot.total_output_kg, 0.00)   AS total_output_kg
            FROM dbo.processing_batch AS pb
            LEFT OUTER JOIN intake_totals AS it
                ON it.batch_id = pb.batch_id
            LEFT OUTER JOIN output_totals AS ot
                ON ot.batch_id = pb.batch_id
            {where_sql}
            ORDER BY pb.batch_id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_batch_by_id(
    cursor: pyodbc.Cursor, batch_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT batch_id, center_id, inspector_id, batch_status, opened_at, completed_at
        FROM dbo.processing_batch {hint}
        WHERE batch_id = ?
        """,
        (batch_id,),
    )
    return fetch_one_dict(cursor)


def get_batch_mass_balance_locked(
    cursor: pyodbc.Cursor, batch_id: int, *, lock_for_update: bool = True
) -> tuple[Decimal, Decimal]:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT COALESCE(SUM(accepted_weight_kg), 0.00)
        FROM dbo.intake_load {hint}
        WHERE batch_id = ?
        """,
        (batch_id,),
    )
    total_accepted = Decimal(str(cursor.fetchone()[0]))
    cursor.execute(
        f"""
        SELECT COALESCE(SUM(output_weight_kg), 0.00)
        FROM dbo.processed_material_output {hint}
        WHERE batch_id = ?
        """,
        (batch_id,),
    )
    total_output = Decimal(str(cursor.fetchone()[0]))
    return total_accepted, total_output


def insert_batch(
    cursor: pyodbc.Cursor, *, center_id: int, inspector_id: int, batch_status: str
) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.processing_batch (center_id, inspector_id, batch_status)
        VALUES (?, ?, ?)
        """,
        (center_id, inspector_id, batch_status),
    )


def update_batch_status(
    cursor: pyodbc.Cursor, batch_id: int, new_status: str
) -> None:
    if new_status == "COMPLETED":
        cursor.execute(
            """
            UPDATE dbo.processing_batch
            SET batch_status = ?, completed_at = SYSUTCDATETIME()
            WHERE batch_id = ?
            """,
            (new_status, batch_id),
        )
    else:
        cursor.execute(
            "UPDATE dbo.processing_batch SET batch_status = ? WHERE batch_id = ?",
            (new_status, batch_id),
        )


# --- Processed material outputs ---
def list_batch_outputs(db: DatabaseSession, batch_id: int) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                batch_id, output_line_no, material_grade, disposition_type,
                output_weight_kg, purity_pct, sale_price_egp
            FROM dbo.processed_material_output
            WHERE batch_id = ?
            ORDER BY output_line_no ASC
            """,
            (batch_id,),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def next_output_line_no(cursor: pyodbc.Cursor, batch_id: int) -> int:
    cursor.execute(
        """
        SELECT ISNULL(MAX(output_line_no), 0) + 1
        FROM dbo.processed_material_output WITH (UPDLOCK, HOLDLOCK)
        WHERE batch_id = ?
        """,
        (batch_id,),
    )
    return int(cursor.fetchone()[0])


def insert_batch_output(
    cursor: pyodbc.Cursor, batch_id: int, line_no: int, data: dict[str, Any]
) -> dict[str, Any]:
    cursor.execute(
        """
        INSERT INTO dbo.processed_material_output
            (batch_id, output_line_no, material_grade, disposition_type,
             output_weight_kg, purity_pct, sale_price_egp)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        SELECT
            batch_id, output_line_no, material_grade, disposition_type,
            output_weight_kg, purity_pct, sale_price_egp
        FROM dbo.processed_material_output
        WHERE batch_id = ? AND output_line_no = ?;
        """,
        (
            batch_id,
            line_no,
            data["material_grade"],
            data["disposition_type"],
            data["output_weight_kg"],
            data.get("purity_pct"),
            data.get("sale_price_egp"),
            batch_id,
            line_no,
        ),
    )
    return fetch_scalar_result_set(cursor) or {}
