"""Citizen service requests, status history, and sp_escalate_overdue_requests routes (M5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.core.database import DatabaseSession, get_db
from app.core.errors import BusinessRuleError
from app.core.security import CurrentUser, require_roles
from app.repositories import requests_repo
from app.schemas.common import PaginatedResponse
from app.schemas.requests import (
    EscalateResult,
    ServiceRequestCreate,
    ServiceRequestOut,
    ServiceRequestUpdate,
    StatusHistoryItem,
)
from app.services import requests_service

router = APIRouter(tags=["Service Requests (M5)"])

REQUEST_VIEWERS = ("APP_ADMIN", "APP_DISPATCHER", "APP_CITIZEN")
ADMIN_DISPATCH = ("APP_ADMIN", "APP_DISPATCHER")


@router.get("/requests", response_model=PaginatedResponse[ServiceRequestOut])
def list_requests(
    zone_id: int | None = Query(default=None, ge=1),
    req_status: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    is_escalated: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    actor: CurrentUser = Depends(require_roles(*REQUEST_VIEWERS)),
    db: DatabaseSession = Depends(get_db),
) -> PaginatedResponse[ServiceRequestOut]:
    citizen_filter: int | None = None
    if actor.role_code == "APP_CITIZEN":
        if actor.citizen_id is None:
            raise BusinessRuleError("No citizen profile is linked to this user account.")
        citizen_filter = actor.citizen_id

    items, total = requests_repo.list_requests(
        db,
        citizen_id=citizen_filter,
        zone_id=zone_id,
        req_status=req_status,
        priority=priority,
        is_escalated=is_escalated,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=[ServiceRequestOut(**r) for r in items], total=total, limit=limit, offset=offset
    )


@router.get("/requests/{request_id}", response_model=ServiceRequestOut)
def get_request(
    request_id: int,
    actor: CurrentUser = Depends(require_roles(*REQUEST_VIEWERS)),
    db: DatabaseSession = Depends(get_db),
) -> ServiceRequestOut:
    return requests_service.get_request_with_access_check(db, request_id, actor)


@router.post("/requests", response_model=ServiceRequestOut, status_code=status.HTTP_201_CREATED)
def create_request(
    payload: ServiceRequestCreate,
    actor: CurrentUser = Depends(require_roles(*REQUEST_VIEWERS)),
    db: DatabaseSession = Depends(get_db),
) -> ServiceRequestOut:
    return requests_service.create_request(db, payload, actor)


@router.patch("/requests/{request_id}", response_model=ServiceRequestOut)
def update_request(
    request_id: int,
    payload: ServiceRequestUpdate,
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> ServiceRequestOut:
    return requests_service.update_request(db, request_id, payload, actor)


@router.get("/requests/{request_id}/history", response_model=list[StatusHistoryItem])
def get_request_history(
    request_id: int,
    actor: CurrentUser = Depends(require_roles(*REQUEST_VIEWERS)),
    db: DatabaseSession = Depends(get_db),
) -> list[StatusHistoryItem]:
    # Enforce citizen ownership check before reading history
    requests_service.get_request_with_access_check(db, request_id, actor)
    return [StatusHistoryItem(**r) for r in requests_repo.list_history(db, request_id)]


@router.post("/maintenance/escalate-overdue-requests", response_model=EscalateResult)
def escalate_overdue_requests(
    actor: CurrentUser = Depends(require_roles(*ADMIN_DISPATCH)),
    db: DatabaseSession = Depends(get_db),
) -> EscalateResult:
    count = requests_repo.exec_escalate_overdue(db, actor.user_account_id)
    return EscalateResult(escalated_request_count=count)
