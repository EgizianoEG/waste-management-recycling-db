"""Repository for rpt.syn_* KPI synonyms and CWD-independent rpt_01..10.sql loader (D-3, P4-1)."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

from app.core.config import get_settings
from app.core.database import DatabaseSession
from app.core.errors import NotFoundError
from app.repositories.base import fetch_all_dicts

_GO_LINE_RE = re.compile(r"(?im)^\s*GO\s*$")

REPORT_CATALOG: dict[str, tuple[str, str]] = {
    "rpt-01": ("Zone-Wise Waste Generation & Per-Capita Statistics", "rpt_01.sql"),
    "rpt-02": ("Facility Net Recycling, Diversion & Residue Scorecard", "rpt_02.sql"),
    "rpt-03": ("Route Collection Efficiency & Payload Utilization", "rpt_03.sql"),
    "rpt-04": ("Planned vs. Actual Bin Pickup Gap Audit", "rpt_04.sql"),
    "rpt-05": ("Hotspot Zones: High Contamination & High Complaints", "rpt_05.sql"),
    "rpt-06": ("Unified Critical Exception Feed", "rpt_06.sql"),
    "rpt-07": ("Underperforming Trucks & Drivers vs. Fleet Average", "rpt_07.sql"),
    "rpt-08": ("Eligible Hazardous-Certified Fleet with Zero Rejections", "rpt_08.sql"),
    "rpt-09": ("Citizen 311 SLA Compliance & Escalation Bottlenecks", "rpt_09.sql"),
    "rpt-10": ("Security, OTP Anomaly & Privileged Audit Summary", "rpt_10.sql"),
}


@lru_cache(maxsize=16)
def load_report_sql(report_id: str) -> tuple[str, str, str]:
    normalized = report_id.lower()
    if normalized not in REPORT_CATALOG:
        raise NotFoundError(f"Unknown report_id '{report_id}'. Expected rpt-01 through rpt-10.")
    title, filename = REPORT_CATALOG[normalized]
    sql_path = get_settings().resolved_reports_sql_dir / filename
    if not sql_path.is_file():
        raise FileNotFoundError(f"Report SQL file not found: {sql_path}")
    raw = sql_path.read_text(encoding="utf-8")
    cleaned = _GO_LINE_RE.sub("", raw).strip()
    return title, filename, cleaned


def list_zone_kpis(db: DatabaseSession) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                zone_id, zone_code, zone_name, district, area_km2, population,
                total_trips, total_collected_kg, total_accepted_kg, total_rejected_kg,
                inbound_rejection_rate_pct, collected_kg_per_capita
            FROM rpt.syn_zone_waste_kpis
            ORDER BY total_collected_kg DESC, zone_code ASC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def list_recycling_kpis(db: DatabaseSession) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                center_id, center_code, center_name, center_type, total_loads,
                total_batches, total_inbound_net_kg, total_rejected_kg,
                total_accepted_kg, recycled_sale_kg, composting_kg,
                landfill_residue_kg, inbound_rejection_rate_pct,
                processing_recovery_rate_pct, net_recycling_rate_pct
            FROM rpt.syn_recycling_efficiency
            ORDER BY net_recycling_rate_pct DESC, center_code ASC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def execute_report(db: DatabaseSession, report_id: str) -> dict[str, Any]:
    title, filename, sql = load_report_sql(report_id)
    cursor = db.cursor()
    try:
        cursor.execute(sql)
        columns = [col[0] for col in cursor.description] if cursor.description else []
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()] if columns else []
    finally:
        cursor.close()
    return {
        "report_id": report_id.lower(),
        "title": title,
        "sql_file": filename,
        "row_count": len(rows),
        "columns": columns,
        "rows": rows,
    }
