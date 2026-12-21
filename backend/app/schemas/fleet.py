"""Pydantic v2 schemas for fleet, stream compatibility, routes, stops, trips, and pickups."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

TruckType = Literal[
    "COMPACTOR",
    "FLATBED",
    "REAR_LOADER",
    "SIDE_LOADER",
    "FRONT_LOADER",
    "SPLIT_BODY",
    "ROLL_OFF",
    "ENCLOSED_HAZMAT",
]
TruckStatus = Literal["ACTIVE", "IN_SERVICE", "MAINTENANCE", "RETIRED"]
TripStatus = Literal["SCHEDULED", "IN_PROGRESS", "COMPLETED", "ABORTED", "DISRUPTED"]
PickupOutcome = Literal["COLLECTED", "SKIPPED_LOW_FILL", "BLOCKED", "NOT_OUT", "MISSED"]
ArmSide = Literal["L", "R"]


# --- Trucks & stream compatibility ---

class TruckViewOut(BaseModel):
    truck_id: int
    plate_number: str
    truck_type: str
    max_payload_kg: Decimal
    tare_weight_kg: Decimal
    compaction_ratio: Decimal | None = None
    has_sealed_body: bool
    status: str
    last_tare_verified_at: datetime | None = None
    compatible_streams: str | None = None


class TruckOut(BaseModel):
    truck_id: int
    plate_number: str
    vin: str | None = None
    truck_type: str
    max_payload_kg: Decimal
    tare_weight_kg: Decimal
    compaction_ratio: Decimal | None = None
    has_sealed_body: bool
    status: str
    last_tare_verified_at: datetime | None = None
    created_at: datetime


class TruckCreate(BaseModel):
    plate_number: str = Field(..., min_length=1, max_length=15)
    vin: str | None = Field(default=None, min_length=17, max_length=17)
    truck_type: TruckType
    max_payload_kg: Decimal = Field(..., gt=0)
    tare_weight_kg: Decimal = Field(..., gt=0)
    compaction_ratio: Decimal | None = Field(default=None, ge=1)
    has_sealed_body: bool = False
    status: TruckStatus = "ACTIVE"


class TruckUpdate(BaseModel):
    truck_type: TruckType | None = None
    max_payload_kg: Decimal | None = Field(default=None, gt=0)
    tare_weight_kg: Decimal | None = Field(default=None, gt=0)
    compaction_ratio: Decimal | None = Field(default=None, ge=1)
    has_sealed_body: bool | None = None
    status: TruckStatus | None = None


class TruckStreamLinkCreate(BaseModel):
    waste_stream_id: int = Field(..., ge=1)


class TruckStreamLinkOut(BaseModel):
    truck_id: int
    waste_stream_id: int
    created_at: datetime


# --- Collection routes & stops ---

class RouteCreate(BaseModel):
    route_code: str = Field(..., min_length=1, max_length=20)
    route_name: str = Field(..., min_length=1, max_length=100)
    zone_id: int = Field(..., ge=1)
    waste_stream_id: int = Field(..., ge=1)
    estimated_distance_km: Decimal | None = Field(default=None, gt=0)
    estimated_duration_min: int | None = Field(default=None, gt=0)


class RouteUpdate(BaseModel):
    route_name: str | None = Field(default=None, min_length=1, max_length=100)
    estimated_distance_km: Decimal | None = Field(default=None, gt=0)
    estimated_duration_min: int | None = Field(default=None, gt=0)


class RouteOut(BaseModel):
    route_id: int
    route_code: str
    route_name: str
    zone_id: int
    waste_stream_id: int
    estimated_distance_km: Decimal | None = None
    estimated_duration_min: int | None = None
    created_at: datetime


class RouteStopCreate(BaseModel):
    bin_id: int = Field(..., ge=1)
    stop_sequence: int = Field(..., gt=0)
    estimated_service_min: int | None = Field(default=None, gt=0)
    arm_side: ArmSide = "R"


class RouteStopOut(BaseModel):
    route_id: int
    bin_id: int
    bin_code: str
    stop_sequence: int
    estimated_service_min: int | None = None
    arm_side: str


# --- Collection trips & pickups ---

class TripCreate(BaseModel):
    route_id: int = Field(..., ge=1)
    schedule_id: int | None = Field(
        default=None, ge=1, description="NULL for ad-hoc recovery trips (FR-13)."
    )
    truck_id: int = Field(..., ge=1)
    driver_id: int = Field(..., ge=1)
    trip_date: date
    trip_status: TripStatus = "SCHEDULED"
    started_at: datetime | None = None


class TripUpdate(BaseModel):
    truck_id: int | None = Field(default=None, ge=1)
    driver_id: int | None = Field(default=None, ge=1)
    trip_status: TripStatus | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class TripOut(BaseModel):
    trip_id: int
    route_id: int
    schedule_id: int | None = None
    truck_id: int
    driver_id: int
    trip_date: date
    started_at: datetime | None = None
    completed_at: datetime | None = None
    trip_status: str
    total_collected_kg: Decimal | None = None
    created_at: datetime


class DriverAssignedStopOut(BaseModel):
    trip_id: int
    driver_id: int
    truck_id: int
    trip_date: date
    trip_status: str
    route_id: int
    route_code: str
    route_name: str
    stop_sequence: int
    arm_side: str
    estimated_service_min: int | None = None
    bin_id: int
    bin_code: str
    location_lat: Decimal
    location_lng: Decimal
    current_fill_pct: Decimal
    bin_status: str


class PickupCreate(BaseModel):
    bin_id: int = Field(..., ge=1)
    pickup_sequence: int = Field(..., gt=0)
    picked_at: datetime | None = None
    pre_fill_pct: Decimal | None = Field(default=None, ge=0, le=100)
    lifted_weight_kg: Decimal | None = Field(default=None, ge=0)
    outcome: PickupOutcome
    exception_reason: str | None = Field(default=None, max_length=200)
    proof_photo_url: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_exception_proof(self) -> PickupCreate:
        if self.outcome in ("BLOCKED", "NOT_OUT", "MISSED"):
            if not (self.exception_reason and self.exception_reason.strip()):
                raise ValueError(
                    "exception_reason is required for BLOCKED, NOT_OUT, or MISSED outcomes."
                )
            if not (self.proof_photo_url and self.proof_photo_url.strip()):
                raise ValueError(
                    "proof_photo_url is required for BLOCKED, NOT_OUT, or MISSED outcomes."
                )
        return self


class PickupOut(BaseModel):
    trip_id: int
    bin_id: int
    pickup_sequence: int
    picked_at: datetime
    pre_fill_pct: Decimal | None = None
    lifted_weight_kg: Decimal | None = None
    outcome: str
    exception_reason: str | None = None
    proof_photo_url: str | None = None
