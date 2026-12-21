"""Repository for collection_trip, dbo.vw_driver_assigned_stops, and trip_bin_pickup (M3)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.repositories.base import (
    execute_scalar_identity,
    fetch_all_dicts,
    fetch_one_dict,
    fetch_scalar_result_set,
)


# --- Collection trips ---

def list_trips(
    db: DatabaseSession,
    *,
    trip_status: str | None,
    driver_id: int | None,
    truck_id: int | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if trip_status:
        clauses.append("trip_status = ?")
        params.append(trip_status)
    if driver_id is not None:
        clauses.append("driver_id = ?")
        params.append(driver_id)
    if truck_id is not None:
        clauses.append("truck_id = ?")
        params.append(truck_id)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM dbo.collection_trip {where_sql}", tuple(params))
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT
                trip_id, route_id, schedule_id, truck_id, driver_id, trip_date,
                started_at, completed_at, trip_status, total_collected_kg, created_at
            FROM dbo.collection_trip
            {where_sql}
            ORDER BY trip_id DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_trip_by_id(
    cursor: pyodbc.Cursor, trip_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT
            trip_id, route_id, schedule_id, truck_id, driver_id, trip_date,
            started_at, completed_at, trip_status, total_collected_kg, created_at
        FROM dbo.collection_trip {hint}
        WHERE trip_id = ?
        """,
        (trip_id,),
    )
    return fetch_one_dict(cursor)


def get_route_stream_info(cursor: pyodbc.Cursor, route_id: int) -> dict[str, Any] | None:
    cursor.execute(
        """
        SELECT
            cr.route_id,
            cr.zone_id,
            cr.waste_stream_id,
            ws.is_hazmat_required,
            ws.code AS stream_code
        FROM dbo.collection_route AS cr
        INNER JOIN dbo.waste_stream AS ws
            ON ws.waste_stream_id = cr.waste_stream_id
        WHERE cr.route_id = ?
          AND cr.deleted_at IS NULL
          AND ws.deleted_at IS NULL
        """,
        (route_id,),
    )
    return fetch_one_dict(cursor)


def is_truck_stream_compatible(
    cursor: pyodbc.Cursor, truck_id: int, waste_stream_id: int
) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM dbo.truck_stream_compatibility
        WHERE truck_id = ? AND waste_stream_id = ?
        """,
        (truck_id, waste_stream_id),
    )
    return cursor.fetchone() is not None


def get_driver_eligibility(cursor: pyodbc.Cursor, driver_id: int) -> dict[str, Any] | None:
    cursor.execute(
        """
        SELECT
            d.employee_id,
            d.license_expiry_date,
            d.is_hazmat_certified,
            e.deleted_at AS employee_deleted_at,
            ua.is_active AS account_is_active
        FROM dbo.driver AS d
        INNER JOIN dbo.employee AS e
            ON e.employee_id = d.employee_id
        LEFT OUTER JOIN dbo.user_account AS ua
            ON ua.user_account_id = e.user_account_id
        WHERE d.employee_id = ?
        """,
        (driver_id,),
    )
    return fetch_one_dict(cursor)


def has_in_progress_overlap(
    cursor: pyodbc.Cursor,
    *,
    truck_id: int,
    driver_id: int,
    exclude_trip_id: int | None = None,
) -> bool:
    if exclude_trip_id is not None:
        cursor.execute(
            """
            SELECT 1
            FROM dbo.collection_trip WITH (UPDLOCK, HOLDLOCK)
            WHERE trip_status = N'IN_PROGRESS'
              AND trip_id <> ?
              AND (truck_id = ? OR driver_id = ?)
            """,
            (exclude_trip_id, truck_id, driver_id),
        )
    else:
        cursor.execute(
            """
            SELECT 1
            FROM dbo.collection_trip WITH (UPDLOCK, HOLDLOCK)
            WHERE trip_status = N'IN_PROGRESS'
              AND (truck_id = ? OR driver_id = ?)
            """,
            (truck_id, driver_id),
        )
    return cursor.fetchone() is not None


def insert_trip(cursor: pyodbc.Cursor, data: dict[str, Any]) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.collection_trip
            (route_id, schedule_id, truck_id, driver_id, trip_date, started_at, trip_status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["route_id"],
            data.get("schedule_id"),
            data["truck_id"],
            data["driver_id"],
            data["trip_date"],
            data.get("started_at"),
            data["trip_status"],
        ),
    )


def update_trip(cursor: pyodbc.Cursor, trip_id: int, updates: dict[str, Any]) -> None:
    if not updates:
        return
    set_sql = ", ".join(f"{col} = ?" for col in updates)
    cursor.execute(
        f"UPDATE dbo.collection_trip SET {set_sql} WHERE trip_id = ?",
        (*updates.values(), trip_id),
    )


def count_trip_dependencies(cursor: pyodbc.Cursor, trip_id: int) -> tuple[int, int]:
    cursor.execute("SELECT COUNT(*) FROM dbo.trip_bin_pickup WHERE trip_id = ?", (trip_id,))
    pickups = int(cursor.fetchone()[0])
    cursor.execute("SELECT COUNT(*) FROM dbo.intake_load WHERE trip_id = ?", (trip_id,))
    loads = int(cursor.fetchone()[0])
    return pickups, loads


def hard_delete_trip(cursor: pyodbc.Cursor, trip_id: int) -> None:
    cursor.execute("DELETE FROM dbo.collection_trip WHERE trip_id = ?", (trip_id,))


# --- Driver assigned stops & bin pickups ---

def list_driver_assigned_stops(
    db: DatabaseSession, *, driver_id: int | None, trip_id: int | None
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if driver_id is not None:
        clauses.append("driver_id = ?")
        params.append(driver_id)
    if trip_id is not None:
        clauses.append("trip_id = ?")
        params.append(trip_id)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(
            f"""
            SELECT
                trip_id, driver_id, truck_id, trip_date, trip_status,
                route_id, route_code, route_name, stop_sequence, arm_side,
                estimated_service_min, bin_id, bin_code, location_lat,
                location_lng, current_fill_pct, bin_status
            FROM dbo.vw_driver_assigned_stops
            {where_sql}
            ORDER BY trip_id ASC, stop_sequence ASC
            """,
            tuple(params),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def list_pickups(db: DatabaseSession, trip_id: int) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                trip_id, bin_id, pickup_sequence, picked_at, pre_fill_pct,
                lifted_weight_kg, outcome, exception_reason, proof_photo_url
            FROM dbo.trip_bin_pickup
            WHERE trip_id = ?
            ORDER BY pickup_sequence ASC
            """,
            (trip_id,),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def insert_pickup(
    cursor: pyodbc.Cursor, trip_id: int, picked_at: datetime, data: dict[str, Any]
) -> dict[str, Any]:
    cursor.execute(
        """
        INSERT INTO dbo.trip_bin_pickup
            (trip_id, bin_id, pickup_sequence, picked_at, pre_fill_pct,
             lifted_weight_kg, outcome, exception_reason, proof_photo_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        SELECT
            trip_id, bin_id, pickup_sequence, picked_at, pre_fill_pct,
            lifted_weight_kg, outcome, exception_reason, proof_photo_url
        FROM dbo.trip_bin_pickup
        WHERE trip_id = ? AND bin_id = ?;
        """,
        (
            trip_id,
            data["bin_id"],
            data["pickup_sequence"],
            picked_at,
            data.get("pre_fill_pct"),
            data.get("lifted_weight_kg"),
            data["outcome"],
            data.get("exception_reason"),
            data.get("proof_photo_url"),
            trip_id,
            data["bin_id"],
        ),
    )
    return fetch_scalar_result_set(cursor) or {}


def reset_bin_after_collection(cursor: pyodbc.Cursor, bin_id: int) -> None:
    """FR-12: reset fill to 0.00 and ALERT_FULL/OVERFLOWING -> ACTIVE (keep MAINTENANCE/SENSOR_OFFLINE/RETIRED)."""
    cursor.execute(
        """
        UPDATE dbo.smart_bin
        SET
            current_fill_pct = 0.00,
            status = CASE
                WHEN status IN (N'ALERT_FULL', N'OVERFLOWING') THEN N'ACTIVE'
                ELSE status
            END
        WHERE bin_id = ? AND deleted_at IS NULL
        """,
        (bin_id,),
    )
