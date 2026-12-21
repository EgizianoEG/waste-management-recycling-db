"""Smart bins, sensor telemetry, and sp_flag_offline_bins routes (M1)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import NotFoundError
from app.core.security import CurrentUser, require_roles
from app.repositories import bins_repo
from app.schemas.bins import (
    FlagOfflineRequest,
    FlagOfflineResult,
    SensorReadingCreate,
    SensorReadingOut,
    SmartBinCreate,
    SmartBinOut,
    SmartBinUpdate,
    SmartBinViewOut,
)
from app.schemas.common import PaginatedResponse
from app.services import bins_service

router = APIRouter(tags=["Smart Bins (M1)"])

STAFF_AND_ANALYST = ("APP_ADMIN", "APP_DISPATCHER", "APP_DRIVER", "APP_INSPECTOR", "APP_ANALYST")
STAFF_ROLES = ("APP_ADMIN", "APP_DISPATCHER", "APP_DRIVER", "APP_INSPECTOR")
ADMIN_DISPATCH = ("APP_ADMIN", "APP_DISPATCHER")


@router.get("/bins", response_model=PaginatedResponse[SmartBinViewOut])
def list_bins(
    zone_id: int | None = Query(default=None, ge=1),
    stream_code: str | None = Query(default=None),
    bin_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*STAFF_AND_ANALYST)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[SmartBinViewOut]:
    items, total = bins_repo.list_live_bins(
        db, zone_id=zone_id, stream_code=stream_code, status=bin_status, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[SmartBinViewOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/bins/{bin_id}", response_model=SmartBinOut)
def get_bin(
    bin_id: int,
    _user: CurrentUser = Depends(require_roles(*STAFF_ROLES)),
    db: DatabaseSession = Depends(get_db),
) -> SmartBinOut:
    cursor = db.cursor()
    try:
        row = bins_repo.get_bin_by_id(cursor, bin_id)
    finally:
        cursor.close()
    if row is None:
        raise NotFoundError(f"Smart bin {bin_id} not found.")
    return SmartBinOut(**row)


@router.post("/bins", response_model=SmartBinOut, status_code=status.HTTP_201_CREATED)
def create_bin(
    payload: SmartBinCreate,
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> SmartBinOut:
    return bins_service.create_bin(db, payload, actor.user_account_id)


@router.patch("/bins/{bin_id}", response_model=SmartBinOut)
def update_bin(
    bin_id: int,
    payload: SmartBinUpdate,
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> SmartBinOut:
    return bins_service.update_bin(db, bin_id, payload, actor.user_account_id)


@router.delete("/bins/{bin_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bin(
    bin_id: int,
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    bins_service.delete_bin(db, bin_id, actor.user_account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/bins/{bin_id}/readings", response_model=PaginatedResponse[SensorReadingOut])
def list_bin_readings(
    bin_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*STAFF_ROLES)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[SensorReadingOut]:
    items, total = bins_repo.list_readings(db, bin_id, limit, offset)
    return PaginatedResponse(
        items=[SensorReadingOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.post(
    "/bins/{bin_id}/readings",
    response_model=SensorReadingOut,
    status_code=status.HTTP_201_CREATED,
)
def ingest_bin_reading(
    bin_id: int,
    payload: SensorReadingCreate,
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> SensorReadingOut:
    return bins_service.ingest_reading(db, bin_id, payload, actor.user_account_id)


@router.post("/maintenance/flag-offline-bins", response_model=FlagOfflineResult)
def flag_offline_bins(
    payload: FlagOfflineRequest = FlagOfflineRequest(),
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> FlagOfflineResult:
    count = bins_repo.exec_flag_offline_bins(
        db, hours_threshold=payload.hours_threshold, actor_user_id=actor.user_account_id
    )
    return FlagOfflineResult(hours_threshold=payload.hours_threshold, flagged_offline_count=count)
