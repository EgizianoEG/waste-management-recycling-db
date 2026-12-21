"""Pydantic v2 schemas for recycling intake loads, batches, and material outputs (M4)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

InspectionDecision = Literal["ACCEPTED", "PARTIAL_REJECT", "FULL_REJECT"]
BatchStatus = Literal["OPEN", "SORTING", "COMPLETED"]
DispositionType = Literal["RECYCLED_SALE", "COMPOSTING", "LANDFILL_RESIDUE"]


class IncomingTripOut(BaseModel):
    trip_id: int
    trip_date: date
    trip_status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    route_code: str
    route_name: str
    stream_code: str
    stream_name: str
    truck_id: int
    plate_number: str
    tare_weight_kg: Decimal
    total_collected_kg: Decimal | None = None


class IntakeLoadCreate(BaseModel):
    trip_id: int = Field(..., ge=1)
    center_id: int = Field(..., ge=1)
    inspector_id: int = Field(..., ge=1)
    batch_id: int | None = Field(default=None, ge=1)
    gross_weight_kg: Decimal = Field(..., gt=0)
    tare_weight_kg: Decimal = Field(..., ge=0)
    rejected_weight_kg: Decimal = Field(default=Decimal("0.00"), ge=0)
    contamination_pct: Decimal | None = Field(default=None, ge=0, le=100)
    has_prohibitive_item: bool = False
    inspection_decision: InspectionDecision | None = None
    weighed_at: datetime | None = None

    @model_validator(mode="after")
    def validate_weights(self) -> IntakeLoadCreate:
        if self.gross_weight_kg <= self.tare_weight_kg:
            raise ValueError("gross_weight_kg must be strictly greater than tare_weight_kg.")
        net = self.gross_weight_kg - self.tare_weight_kg
        if self.rejected_weight_kg > net:
            raise ValueError("rejected_weight_kg cannot exceed net weight (gross - tare).")
        return self


class IntakeLoadOut(BaseModel):
    intake_load_id: int
    trip_id: int
    center_id: int
    inspector_id: int
    batch_id: int | None = None
    gross_weight_kg: Decimal
    tare_weight_kg: Decimal
    net_weight_kg: Decimal
    rejected_weight_kg: Decimal
    accepted_weight_kg: Decimal
    contamination_pct: Decimal | None = None
    has_prohibitive_item: bool
    inspection_decision: str
    weighed_at: datetime
    created_at: datetime


class BatchCreate(BaseModel):
    center_id: int = Field(..., ge=1)
    inspector_id: int = Field(..., ge=1)
    batch_status: Literal["OPEN", "SORTING"] = "OPEN"


class BatchUpdate(BaseModel):
    batch_status: BatchStatus


class BatchOut(BaseModel):
    batch_id: int
    center_id: int
    inspector_id: int
    batch_status: str
    opened_at: datetime
    completed_at: datetime | None = None
    total_accepted_kg: Decimal | None = None
    total_output_kg: Decimal | None = None


class MaterialOutputCreate(BaseModel):
    material_grade: str = Field(..., min_length=1, max_length=30)
    disposition_type: DispositionType
    output_weight_kg: Decimal = Field(..., gt=0)
    purity_pct: Decimal | None = Field(default=None, ge=0, le=100)
    sale_price_egp: Decimal | None = Field(default=None, ge=0)


class MaterialOutputOut(BaseModel):
    batch_id: int
    output_line_no: int
    material_grade: str
    disposition_type: str
    output_weight_kg: Decimal
    purity_pct: Decimal | None = None
    sale_price_egp: Decimal | None = None
