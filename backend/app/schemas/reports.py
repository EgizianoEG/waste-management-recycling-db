"""Pydantic v2 schemas for KPI synonyms and RPT-01..10 analytical reports."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class ZoneKpiOut(BaseModel):
    zone_id: int
    zone_code: str
    zone_name: str
    district: str
    area_km2: Decimal | None = None
    population: int | None = None
    total_trips: int
    total_collected_kg: Decimal
    total_accepted_kg: Decimal
    total_rejected_kg: Decimal
    inbound_rejection_rate_pct: Decimal | None = None
    collected_kg_per_capita: Decimal | None = None


class RecyclingKpiOut(BaseModel):
    center_id: int
    center_code: str
    center_name: str
    center_type: str
    total_loads: int
    total_batches: int
    total_inbound_net_kg: Decimal
    total_rejected_kg: Decimal
    total_accepted_kg: Decimal
    recycled_sale_kg: Decimal
    composting_kg: Decimal
    landfill_residue_kg: Decimal
    inbound_rejection_rate_pct: Decimal | None = None
    processing_recovery_rate_pct: Decimal | None = None
    net_recycling_rate_pct: Decimal | None = None


class ReportCatalogItem(BaseModel):
    report_id: str
    title: str
    sql_file: str


class ReportExecutionResult(BaseModel):
    report_id: str
    title: str
    sql_file: str
    row_count: int
    columns: list[str]
    rows: list[dict[str, Any]]
