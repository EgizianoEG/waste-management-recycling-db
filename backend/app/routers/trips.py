"""Collection trips, driver assigned stops, and bin pickup routes (M3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import (
    ROLES_ADMIN_DISPATCH,
    ROLES_STAFF,
    ROLES_TRIP_ACTORS,
    CurrentUser,
    require_roles,
)
from app.repositories import trips_repo
from app.schemas.common import PaginatedResponse
from app.schemas.fleet import (
    DriverAssignedStopOut,
    PickupCreate,
    PickupOut,
    TripCreate,
    TripOut,
    TripUpdate,
)
from app.services import fleet_trips_service

router = APIRouter(tags=["Collection Trips & Pickups (M3)"])


@router.get("/trips", response_model=PaginatedResponse[TripOut])
def list_trips(
    trip_status: str | None = Query(default=None, alias="status"),
    driver_id: int | None = Query(default=None, ge=1),
    truck_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[TripOut]:
    effective_driver = current_user.employee_id if current_user.role_code == "APP_DRIVER" else driver_id
    items, total = trips_repo.list_trips(
        db,
        trip_status=trip_status,
        driver_id=effective_driver,
        truck_id=truck_id,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=[TripOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/trips/driver/assigned-stops", response_model=list[DriverAssignedStopOut])
def list_driver_assigned_stops(
    trip_id: int | None = Query(default=None, ge=1),
    driver_id: int | None = Query(default=None, ge=1),
    current_user: CurrentUser = Depends(require_roles(*ROLES_TRIP_ACTORS)),
    db: DatabaseSession = Depends(get_db),
) -> list[DriverAssignedStopOut]:
    effective_driver = current_user.employee_id if current_user.role_code == "APP_DRIVER" else driver_id
    return [
        DriverAssignedStopOut(**r)
        for r in trips_repo.list_driver_assigned_stops(
            db, driver_id=effective_driver, trip_id=trip_id
        )
    ]


@router.get("/trips/{trip_id}", response_model=TripOut)
def get_trip(
    trip_id: int,
    current_user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> TripOut:
    cursor = db.cursor()
    try:
        row = trips_repo.get_trip_by_id(cursor, trip_id)
    finally:
        cursor.close()
    if row is None:
        raise NotFoundError(f"Collection trip {trip_id} not found.")
    if current_user.role_code == "APP_DRIVER":
        if current_user.employee_id is None or int(row["driver_id"]) != current_user.employee_id:
            raise ForbiddenError("Drivers may only view their own assigned trips.")
    return TripOut(**row)


@router.post("/trips", response_model=TripOut, status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: TripCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> TripOut:
    return fleet_trips_service.create_trip(db, payload, actor.user_account_id)


@router.patch("/trips/{trip_id}", response_model=TripOut)
def update_trip(
    trip_id: int,
    payload: TripUpdate,
    actor: CurrentUser = Depends(require_roles(*ROLES_TRIP_ACTORS)),
    db: DatabaseSession = Depends(get_db),
) -> TripOut:
    return fleet_trips_service.update_trip(db, trip_id, payload, actor)


@router.delete(
    "/trips/{trip_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Hard SQL DELETE allowed only for SCHEDULED trips with no dependent rows (REQ-22).",
)
def delete_trip(
    trip_id: int,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    fleet_trips_service.delete_trip(db, trip_id, actor.user_account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/trips/{trip_id}/pickups", response_model=list[PickupOut])
def list_pickups(
    trip_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> list[PickupOut]:
    return [PickupOut(**r) for r in trips_repo.list_pickups(db, trip_id)]


@router.post(
    "/trips/{trip_id}/pickups",
    response_model=PickupOut,
    status_code=status.HTTP_201_CREATED,
)
def log_pickup(
    trip_id: int,
    payload: PickupCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_TRIP_ACTORS)),
    db: DatabaseSession = Depends(get_db),
) -> PickupOut:
    return fleet_trips_service.log_pickup(db, trip_id, payload, actor)
