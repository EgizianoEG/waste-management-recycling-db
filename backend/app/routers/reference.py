"""Reference data CRUD, staff dropdowns, and public zone schedule endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import NotFoundError
from app.core.security import CurrentUser, get_current_user, require_roles
from app.repositories import reference_repo
from app.schemas.common import PaginatedResponse
from app.schemas.reference import (
    DriverOut,
    EmployeeOut,
    InspectorOut,
    PublicScheduleOut,
    RecyclingCenterCreate,
    RecyclingCenterOut,
    RecyclingCenterUpdate,
    WasteCodeCreate,
    WasteCodeOut,
    WasteCodeUpdate,
    WasteStreamCreate,
    WasteStreamOut,
    WasteStreamUpdate,
    ZoneCreate,
    ZoneOut,
    ZoneUpdate,
)

router = APIRouter(tags=["Reference Data & Public Schedules"])


# --- Zones (GET is public so citizen registration can load zone options) ---

@router.get("/zones", response_model=PaginatedResponse[ZoneOut])
def list_zones(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[ZoneOut]:
    items, total = reference_repo.list_ref(db, "zone", limit, offset)
    return PaginatedResponse(items=[ZoneOut(**r) for r in items], total=total, limit=limit, offset=offset)


@router.post("/zones", response_model=ZoneOut, status_code=status.HTTP_201_CREATED)
def create_zone(
    payload: ZoneCreate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> ZoneOut:
    return ZoneOut(**reference_repo.create_ref(db, "zone", payload.model_dump(), admin.user_account_id))


@router.patch("/zones/{zone_id}", response_model=ZoneOut)
def update_zone(
    zone_id: int,
    payload: ZoneUpdate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> ZoneOut:
    row = reference_repo.update_ref(
        db, "zone", zone_id, payload.model_dump(exclude_unset=True), admin.user_account_id
    )
    if row is None:
        raise NotFoundError(f"Zone {zone_id} not found.")
    return ZoneOut(**row)


@router.delete("/zones/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_zone(
    zone_id: int,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    if not reference_repo.soft_delete_ref(db, "zone", zone_id, admin.user_account_id):
        raise NotFoundError(f"Zone {zone_id} not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Waste Codes ---

@router.get("/waste-codes", response_model=PaginatedResponse[WasteCodeOut])
def list_waste_codes(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(get_current_user),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[WasteCodeOut]:
    items, total = reference_repo.list_ref(db, "waste_code", limit, offset)
    return PaginatedResponse(
        items=[WasteCodeOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.post("/waste-codes", response_model=WasteCodeOut, status_code=status.HTTP_201_CREATED)
def create_waste_code(
    payload: WasteCodeCreate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> WasteCodeOut:
    return WasteCodeOut(
        **reference_repo.create_ref(db, "waste_code", payload.model_dump(), admin.user_account_id)
    )


@router.patch("/waste-codes/{waste_code_id}", response_model=WasteCodeOut)
def update_waste_code(
    waste_code_id: int,
    payload: WasteCodeUpdate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> WasteCodeOut:
    row = reference_repo.update_ref(
        db, "waste_code", waste_code_id, payload.model_dump(exclude_unset=True), admin.user_account_id
    )
    if row is None:
        raise NotFoundError(f"Waste code {waste_code_id} not found.")
    return WasteCodeOut(**row)


@router.delete("/waste-codes/{waste_code_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_waste_code(
    waste_code_id: int,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    if not reference_repo.soft_delete_ref(db, "waste_code", waste_code_id, admin.user_account_id):
        raise NotFoundError(f"Waste code {waste_code_id} not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Waste Streams ---

@router.get("/waste-streams", response_model=PaginatedResponse[WasteStreamOut])
def list_waste_streams(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(get_current_user),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[WasteStreamOut]:
    items, total = reference_repo.list_ref(db, "waste_stream", limit, offset)
    return PaginatedResponse(
        items=[WasteStreamOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.post("/waste-streams", response_model=WasteStreamOut, status_code=status.HTTP_201_CREATED)
def create_waste_stream(
    payload: WasteStreamCreate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> WasteStreamOut:
    return WasteStreamOut(
        **reference_repo.create_ref(db, "waste_stream", payload.model_dump(), admin.user_account_id)
    )


@router.patch("/waste-streams/{waste_stream_id}", response_model=WasteStreamOut)
def update_waste_stream(
    waste_stream_id: int,
    payload: WasteStreamUpdate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> WasteStreamOut:
    row = reference_repo.update_ref(
        db, "waste_stream", waste_stream_id, payload.model_dump(exclude_unset=True), admin.user_account_id
    )
    if row is None:
        raise NotFoundError(f"Waste stream {waste_stream_id} not found.")
    return WasteStreamOut(**row)


@router.delete("/waste-streams/{waste_stream_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_waste_stream(
    waste_stream_id: int,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    if not reference_repo.soft_delete_ref(db, "waste_stream", waste_stream_id, admin.user_account_id):
        raise NotFoundError(f"Waste stream {waste_stream_id} not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Recycling Centers ---

@router.get("/recycling-centers", response_model=PaginatedResponse[RecyclingCenterOut])
def list_recycling_centers(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(get_current_user),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[RecyclingCenterOut]:
    items, total = reference_repo.list_ref(db, "recycling_center", limit, offset)
    return PaginatedResponse(
        items=[RecyclingCenterOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.post(
    "/recycling-centers", response_model=RecyclingCenterOut, status_code=status.HTTP_201_CREATED
)
def create_recycling_center(
    payload: RecyclingCenterCreate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> RecyclingCenterOut:
    return RecyclingCenterOut(
        **reference_repo.create_ref(
            db, "recycling_center", payload.model_dump(), admin.user_account_id
        )
    )


@router.patch("/recycling-centers/{center_id}", response_model=RecyclingCenterOut)
def update_recycling_center(
    center_id: int,
    payload: RecyclingCenterUpdate,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> RecyclingCenterOut:
    row = reference_repo.update_ref(
        db, "recycling_center", center_id, payload.model_dump(exclude_unset=True), admin.user_account_id
    )
    if row is None:
        raise NotFoundError(f"Recycling center {center_id} not found.")
    return RecyclingCenterOut(**row)


@router.delete("/recycling-centers/{center_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recycling_center(
    center_id: int,
    admin: CurrentUser = Depends(require_roles("APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    if not reference_repo.soft_delete_ref(db, "recycling_center", center_id, admin.user_account_id):
        raise NotFoundError(f"Recycling center {center_id} not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Staff Dropdowns (Read-only in MVP; salary_egp strictly APP_ADMIN only) ---

@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(
    current_user: CurrentUser = Depends(
        require_roles("APP_ADMIN", "APP_DISPATCHER", "APP_INSPECTOR")
    ),
    db: DatabaseSession = Depends(get_db),
) -> list[EmployeeOut]:
    include_salary = current_user.role_code == "APP_ADMIN"
    return [EmployeeOut(**r) for r in reference_repo.list_employees(db, include_salary)]


@router.get("/drivers", response_model=list[DriverOut])
def list_drivers(
    _user: CurrentUser = Depends(require_roles("APP_ADMIN", "APP_DISPATCHER", "APP_INSPECTOR")),
    db: DatabaseSession = Depends(get_db),
) -> list[DriverOut]:
    return [DriverOut(**r) for r in reference_repo.list_drivers(db)]


@router.get("/inspectors", response_model=list[InspectorOut])
def list_inspectors(
    _user: CurrentUser = Depends(require_roles("APP_ADMIN", "APP_DISPATCHER", "APP_INSPECTOR")),
    db: DatabaseSession = Depends(get_db),
) -> list[InspectorOut]:
    return [InspectorOut(**r) for r in reference_repo.list_inspectors(db)]


# --- Public Zone Schedules ---

@router.get("/schedules/public", response_model=list[PublicScheduleOut])
def list_public_schedules(
    zone_code: str | None = Query(default=None),
    stream_code: str | None = Query(default=None),
    db: DatabaseSession = Depends(get_db),
) -> list[PublicScheduleOut]:
    return [
        PublicScheduleOut(**r)
        for r in reference_repo.list_public_schedules(
            db, zone_code=zone_code, stream_code=stream_code
        )
    ]
