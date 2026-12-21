"""Repository for ops.syn_live_bin_status, smart_bin, bin_sensor_reading, and sp_flag_offline_bins."""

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


# --- Smart bins ---

def list_live_bins(
    db: DatabaseSession,
    *,
    zone_id: int | None,
    stream_code: str | None,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: list[Any] = []
    if zone_id is not None:
        clauses.append("zone_id = ?")
        params.append(zone_id)
    if stream_code:
        clauses.append("stream_code = ?")
        params.append(stream_code)
    if status:
        clauses.append("status = ?")
        params.append(status)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM ops.syn_live_bin_status {where_sql}", tuple(params))
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT
                bin_id,
                bin_code,
                zone_id,
                zone_code,
                zone_name,
                waste_stream_id,
                stream_code,
                stream_name,
                location_lat,
                location_lng,
                capacity_liters,
                alert_threshold_pct,
                current_fill_pct,
                last_reading_at,
                status,
                installed_date
            FROM ops.syn_live_bin_status
            {where_sql}
            ORDER BY bin_id ASC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (*params, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_bin_by_id(
    cursor: pyodbc.Cursor, bin_id: int, *, lock_for_update: bool = False
) -> dict[str, Any] | None:
    hint = "WITH (UPDLOCK, HOLDLOCK)" if lock_for_update else ""
    cursor.execute(
        f"""
        SELECT
            bin_id,
            bin_code,
            zone_id,
            waste_stream_id,
            location_lat,
            location_lng,
            capacity_liters,
            empty_depth_cm,
            full_depth_cm,
            alert_threshold_pct,
            current_fill_pct,
            last_reading_at,
            status,
            installed_date,
            created_at
        FROM dbo.smart_bin {hint}
        WHERE bin_id = ? AND deleted_at IS NULL
        """,
        (bin_id,),
    )
    return fetch_one_dict(cursor)


def insert_bin(cursor: pyodbc.Cursor, data: dict[str, Any]) -> int:
    return execute_scalar_identity(
        cursor,
        """
        INSERT INTO dbo.smart_bin
            (bin_code, zone_id, waste_stream_id, location_lat, location_lng,
             capacity_liters, empty_depth_cm, full_depth_cm, alert_threshold_pct, installed_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["bin_code"],
            data["zone_id"],
            data["waste_stream_id"],
            data["location_lat"],
            data["location_lng"],
            data["capacity_liters"],
            data["empty_depth_cm"],
            data["full_depth_cm"],
            data["alert_threshold_pct"],
            data.get("installed_date"),
        ),
    )


def update_bin(cursor: pyodbc.Cursor, bin_id: int, updates: dict[str, Any]) -> None:
    if not updates:
        return
    set_sql = ", ".join(f"{col} = ?" for col in updates)
    cursor.execute(
        f"UPDATE dbo.smart_bin SET {set_sql} WHERE bin_id = ? AND deleted_at IS NULL",
        (*updates.values(), bin_id),
    )


def soft_delete_bin(cursor: pyodbc.Cursor, bin_id: int) -> None:
    cursor.execute(
        "UPDATE dbo.smart_bin SET deleted_at = SYSUTCDATETIME() WHERE bin_id = ? AND deleted_at IS NULL",
        (bin_id,),
    )


# --- Sensor telemetry & offline-bin procedure ---

def list_readings(
    db: DatabaseSession, bin_id: int, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    cursor = db.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM dbo.bin_sensor_reading WHERE bin_id = ?", (bin_id,)
        )
        total = int(cursor.fetchone()[0])
        cursor.execute(
            """
            SELECT
                bin_id,
                reading_at,
                measured_distance_cm,
                fill_pct,
                temperature_c,
                battery_pct,
                is_tilted,
                rssi_dbm,
                received_at
            FROM dbo.bin_sensor_reading
            WHERE bin_id = ?
            ORDER BY reading_at DESC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (bin_id, offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def insert_reading(
    cursor: pyodbc.Cursor,
    *,
    bin_id: int,
    reading_at: datetime,
    measured_distance_cm: Decimal,
    fill_pct: Decimal,
    temperature_c: Decimal | None,
    battery_pct: Decimal | None,
    is_tilted: bool,
    rssi_dbm: int | None,
) -> dict[str, Any]:
    cursor.execute(
        """
        INSERT INTO dbo.bin_sensor_reading
            (bin_id, reading_at, measured_distance_cm, fill_pct, temperature_c, battery_pct, is_tilted, rssi_dbm)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        SELECT
            bin_id, reading_at, measured_distance_cm, fill_pct, temperature_c,
            battery_pct, is_tilted, rssi_dbm, received_at
        FROM dbo.bin_sensor_reading
        WHERE bin_id = ? AND reading_at = ?;
        """,
        (
            bin_id,
            reading_at,
            measured_distance_cm,
            fill_pct,
            temperature_c,
            battery_pct,
            1 if is_tilted else 0,
            rssi_dbm,
            bin_id,
            reading_at,
        ),
    )
    return fetch_scalar_result_set(cursor) or {}


def update_bin_snapshot(
    cursor: pyodbc.Cursor,
    *,
    bin_id: int,
    fill_pct: Decimal,
    reading_at: datetime,
    new_status: str,
) -> None:
    cursor.execute(
        """
        UPDATE dbo.smart_bin
        SET current_fill_pct = ?, last_reading_at = ?, status = ?
        WHERE bin_id = ? AND deleted_at IS NULL
        """,
        (fill_pct, reading_at, new_status, bin_id),
    )


def exec_flag_offline_bins(
    db: DatabaseSession, *, hours_threshold: int, actor_user_id: int
) -> int:
    with db.transaction() as cursor:
        cursor.execute(
            "EXEC dbo.sp_flag_offline_bins @hours_threshold = ?, @actor_user_id = ?",
            (hours_threshold, actor_user_id),
        )
        row = fetch_scalar_result_set(cursor)
        return int(row["flagged_offline_count"]) if row else 0
