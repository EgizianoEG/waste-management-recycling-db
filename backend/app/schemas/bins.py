"""Pydantic v2 schemas for smart bins, sensor readings, and offline-bin procedure (M1)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

BinStatus = Literal[
    "ACTIVE", "ALERT_FULL", "OVERFLOWING", "MAINTENANCE", "SENSOR_OFFLINE", "RETIRED"
]


class SmartBinViewOut(BaseModel):
    bin_id: int
    bin_code: str
    zone_id: int
    zone_code: str
    zone_name: str
    waste_stream_id: int
    stream_code: str
    stream_name: str
    location_lat: Decimal
    location_lng: Decimal
    capacity_liters: Decimal
    alert_threshold_pct: Decimal
    current_fill_pct: Decimal
    last_reading_at: datetime | None = None
    status: str
    installed_date: date | None = None


class SmartBinOut(BaseModel):
    bin_id: int
    bin_code: str
    zone_id: int
    waste_stream_id: int
    location_lat: Decimal
    location_lng: Decimal
    capacity_liters: Decimal
    empty_depth_cm: Decimal
    full_depth_cm: Decimal
    alert_threshold_pct: Decimal
    current_fill_pct: Decimal
    last_reading_at: datetime | None = None
    status: str
    installed_date: date | None = None
    created_at: datetime


class SmartBinCreate(BaseModel):
    bin_code: str = Field(..., min_length=1, max_length=20)
    zone_id: int = Field(..., ge=1)
    waste_stream_id: int = Field(..., ge=1)
    location_lat: Decimal = Field(..., ge=-90, le=90)
    location_lng: Decimal = Field(..., ge=-180, le=180)
    capacity_liters: Decimal = Field(..., gt=0)
    empty_depth_cm: Decimal = Field(..., gt=0)
    full_depth_cm: Decimal = Field(..., ge=3)
    alert_threshold_pct: Decimal = Field(default=Decimal("80.00"), ge=0, le=100)
    installed_date: date | None = None

    @model_validator(mode="after")
    def validate_calibration_depths(self) -> SmartBinCreate:
        if self.empty_depth_cm <= self.full_depth_cm:
            raise ValueError("empty_depth_cm must be strictly greater than full_depth_cm.")
        return self


class SmartBinUpdate(BaseModel):
    zone_id: int | None = Field(default=None, ge=1)
    waste_stream_id: int | None = Field(default=None, ge=1)
    location_lat: Decimal | None = Field(default=None, ge=-90, le=90)
    location_lng: Decimal | None = Field(default=None, ge=-180, le=180)
    capacity_liters: Decimal | None = Field(default=None, gt=0)
    empty_depth_cm: Decimal | None = Field(default=None, gt=0)
    full_depth_cm: Decimal | None = Field(default=None, ge=3)
    alert_threshold_pct: Decimal | None = Field(default=None, ge=0, le=100)
    status: BinStatus | None = None
    installed_date: date | None = None


class SensorReadingCreate(BaseModel):
    measured_distance_cm: Decimal = Field(..., ge=0)
    reading_at: datetime | None = None
    temperature_c: Decimal | None = None
    battery_pct: Decimal | None = Field(default=None, ge=0, le=100)
    is_tilted: bool = False
    rssi_dbm: int | None = None


class SensorReadingOut(BaseModel):
    bin_id: int
    reading_at: datetime
    measured_distance_cm: Decimal
    fill_pct: Decimal
    temperature_c: Decimal | None = None
    battery_pct: Decimal | None = None
    is_tilted: bool
    rssi_dbm: int | None = None
    received_at: datetime
    resulting_bin_status: str | None = None


class FlagOfflineRequest(BaseModel):
    hours_threshold: int = Field(default=24, ge=1, le=720)


class FlagOfflineResult(BaseModel):
    hours_threshold: int
    flagged_offline_count: int
