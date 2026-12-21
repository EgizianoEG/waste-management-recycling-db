"""Business logic for fleet, routes, trip dispatch, and bin pickup logging (FR-05..FR-13)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.core.errors import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.security import CurrentUser
from app.repositories import bins_repo, fleet_repo, trips_repo
from app.schemas.fleet import (
    PickupCreate,
    PickupOut,
    RouteCreate,
    RouteOut,
    RouteStopCreate,
    RouteStopOut,
    RouteUpdate,
    TripCreate,
    TripOut,
    TripUpdate,
    TruckCreate,
    TruckOut,
    TruckStreamLinkOut,
    TruckUpdate,
)
from app.services import audit_service


# --- Dispatch eligibility validation ---

def _validate_dispatch_eligibility(
    cursor: pyodbc.Cursor,
    *,
    route_id: int,
    truck_id: int,
    driver_id: int,
    trip_date: date,
    check_overlap: bool,
    exclude_trip_id: int | None = None,
) -> None:
    route_info = trips_repo.get_route_stream_info(cursor, route_id)
    if route_info is None:
        raise NotFoundError(f"Collection route {route_id} not found.")

    truck = fleet_repo.get_truck_by_id(cursor, truck_id)
    if truck is None:
        raise NotFoundError(f"Truck {truck_id} not found.")
    if str(truck["status"]) not in ("ACTIVE", "IN_SERVICE"):
        raise BusinessRuleError(
            f"Truck {truck_id} is not available for dispatch (status: {truck['status']})."
        )

    waste_stream_id = int(route_info["waste_stream_id"])
    if not trips_repo.is_truck_stream_compatible(cursor, truck_id, waste_stream_id):
        raise BusinessRuleError(
            f"Truck {truck_id} is not compatible with waste stream '{route_info['stream_code']}'."
        )

    driver = trips_repo.get_driver_eligibility(cursor, driver_id)
    if driver is None or driver["employee_deleted_at"] is not None:
        raise NotFoundError(f"Driver {driver_id} not found or inactive.")
    if driver["account_is_active"] is not None and not bool(driver["account_is_active"]):
        raise BusinessRuleError(f"Driver {driver_id} user account is inactive.")
    if driver["license_expiry_date"] < trip_date:
        raise BusinessRuleError(
            f"Driver {driver_id} license expired on {driver['license_expiry_date']}."
        )
    if bool(route_info["is_hazmat_required"]) and not bool(driver["is_hazmat_certified"]):
        raise BusinessRuleError(
            f"Route stream '{route_info['stream_code']}' requires a hazmat-certified driver."
        )

    if check_overlap and trips_repo.has_in_progress_overlap(
        cursor, truck_id=truck_id, driver_id=driver_id, exclude_trip_id=exclude_trip_id
    ):
        raise ConflictError(
            "Truck or driver is already assigned to another IN_PROGRESS trip.",
            code="TRIP_OVERLAP",
        )


# --- Trucks & stream compatibility ---

def create_truck(db: DatabaseSession, payload: TruckCreate, actor_user_id: int) -> TruckOut:
    data = payload.model_dump()
    with db.transaction() as cursor:
        new_id = fleet_repo.insert_truck(cursor, data)
        audit_service.log_mutation(
            cursor, actor_user_id=actor_user_id, table_name="truck", record_pk=new_id, action="INSERT", after=data
        )
        row = fleet_repo.get_truck_by_id(cursor, new_id)
    return TruckOut(**(row or {}))


def update_truck(
    db: DatabaseSession, truck_id: int, payload: TruckUpdate, actor_user_id: int
) -> TruckOut:
    updates = payload.model_dump(exclude_unset=True)
    with db.transaction() as cursor:
        before = fleet_repo.get_truck_by_id(cursor, truck_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Truck {truck_id} not found.")
        if updates.get("status") in ("MAINTENANCE", "RETIRED"):
            if fleet_repo.truck_has_in_progress_trip(cursor, truck_id):
                raise ConflictError(
                    "Cannot move truck to MAINTENANCE or RETIRED while assigned to an IN_PROGRESS trip.",
                    code="TRUCK_IN_USE",
                )
        if updates:
            fleet_repo.update_truck(cursor, truck_id, updates)
            audit_service.log_mutation(
                cursor,
                actor_user_id=actor_user_id,
                table_name="truck",
                record_pk=truck_id,
                action="UPDATE",
                before=before,
                after=updates,
            )
        after = fleet_repo.get_truck_by_id(cursor, truck_id)
    return TruckOut(**(after or {}))


def delete_truck(db: DatabaseSession, truck_id: int, actor_user_id: int) -> None:
    with db.transaction() as cursor:
        before = fleet_repo.get_truck_by_id(cursor, truck_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Truck {truck_id} not found.")
        if fleet_repo.truck_has_in_progress_trip(cursor, truck_id):
            raise ConflictError(
                "Cannot retire/delete truck while assigned to an IN_PROGRESS trip.",
                code="TRUCK_IN_USE",
            )
        fleet_repo.soft_delete_truck(cursor, truck_id)
        audit_service.log_mutation(
            cursor, actor_user_id=actor_user_id, table_name="truck", record_pk=truck_id, action="SOFT_DELETE", before=before
        )


def add_truck_stream(
    db: DatabaseSession, truck_id: int, waste_stream_id: int, actor_user_id: int
) -> TruckStreamLinkOut:
    with db.transaction() as cursor:
        if fleet_repo.get_truck_by_id(cursor, truck_id) is None:
            raise NotFoundError(f"Truck {truck_id} not found.")
        row = fleet_repo.add_truck_stream(cursor, truck_id, waste_stream_id)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="truck_stream_compatibility",
            record_pk=f"{truck_id}:{waste_stream_id}",
            action="INSERT",
            after={"truck_id": truck_id, "waste_stream_id": waste_stream_id},
        )
    return TruckStreamLinkOut(**row)


def remove_truck_stream(
    db: DatabaseSession, truck_id: int, waste_stream_id: int, actor_user_id: int
) -> None:
    with db.transaction() as cursor:
        deleted = fleet_repo.hard_delete_truck_stream(cursor, truck_id, waste_stream_id)
        if deleted == 0:
            raise NotFoundError(
                f"Compatibility link ({truck_id}, {waste_stream_id}) not found."
            )
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="truck_stream_compatibility",
            record_pk=f"{truck_id}:{waste_stream_id}",
            action="DELETE",
            before={"truck_id": truck_id, "waste_stream_id": waste_stream_id},
        )


# --- Collection routes & bin stops ---

def create_route(db: DatabaseSession, payload: RouteCreate, actor_user_id: int) -> RouteOut:
    data = payload.model_dump()
    with db.transaction() as cursor:
        new_id = fleet_repo.insert_route(cursor, data)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="collection_route",
            record_pk=new_id,
            action="INSERT",
            after=data,
        )
        row = fleet_repo.get_route_by_id(cursor, new_id)
    return RouteOut(**(row or {}))


def update_route(
    db: DatabaseSession, route_id: int, payload: RouteUpdate, actor_user_id: int
) -> RouteOut:
    updates = payload.model_dump(exclude_unset=True)
    with db.transaction() as cursor:
        before = fleet_repo.get_route_by_id(cursor, route_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Collection route {route_id} not found.")
        if updates:
            fleet_repo.update_route(cursor, route_id, updates)
            audit_service.log_mutation(
                cursor,
                actor_user_id=actor_user_id,
                table_name="collection_route",
                record_pk=route_id,
                action="UPDATE",
                before=before,
                after=updates,
            )
        after = fleet_repo.get_route_by_id(cursor, route_id)
    return RouteOut(**(after or {}))


def delete_route(db: DatabaseSession, route_id: int, actor_user_id: int) -> None:
    with db.transaction() as cursor:
        before = fleet_repo.get_route_by_id(cursor, route_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Collection route {route_id} not found.")
        fleet_repo.soft_delete_route(cursor, route_id)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="collection_route",
            record_pk=route_id,
            action="SOFT_DELETE",
            before=before,
        )


def add_route_stop(
    db: DatabaseSession, route_id: int, payload: RouteStopCreate, actor_user_id: int
) -> RouteStopOut:
    data = payload.model_dump()
    with db.transaction() as cursor:
        route = fleet_repo.get_route_by_id(cursor, route_id)
        if route is None:
            raise NotFoundError(f"Collection route {route_id} not found.")
        bin_row = bins_repo.get_bin_by_id(cursor, payload.bin_id)
        if bin_row is None:
            raise NotFoundError(f"Smart bin {payload.bin_id} not found.")
        if (
            int(bin_row["zone_id"]) != int(route["zone_id"])
            or int(bin_row["waste_stream_id"]) != int(route["waste_stream_id"])
        ):
            raise BusinessRuleError(
                "FR-09 violation: smart_bin zone_id and waste_stream_id must match the collection_route."
            )
        row = fleet_repo.insert_route_stop(cursor, route_id, data)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="route_bin_stop",
            record_pk=f"{route_id}:{payload.bin_id}",
            action="INSERT",
            after=data,
        )
    return RouteStopOut(**row)


def remove_route_stop(
    db: DatabaseSession, route_id: int, bin_id: int, actor_user_id: int
) -> None:
    with db.transaction() as cursor:
        deleted = fleet_repo.hard_delete_route_stop(cursor, route_id, bin_id)
        if deleted == 0:
            raise NotFoundError(f"Route stop ({route_id}, {bin_id}) not found.")
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="route_bin_stop",
            record_pk=f"{route_id}:{bin_id}",
            action="DELETE",
            before={"route_id": route_id, "bin_id": bin_id},
        )


# --- Collection trips & bin pickups ---

def create_trip(db: DatabaseSession, payload: TripCreate, actor_user_id: int) -> TripOut:
    data = payload.model_dump()
    if data.get("started_at") is not None:
        data["started_at"] = data["started_at"].replace(tzinfo=None, microsecond=0)
    if data["trip_status"] == "IN_PROGRESS" and data.get("started_at") is None:
        data["started_at"] = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)

    with db.transaction() as cursor:
        _validate_dispatch_eligibility(
            cursor,
            route_id=payload.route_id,
            truck_id=payload.truck_id,
            driver_id=payload.driver_id,
            trip_date=payload.trip_date,
            check_overlap=(payload.trip_status == "IN_PROGRESS"),
        )
        new_id = trips_repo.insert_trip(cursor, data)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="collection_trip",
            record_pk=new_id,
            action="INSERT",
            after=data,
        )
        row = trips_repo.get_trip_by_id(cursor, new_id)
    return TripOut(**(row or {}))


def update_trip(
    db: DatabaseSession, trip_id: int, payload: TripUpdate, actor: CurrentUser
) -> TripOut:
    updates: dict[str, Any] = payload.model_dump(exclude_unset=True)
    for dt_field in ("started_at", "completed_at"):
        if updates.get(dt_field) is not None:
            updates[dt_field] = updates[dt_field].replace(tzinfo=None, microsecond=0)

    with db.transaction() as cursor:
        before = trips_repo.get_trip_by_id(cursor, trip_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Collection trip {trip_id} not found.")

        if actor.role_code == "APP_DRIVER":
            if actor.employee_id is None or int(before["driver_id"]) != actor.employee_id:
                raise ForbiddenError("Drivers may only update their own assigned trips.")
            if "truck_id" in updates or "driver_id" in updates:
                raise ForbiddenError("Drivers cannot reassign truck_id or driver_id.")

        target_truck = int(updates.get("truck_id", before["truck_id"]))
        target_driver = int(updates.get("driver_id", before["driver_id"]))
        target_status = str(updates.get("trip_status", before["trip_status"]))

        if (
            "truck_id" in updates
            or "driver_id" in updates
            or (target_status == "IN_PROGRESS" and str(before["trip_status"]) != "IN_PROGRESS")
        ):
            _validate_dispatch_eligibility(
                cursor,
                route_id=int(before["route_id"]),
                truck_id=target_truck,
                driver_id=target_driver,
                trip_date=before["trip_date"],
                check_overlap=(target_status == "IN_PROGRESS"),
                exclude_trip_id=trip_id,
            )

        if updates:
            trips_repo.update_trip(cursor, trip_id, updates)
            audit_service.log_mutation(
                cursor,
                actor_user_id=actor.user_account_id,
                table_name="collection_trip",
                record_pk=trip_id,
                action="UPDATE",
                before=before,
                after=updates,
            )
        after = trips_repo.get_trip_by_id(cursor, trip_id)
    return TripOut(**(after or {}))


def delete_trip(db: DatabaseSession, trip_id: int, actor_user_id: int) -> None:
    with db.transaction() as cursor:
        before = trips_repo.get_trip_by_id(cursor, trip_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Collection trip {trip_id} not found.")
        if str(before["trip_status"]) != "SCHEDULED":
            raise ConflictError(
                f"Only SCHEDULED trips can be deleted (current status: {before['trip_status']}).",
                code="TRIP_DELETE_FORBIDDEN",
            )
        pickups, loads = trips_repo.count_trip_dependencies(cursor, trip_id)
        if pickups > 0 or loads > 0:
            raise ConflictError(
                "Cannot delete trip: dependent pickup or intake load records exist.",
                code="CONFLICT_DEPENDENCY",
            )
        trips_repo.hard_delete_trip(cursor, trip_id)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="collection_trip",
            record_pk=trip_id,
            action="DELETE",
            before=before,
        )


def log_pickup(
    db: DatabaseSession, trip_id: int, payload: PickupCreate, actor: CurrentUser
) -> PickupOut:
    picked_at = (payload.picked_at or datetime.now(timezone.utc)).replace(
        tzinfo=None, microsecond=0
    )
    data = payload.model_dump()
    with db.transaction() as cursor:
        trip = trips_repo.get_trip_by_id(cursor, trip_id, lock_for_update=True)
        if trip is None:
            raise NotFoundError(f"Collection trip {trip_id} not found.")
        if actor.role_code == "APP_DRIVER":
            if actor.employee_id is None or int(trip["driver_id"]) != actor.employee_id:
                raise ForbiddenError("Drivers may only log pickups on their own assigned trips.")

        inserted = trips_repo.insert_pickup(cursor, trip_id, picked_at, data)
        if payload.outcome == "COLLECTED":
            trips_repo.reset_bin_after_collection(cursor, payload.bin_id)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor.user_account_id,
            table_name="trip_bin_pickup",
            record_pk=f"{trip_id}:{payload.bin_id}",
            action="INSERT",
            after={"outcome": payload.outcome, "bin_id": payload.bin_id},
        )
    return PickupOut(**inserted)
