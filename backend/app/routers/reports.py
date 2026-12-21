"""KPI synonym and RPT-01..10 analytical report routes (R#4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.database import DatabaseSession, get_db
from app.core.security import CurrentUser, require_roles
from app.repositories import reports_repo
from app.schemas.reports import (
    RecyclingKpiOut,
    ReportCatalogItem,
    ReportExecutionResult,
    ZoneKpiOut,
)

router = APIRouter(tags=["KPIs & Analytical Reports (R#4)"])


@router.get("/reports/kpis/zones", response_model=list[ZoneKpiOut])
def get_zone_kpis(
    _user: CurrentUser = Depends(require_roles("APP_ANALYST", "APP_ADMIN", "APP_DISPATCHER")),
    db: DatabaseSession = Depends(get_db),
) -> list[ZoneKpiOut]:
    return [ZoneKpiOut(**r) for r in reports_repo.list_zone_kpis(db)]


@router.get("/reports/kpis/recycling", response_model=list[RecyclingKpiOut])
def get_recycling_kpis(
    _user: CurrentUser = Depends(require_roles("APP_ANALYST", "APP_ADMIN", "APP_INSPECTOR")),
    db: DatabaseSession = Depends(get_db),
) -> list[RecyclingKpiOut]:
    return [RecyclingKpiOut(**r) for r in reports_repo.list_recycling_kpis(db)]


@router.get("/reports", response_model=list[ReportCatalogItem])
def list_available_reports(
    _user: CurrentUser = Depends(require_roles("APP_ANALYST", "APP_ADMIN")),
) -> list[ReportCatalogItem]:
    return [
        ReportCatalogItem(report_id=rid, title=title, sql_file=sql_file)
        for rid, (title, sql_file) in reports_repo.REPORT_CATALOG.items()
    ]


@router.get("/reports/{report_id}", response_model=ReportExecutionResult)
def run_report(
    report_id: str,
    _user: CurrentUser = Depends(require_roles("APP_ANALYST", "APP_ADMIN")),
    db: DatabaseSession = Depends(get_db),
) -> ReportExecutionResult:
    return ReportExecutionResult(**reports_repo.execute_report(db, report_id))
