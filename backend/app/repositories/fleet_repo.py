"""Repository for trucks, stream compatibility, collection routes, and route stops (M2-M3)."""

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


# --- Trucks & stream compatibility ---
def list_active_fleet(
    db: DatabaseSession, *, status: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    where_sql = "WHERE status = ?" if status else ""
    params: tuple[Any, ...] = (status,) if status else ()
    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM ops.syn_active_fleet {where_sql}", params)
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT
                truck_id,
                plate_number,
                truck_type,
                max_payload_kg,
                tare_weight_kg,
                compaction_ratio,
                has_sealed_body,
                status,
                last_tare_verified_at,
                compatible_streams
            FROM ops.syn_active_fleet
            {where_sql}
            ORDER BY truck_id ASC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_truck_by_id(
    cursor: pyodbc.Cursor, truck_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT
            truck_id, plate_number, vin, truck_type, max_payload_kg,
            tare_weight_kg, compaction_ratio, has_sealed_body, status,
            last_tare_verified_at, created_at
        FROM dbo.truck {hint}
        WHERE truck_id = ? AND deleted_at IS NULL
        """,
        (truck_id,),
    )
    return fetch_one_dict(cursor)


def truck_has_in_progress_trip(cursor: pyodbc.Cursor, truck_id: int) -> bool:
    cursor.execute(
        """
        SELECT 1
        FROM dbo.collection_trip WITH (UPDLOCK, HOLDLOCK)
        WHERE truck_id = ? AND trip_status = N'IN_PROGRESS'
        """,
        (truck_id,),
    )
    return cursor.fetchone() is not None


def insert_truck(cursor: pyodbc.Cursor, data: dict[str, Any]) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.truck
            (plate_number, vin, truck_type, max_payload_kg, tare_weight_kg,
             compaction_ratio, has_sealed_body, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["plate_number"],
            data.get("vin"),
            data["truck_type"],
            data["max_payload_kg"],
            data["tare_weight_kg"],
            data.get("compaction_ratio"),
            1 if data.get("has_sealed_body") else 0,
            data.get("status", "ACTIVE"),
        ),
    )


def update_truck(cursor: pyodbc.Cursor, truck_id: int, updates: dict[str, Any]) -> None:
    if not updates:
        return
    set_sql = ", ".join(f"{col} = ?" for col in updates)
    cursor.execute(
        f"UPDATE dbo.truck SET {set_sql} WHERE truck_id = ? AND deleted_at IS NULL",
        (*updates.values(), truck_id),
    )


def soft_delete_truck(cursor: pyodbc.Cursor, truck_id: int) -> None:
    cursor.execute(
        "UPDATE dbo.truck SET deleted_at = SYSUTCDATETIME() WHERE truck_id = ? AND deleted_at IS NULL",
        (truck_id,),
    )


def list_truck_streams(db: DatabaseSession, truck_id: int) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT truck_id, waste_stream_id, created_at
            FROM dbo.truck_stream_compatibility
            WHERE truck_id = ?
            ORDER BY waste_stream_id ASC
            """,
            (truck_id,),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def add_truck_stream(
    cursor: pyodbc.Cursor, truck_id: int, waste_stream_id: int
) -> dict[str, Any]:
    cursor.execute(
        """
        INSERT INTO dbo.truck_stream_compatibility (truck_id, waste_stream_id)
        VALUES (?, ?);
        SELECT truck_id, waste_stream_id, created_at
        FROM dbo.truck_stream_compatibility
        WHERE truck_id = ? AND waste_stream_id = ?;
        """,
        (truck_id, waste_stream_id, truck_id, waste_stream_id),
    )
    return fetch_scalar_result_set(cursor) or {}


def hard_delete_truck_stream(
    cursor: pyodbc.Cursor, truck_id: int, waste_stream_id: int
) -> int:
    cursor.execute(
        "DELETE FROM dbo.truck_stream_compatibility WHERE truck_id = ? AND waste_stream_id = ?",
        (truck_id, waste_stream_id),
    )
    return int(cursor.rowcount)


# --- Collection routes & bin stops ---
def list_routes(
    db: DatabaseSession, *, zone_id: int | None, waste_stream_id: int | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    clauses = ["deleted_at IS NULL"]
    params: list[Any] = []
    if zone_id is not None:
        clauses.append("zone_id = ?")
        params.append(zone_id)
    if waste_stream_id is not None:
        clauses.append("waste_stream_id = ?")
        params.append(waste_stream_id)
    where_sql = f"WHERE {' AND '.join(clauses)}"

    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM dbo.collection_route {where_sql}", tuple(params))
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT
                route_id, route_code, route_name, zone_id, waste_stream_id,
                estimated_distance_km, estimated_duration_min, created_at
            FROM dbo.collection_route
            {where_sql}
            ORDER BY route_id ASC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_route_by_id(
    cursor: pyodbc.Cursor, route_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT
            route_id, route_code, route_name, zone_id, waste_stream_id,
            estimated_distance_km, estimated_duration_min, created_at
        FROM dbo.collection_route {hint}
        WHERE route_id = ? AND deleted_at IS NULL
        """,
        (route_id,),
    )
    return fetch_one_dict(cursor)


def insert_route(cursor: pyodbc.Cursor, data: dict[str, Any]) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.collection_route
            (route_code, route_name, zone_id, waste_stream_id,
             estimated_distance_km, estimated_duration_min)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            data["route_code"],
            data["route_name"],
            data["zone_id"],
            data["waste_stream_id"],
            data.get("estimated_distance_km"),
            data.get("estimated_duration_min"),
        ),
    )


def update_route(cursor: pyodbc.Cursor, route_id: int, updates: dict[str, Any]) -> None:
    if not updates:
        return
    set_sql = ", ".join(f"{col} = ?" for col in updates)
    cursor.execute(
        f"UPDATE dbo.collection_route SET {set_sql} WHERE route_id = ? AND deleted_at IS NULL",
        (*updates.values(), route_id),
    )


def soft_delete_route(cursor: pyodbc.Cursor, route_id: int) -> None:
    cursor.execute(
        "UPDATE dbo.collection_route SET deleted_at = SYSUTCDATETIME() WHERE route_id = ? AND deleted_at IS NULL",
        (route_id,),
    )


def list_route_stops(db: DatabaseSession, route_id: int) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                rbs.route_id,
                rbs.bin_id,
                sb.bin_code,
                rbs.stop_sequence,
                rbs.estimated_service_min,
                rbs.arm_side
            FROM dbo.route_bin_stop AS rbs
            INNER JOIN dbo.smart_bin AS sb
                ON sb.bin_id = rbs.bin_id
            WHERE rbs.route_id = ?
            ORDER BY rbs.stop_sequence ASC
            """,
            (route_id,),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def insert_route_stop(cursor: pyodbc.Cursor, route_id: int, data: dict[str, Any]) -> dict[str, Any]:
    cursor.execute(
        """
        INSERT INTO dbo.route_bin_stop
            (route_id, bin_id, stop_sequence, estimated_service_min, arm_side)
        VALUES (?, ?, ?, ?, ?);
        SELECT
            rbs.route_id, rbs.bin_id, sb.bin_code, rbs.stop_sequence,
            rbs.estimated_service_min, rbs.arm_side
        FROM dbo.route_bin_stop AS rbs
        INNER JOIN dbo.smart_bin AS sb
            ON sb.bin_id = rbs.bin_id
        WHERE rbs.route_id = ? AND rbs.bin_id = ?;
        """,
        (
            route_id,
            data["bin_id"],
            data["stop_sequence"],
            data.get("estimated_service_min"),
            data["arm_side"],
            route_id,
            data["bin_id"],
        ),
    )
    return fetch_scalar_result_set(cursor) or {}


def hard_delete_route_stop(cursor: pyodbc.Cursor, route_id: int, bin_id: int) -> int:
    cursor.execute(
        "DELETE FROM dbo.route_bin_stop WHERE route_id = ? AND bin_id = ?",
        (route_id, bin_id),
    )
    return int(cursor.rowcount)
