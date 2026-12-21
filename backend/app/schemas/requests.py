"""Pydantic v2 schemas for citizen service requests, history, and SLA escalation (M5)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

RequestCategory = Literal[
    "MISSED_PICKUP", "OVERFLOW", "DAMAGED_BIN", "ILLEGAL_DUMP", "BULKY_PICKUP", "OTHER"
]
RequestPriority = Literal["P1_URGENT", "P2_HIGH", "P3_STANDARD", "P4_LOW"]
RequestStatus = Literal[
    "OPEN", "ASSIGNED", "IN_PROGRESS", "ON_HOLD", "RESOLVED", "CLOSED", "CANCELLED"
]


class ServiceRequestCreate(BaseModel):
    citizen_id: int | None = Field(
        default=None,
        ge=0,
        description="For staff/admin, use 0 for anonymous sentinel reports. Ignored for citizens.",
    )
    zone_id: int = Field(..., ge=1)
    bin_id: int | None = Field(default=None, ge=1)
    category: RequestCategory
    priority: RequestPriority | None = Field(
        default=None,
        description="Optional dispatcher/admin override; auto-mapped from category when omitted.",
    )
    description: str | None = Field(default=None, max_length=1000)
    photo_url: str | None = Field(default=None, max_length=500)
    duplicate_of_request_id: int | None = Field(default=None, ge=1)


class ServiceRequestUpdate(BaseModel):
    priority: RequestPriority | None = None
    assigned_employee_id: int | None = Field(default=None, ge=1)
    status: RequestStatus | None = None
    resolution_notes: str | None = Field(default=None, max_length=1000)
    duplicate_of_request_id: int | None = Field(default=None, ge=1)
    csat_score: int | None = Field(default=None, ge=1, le=5)
    note: str | None = Field(
        default=None, max_length=500, description="Optional note stored in request_status_history."
    )


class ServiceRequestOut(BaseModel):
    request_id: int
    request_code: str
    citizen_id: int
    zone_id: int
    bin_id: int | None = None
    category: str
    priority: str
    description: str | None = None
    photo_url: str | None = None
    submitted_at: datetime
    sla_due_at: datetime
    assigned_employee_id: int | None = None
    status: str
    resolved_at: datetime | None = None
    resolution_notes: str | None = None
    duplicate_of_request_id: int | None = None
    is_sla_met: bool | None = None
    is_escalated: bool
    csat_score: int | None = None


class StatusHistoryItem(BaseModel):
    request_id: int
    history_seq_no: int
    status_from: str | None = None
    status_to: str
    changed_at: datetime
    actor_user_id: int
    note: str | None = None


class EscalateResult(BaseModel):
    escalated_request_count: int
