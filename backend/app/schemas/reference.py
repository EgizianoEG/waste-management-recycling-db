"""Pydantic v2 schemas for reference data, staff dropdowns, and public schedules."""

from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

WasteStreamCode = Literal["GEN", "REC", "ORG", "BULKY", "HAZ"]
CenterType = Literal["MRF_CLEAN", "MRF_SINGLE_STREAM", "COMPOST", "TRANSFER"]


class ZoneCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=10)
    name: str = Field(..., min_length=1, max_length=100)
    district: str = Field(..., min_length=1, max_length=100)
    area_km2: Decimal | None = Field(default=None, gt=0)
    population: int | None = Field(default=None, ge=0)


class ZoneUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=10)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    district: str | None = Field(default=None, min_length=1, max_length=100)
    area_km2: Decimal | None = Field(default=None, gt=0)
    population: int | None = Field(default=None, ge=0)


class ZoneOut(BaseModel):
    zone_id: int
    code: str
    name: str
    district: str
    area_km2: Decimal | None = None
    population: int | None = None
    created_at: datetime


class WasteCodeCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=10)
    description: str = Field(..., min_length=1, max_length=200)
    is_hazardous: bool = False


class WasteCodeUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=10)
    description: str | None = Field(default=None, min_length=1, max_length=200)
    is_hazardous: bool | None = None


class WasteCodeOut(BaseModel):
    waste_code_id: int
    code: str
    description: str
    is_hazardous: bool
    created_at: datetime


class WasteStreamCreate(BaseModel):
    code: WasteStreamCode
    name: str = Field(..., min_length=1, max_length=50)
    bulk_density_kg_m3: Decimal | None = Field(default=None, gt=0)
    is_divertible: bool = True
    is_hazmat_required: bool = False
    waste_code_id: int = Field(..., ge=1)


class WasteStreamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    bulk_density_kg_m3: Decimal | None = Field(default=None, gt=0)
    is_divertible: bool | None = None
    is_hazmat_required: bool | None = None
    waste_code_id: int | None = Field(default=None, ge=1)


class WasteStreamOut(BaseModel):
    waste_stream_id: int
    code: str
    name: str
    bulk_density_kg_m3: Decimal | None = None
    is_divertible: bool
    is_hazmat_required: bool
    waste_code_id: int
    created_at: datetime


class RecyclingCenterCreate(BaseModel):
    center_code: str = Field(..., min_length=1, max_length=20)
    name: str = Field(..., min_length=1, max_length=100)
    address: str | None = Field(default=None, max_length=200)
    zone_id: int = Field(..., ge=1)
    center_type: CenterType
    daily_capacity_tons: Decimal | None = Field(default=None, gt=0)
    max_contamination_pct: Decimal = Field(default=Decimal("10.00"), ge=0, le=100)


class RecyclingCenterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    address: str | None = Field(default=None, max_length=200)
    zone_id: int | None = Field(default=None, ge=1)
    center_type: CenterType | None = None
    daily_capacity_tons: Decimal | None = Field(default=None, gt=0)
    max_contamination_pct: Decimal | None = Field(default=None, ge=0, le=100)


class RecyclingCenterOut(BaseModel):
    center_id: int
    center_code: str
    name: str
    address: str | None = None
    zone_id: int
    center_type: str
    daily_capacity_tons: Decimal | None = None
    max_contamination_pct: Decimal
    created_at: datetime


class EmployeeOut(BaseModel):
    employee_id: int
    employee_code: str
    first_name: str
    last_name: str
    phone: str | None = None
    email: str | None = None
    role_discriminator: str
    hire_date: date
    salary_egp: Decimal | None = Field(
        default=None, description="Visible only to APP_ADMIN (REQ-25)."
    )
    user_account_id: int | None = None


class DriverOut(BaseModel):
    employee_id: int
    employee_code: str
    first_name: str
    last_name: str
    license_number: str
    license_class: str
    license_expiry_date: date
    is_hazmat_certified: bool
    medical_cert_expiry_date: date | None = None


class InspectorOut(BaseModel):
    employee_id: int
    employee_code: str
    first_name: str
    last_name: str
    center_id: int
    center_name: str
    certification_code: str
    cert_expiry_date: date


class PublicScheduleOut(BaseModel):
    schedule_id: int
    zone_code: str
    zone_name: str
    stream_code: str
    stream_name: str
    route_code: str
    route_name: str
    day_of_week: int
    shift_start: time
    shift_end: time
    frequency: str
    effective_from: date
    effective_to: date | None = None
