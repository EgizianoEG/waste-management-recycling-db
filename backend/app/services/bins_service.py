"""Business logic for smart bins and sensor reading ingestion (FR-02, FR-03, FR-04)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core.database import DatabaseSession
from app.core.errors import BusinessRuleError, NotFoundError
from app.repositories import bins_repo
from app.schemas.bins import (
    SensorReadingCreate,
    SensorReadingOut,
    SmartBinCreate,
    SmartBinOut,
    SmartBinUpdate,
)
from app.services import audit_service


def compute_fill_pct(
    empty_depth_cm: Decimal, full_depth_cm: Decimal, measured_distance_cm: Decimal
) -> Decimal:
    """Clamped fill percentage rounded to 2 decimal places (DECIMAL(5,2))."""
    span = empty_depth_cm - full_depth_cm
    if span <= 0:
        raise BusinessRuleError("Invalid bin calibration depths (empty must exceed full).")
    raw_pct = ((empty_depth_cm - measured_distance_cm) / span) * Decimal("100")
    clamped = max(Decimal("0"), min(Decimal("100"), raw_pct))
    return clamped.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_next_bin_status(
    current_status: str,
    fill_pct: Decimal,
    alert_threshold_pct: Decimal,
    temperature_c: Decimal | None,
    battery_pct: Decimal | None,
    is_tilted: bool,
) -> str:
    """Precedence: MAINTENANCE > OVERFLOWING > ALERT_FULL > ACTIVE.

    Never auto-reactivates RETIRED bins; fresh readings clear SENSOR_OFFLINE.
    """
    if current_status == "RETIRED":
        return "RETIRED"
    fault = (
        is_tilted
        or (temperature_c is not None and temperature_c >= Decimal("60"))
        or (battery_pct is not None and battery_pct < Decimal("15"))
    )
    if fault:
        return "MAINTENANCE"
    if fill_pct >= Decimal("95.00"):
        return "OVERFLOWING"
    if fill_pct >= alert_threshold_pct:
        return "ALERT_FULL"
    return "ACTIVE"


def create_bin(db: DatabaseSession, payload: SmartBinCreate, actor_user_id: int) -> SmartBinOut:
    data = payload.model_dump()
    with db.transaction() as cursor:
        new_id = bins_repo.insert_bin(cursor, data)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="smart_bin",
            record_pk=new_id,
            action="INSERT",
            after=data,
        )
        row = bins_repo.get_bin_by_id(cursor, new_id)
    return SmartBinOut(**(row or {}))


def update_bin(
    db: DatabaseSession, bin_id: int, payload: SmartBinUpdate, actor_user_id: int
) -> SmartBinOut:
    updates: dict[str, Any] = payload.model_dump(exclude_unset=True)
    with db.transaction() as cursor:
        before = bins_repo.get_bin_by_id(cursor, bin_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Smart bin {bin_id} not found.")
        empty = updates.get("empty_depth_cm", before["empty_depth_cm"])
        full = updates.get("full_depth_cm", before["full_depth_cm"])
        if empty <= full:
            raise BusinessRuleError("empty_depth_cm must be strictly greater than full_depth_cm.")
        if updates:
            bins_repo.update_bin(cursor, bin_id, updates)
            audit_service.log_mutation(
                cursor,
                actor_user_id=actor_user_id,
                table_name="smart_bin",
                record_pk=bin_id,
                action="UPDATE",
                before=before,
                after=updates,
            )
        after = bins_repo.get_bin_by_id(cursor, bin_id)
    return SmartBinOut(**(after or {}))


def delete_bin(db: DatabaseSession, bin_id: int, actor_user_id: int) -> None:
    with db.transaction() as cursor:
        before = bins_repo.get_bin_by_id(cursor, bin_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Smart bin {bin_id} not found.")
        bins_repo.soft_delete_bin(cursor, bin_id)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="smart_bin",
            record_pk=bin_id,
            action="SOFT_DELETE",
            before=before,
        )


def ingest_reading(
    db: DatabaseSession, bin_id: int, payload: SensorReadingCreate, actor_user_id: int
) -> SensorReadingOut:
    reading_at = (payload.reading_at or datetime.now(timezone.utc)).replace(
        tzinfo=None, microsecond=0
    )
    with db.transaction() as cursor:
        bin_row = bins_repo.get_bin_by_id(cursor, bin_id, lock_for_update=True)
        if bin_row is None:
            raise NotFoundError(f"Smart bin {bin_id} not found.")

        fill_pct = compute_fill_pct(
            Decimal(str(bin_row["empty_depth_cm"])),
            Decimal(str(bin_row["full_depth_cm"])),
            payload.measured_distance_cm,
        )
        new_status = compute_next_bin_status(
            str(bin_row["status"]),
            fill_pct,
            Decimal(str(bin_row["alert_threshold_pct"])),
            payload.temperature_c,
            payload.battery_pct,
            payload.is_tilted,
        )
        inserted = bins_repo.insert_reading(
            cursor,
            bin_id=bin_id,
            reading_at=reading_at,
            measured_distance_cm=payload.measured_distance_cm,
            fill_pct=fill_pct,
            temperature_c=payload.temperature_c,
            battery_pct=payload.battery_pct,
            is_tilted=payload.is_tilted,
            rssi_dbm=payload.rssi_dbm,
        )
        bins_repo.update_bin_snapshot(
            cursor,
            bin_id=bin_id,
            fill_pct=fill_pct,
            reading_at=reading_at,
            new_status=new_status,
        )
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="smart_bin",
            record_pk=bin_id,
            action="UPDATE",
            before={"current_fill_pct": str(bin_row["current_fill_pct"]), "status": bin_row["status"]},
            after={"current_fill_pct": str(fill_pct), "status": new_status, "reading_at": str(reading_at)},
        )

    return SensorReadingOut(**inserted, resulting_bin_status=new_status)
