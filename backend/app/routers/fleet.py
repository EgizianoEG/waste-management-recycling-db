"""Fleet, stream compatibility, route, and route-stop routes (M2-M3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import NotFoundError
from app.core.security import ROLES_ADMIN_DISPATCH, ROLES_STAFF, CurrentUser, require_roles
from app.repositories import fleet_repo
from app.schemas.common import PaginatedResponse
from app.schemas.fleet import (
    RouteCreate,
    RouteOut,
    RouteStopCreate,
    RouteStopOut,
    RouteUpdate,
    TruckCreate,
    TruckOut,
    TruckStreamLinkCreate,
    TruckStreamLinkOut,
    TruckUpdate,
    TruckViewOut,
)
from app.services import fleet_trips_service

router = APIRouter(tags=["Fleet & Routes (M2-M3)"])


@router.get("/trucks", response_model=PaginatedResponse[TruckViewOut])
def list_trucks(
    truck_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[TruckViewOut]:
    items, total = fleet_repo.list_active_fleet(db, status=truck_status, limit=limit, offset=offset)
    return PaginatedResponse(
        items=[TruckViewOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/trucks/{truck_id}", response_model=TruckOut)
def get_truck(
    truck_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> TruckOut:
    cursor = db.cursor()
    try:
        row = fleet_repo.get_truck_by_id(cursor, truck_id)
    finally:
        cursor.close()
    if row is None:
        raise NotFoundError(f"Truck {truck_id} not found.")
    return TruckOut(**row)


@router.post("/trucks", response_model=TruckOut, status_code=status.HTTP_201_CREATED)
def create_truck(
    payload: TruckCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> TruckOut:
    return fleet_trips_service.create_truck(db, payload, actor.user_account_id)


@router.patch("/trucks/{truck_id}", response_model=TruckOut)
def update_truck(
    truck_id: int,
    payload: TruckUpdate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> TruckOut:
    return fleet_trips_service.update_truck(db, truck_id, payload, actor.user_account_id)


@router.delete("/trucks/{truck_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_truck(
    truck_id: int,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    fleet_trips_service.delete_truck(db, truck_id, actor.user_account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/trucks/{truck_id}/streams", response_model=list[TruckStreamLinkOut])
def list_truck_streams(
    truck_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> list[TruckStreamLinkOut]:
    return [TruckStreamLinkOut(**r) for r in fleet_repo.list_truck_streams(db, truck_id)]


@router.post(
    "/trucks/{truck_id}/streams",
    response_model=TruckStreamLinkOut,
    status_code=status.HTTP_201_CREATED,
)
def add_truck_stream(
    truck_id: int,
    payload: TruckStreamLinkCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> TruckStreamLinkOut:
    return fleet_trips_service.add_truck_stream(
        db, truck_id, payload.waste_stream_id, actor.user_account_id
    )


@router.delete(
    "/trucks/{truck_id}/streams/{waste_stream_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Hard SQL DELETE on dbo.truck_stream_compatibility (REQ-22).",
)
def remove_truck_stream(
    truck_id: int,
    waste_stream_id: int,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    fleet_trips_service.remove_truck_stream(
        db, truck_id, waste_stream_id, actor.user_account_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/routes", response_model=PaginatedResponse[RouteOut])
def list_routes(
    zone_id: int | None = Query(default=None, ge=1),
    waste_stream_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[RouteOut]:
    items, total = fleet_repo.list_routes(
        db, zone_id=zone_id, waste_stream_id=waste_stream_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[RouteOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/routes/{route_id}", response_model=RouteOut)
def get_route(
    route_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> RouteOut:
    cursor = db.cursor()
    try:
        row = fleet_repo.get_route_by_id(cursor, route_id)
    finally:
        cursor.close()
    if row is None:
        raise NotFoundError(f"Collection route {route_id} not found.")
    return RouteOut(**row)


@router.post("/routes", response_model=RouteOut, status_code=status.HTTP_201_CREATED)
def create_route(
    payload: RouteCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> RouteOut:
    return fleet_trips_service.create_route(db, payload, actor.user_account_id)


@router.patch("/routes/{route_id}", response_model=RouteOut)
def update_route(
    route_id: int,
    payload: RouteUpdate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> RouteOut:
    return fleet_trips_service.update_route(db, route_id, payload, actor.user_account_id)


@router.delete("/routes/{route_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_route(
    route_id: int,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    fleet_trips_service.delete_route(db, route_id, actor.user_account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/routes/{route_id}/stops", response_model=list[RouteStopOut])
def list_route_stops(
    route_id: int,
    _user: CurrentUser = Depends(require_roles(*ROLES_STAFF)),
    db: DatabaseSession = Depends(get_db),
) -> list[RouteStopOut]:
    return [RouteStopOut(**r) for r in fleet_repo.list_route_stops(db, route_id)]


@router.post(
    "/routes/{route_id}/stops",
    response_model=RouteStopOut,
    status_code=status.HTTP_201_CREATED,
)
def add_route_stop(
    route_id: int,
    payload: RouteStopCreate,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> RouteStopOut:
    return fleet_trips_service.add_route_stop(db, route_id, payload, actor.user_account_id)


@router.delete(
    "/routes/{route_id}/stops/{bin_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Hard SQL DELETE on dbo.route_bin_stop (REQ-22).",
)
def remove_route_stop(
    route_id: int,
    bin_id: int,
    actor: CurrentUser = Depends(require_roles(*ROLES_ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> Response:
    fleet_trips_service.remove_route_stop(db, route_id, bin_id, actor.user_account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
