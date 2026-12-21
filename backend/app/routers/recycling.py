"""Recycling center intake, processing batch, and material output routes (M4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import NotFoundError
from app.core.security import ROLES_INSPECTOR_ADMIN, CurrentUser, require_roles
from app.repositories import recycling_repo
from app.schemas.common import PaginatedResponse
from app.schemas.recycling import (
    BatchCreate,
    BatchOut,
    BatchUpdate,
    IncomingTripOut,
    IntakeLoadCreate,
    IntakeLoadOut,
    MaterialOutputCreate,
    MaterialOutputOut,
)
from app.services import recycling_service

router = APIRouter(tags=["Recycling Operations (M4)"])


@router.get("/recycling/incoming-trips", response_model=list[IncomingTripOut])
def list_incoming_trips(
    _user: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> list[IncomingTripOut]:
    return [IncomingTripOut(**r) for r in recycling_repo.list_incoming_trips(db)]


@router.get("/intake-loads", response_model=PaginatedResponse[IntakeLoadOut])
def list_intake_loads(
    center_id: int | None = Query(default=None, ge=1),
    batch_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[IntakeLoadOut]:
    items, total = recycling_repo.list_intake_loads(
        db, center_id=center_id, batch_id=batch_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[IntakeLoadOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.post("/intake-loads", response_model=IntakeLoadOut, status_code=status.HTTP_201_CREATED)
def create_intake_load(
    payload: IntakeLoadCreate,
    _actor: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> IntakeLoadOut:
    return recycling_service.create_intake_load(db, payload)


@router.get("/batches", response_model=PaginatedResponse[BatchOut])
def list_batches(
    center_id: int | None = Query(default=None, ge=1),
    batch_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[BatchOut]:
    items, total = recycling_repo.list_batches(
        db, center_id=center_id, batch_status=batch_status, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[BatchOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/batches/{batch_id}", response_model=BatchOut)
def get_batch(
    batch_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> BatchOut:
    cursor = db.cursor()
    try:
        row = recycling_repo.get_batch_by_id(cursor, batch_id)
        if row is None:
            raise NotFoundError(f"Processing batch {batch_id} not found.")
        total_accepted, total_output = recycling_repo.get_batch_mass_balance_locked(
            cursor, batch_id, lock_for_update=False
        )
    finally:
        cursor.close()
    return BatchOut(**row, total_accepted_kg=total_accepted, total_output_kg=total_output)


@router.post("/batches", response_model=BatchOut, status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: BatchCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> BatchOut:
    return recycling_service.create_batch(db, payload, actor.user_account_id)


@router.patch("/batches/{batch_id}", response_model=BatchOut)
def update_batch(
    batch_id: int,
    payload: BatchUpdate,
    actor: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> BatchOut:
    return recycling_service.update_batch(db, batch_id, payload, actor.user_account_id)


@router.get("/batches/{batch_id}/outputs", response_model=list[MaterialOutputOut])
def list_batch_outputs(
    batch_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> list[MaterialOutputOut]:
    return [MaterialOutputOut(**r) for r in recycling_repo.list_batch_outputs(db, batch_id)]


@router.post(
    "/batches/{batch_id}/outputs",
    response_model=MaterialOutputOut,
    status_code=status.HTTP_201_CREATED,
)
def add_batch_output(
    batch_id: int,
    payload: MaterialOutputCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_INSPECTOR_ADMIN)),
    db: DatabaseSession = Depends(get_db),
) -> MaterialOutputOut:
    return recycling_service.add_batch_output(db, batch_id, payload, actor.user_account_id)
