"""Business logic for service requests, auto-priority, and history tracking (FR-18..FR-21)."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

import pyodbc

from app.core.database import DatabaseSession
from app.core.errors import BusinessRuleError, ForbiddenError, NotFoundError
from app.core.security import CurrentUser
from app.repositories import requests_repo
from app.schemas.requests import (
    ServiceRequestCreate,
    ServiceRequestOut,
    ServiceRequestUpdate,
)

# Default category -> priority mapping approved in Phase 1 (P1-1 / FR-18).
DEFAULT_PRIORITY_BY_CATEGORY: dict[str, str] = {
    "OVERFLOW": "P1_URGENT",
    "MISSED_PICKUP": "P2_HIGH",
    "DAMAGED_BIN": "P2_HIGH",
    "ILLEGAL_DUMP": "P3_STANDARD",
    "BULKY_PICKUP": "P4_LOW",
    "OTHER": "P4_LOW",
}


def _generate_request_code() -> str:
    year = datetime.now(timezone.utc).year
    return f"SR-{year}-{secrets.token_hex(3).upper()}"


def create_request(
    db: DatabaseSession, payload: ServiceRequestCreate, actor: CurrentUser
) -> ServiceRequestOut:
    """Create a service request and initial status history row.

    Audit logging is handled by AFTER trigger dbo.trg_service_request_audit_guard (D-6).
    """
    if actor.role_code == "APP_CITIZEN":
        if actor.citizen_id is None:
            raise BusinessRuleError("No citizen profile is linked to this user account.")
        citizen_id = actor.citizen_id
        priority = DEFAULT_PRIORITY_BY_CATEGORY[payload.category]
    else:
        citizen_id = 0 if payload.citizen_id is None else payload.citizen_id
        priority = payload.priority or DEFAULT_PRIORITY_BY_CATEGORY[payload.category]

    for attempt in range(2):
        request_code = _generate_request_code()
        try:
            with db.transaction() as cursor:
                new_id = requests_repo.insert_request(
                    cursor,
                    request_code=request_code,
                    citizen_id=citizen_id,
                    zone_id=payload.zone_id,
                    bin_id=payload.bin_id,
                    category=payload.category,
                    priority=priority,
                    description=payload.description,
                    photo_url=payload.photo_url,
                    duplicate_of_request_id=payload.duplicate_of_request_id,
                )
                requests_repo.insert_history(
                    cursor,
                    request_id=new_id,
                    history_seq_no=1,
                    status_from=None,
                    status_to="OPEN",
                    actor_user_id=actor.user_account_id,
                    note=(
                        "Submitted by citizen"
                        if actor.role_code == "APP_CITIZEN"
                        else f"Logged by {actor.role_code}"
                    ),
                )
                row = requests_repo.get_request_by_id(cursor, new_id)
            return ServiceRequestOut(**(row or {}))
        except pyodbc.IntegrityError as exc:
            err_text = str(exc)
            is_duplicate_code = ("2627" in err_text or "2601" in err_text) and "request_code" in err_text
            if attempt == 0 and is_duplicate_code:
                continue
            raise
    raise BusinessRuleError("Could not generate a unique request code.")


def update_request(
    db: DatabaseSession, request_id: int, payload: ServiceRequestUpdate, actor: CurrentUser
) -> ServiceRequestOut:
    raw = payload.model_dump(exclude_unset=True)
    history_note = raw.pop("note", None)
    updates: dict[str, Any] = raw

    with db.transaction() as cursor:
        before = requests_repo.get_request_by_id(cursor, request_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Service request {request_id} not found.")

        old_status = str(before["status"])
        new_status = str(updates.get("status", old_status))
        effective_notes = updates.get("resolution_notes", before["resolution_notes"])

        set_resolved_now = False
        if new_status in ("RESOLVED", "CLOSED"):
            if not (effective_notes and str(effective_notes).strip()):
                raise BusinessRuleError(
                    "resolution_notes is required when status is RESOLVED or CLOSED (FR-20)."
                )
            if before["resolved_at"] is None:
                set_resolved_now = True

        if updates or set_resolved_now:
            requests_repo.update_request(
                cursor, request_id, updates, set_resolved_now=set_resolved_now
            )

        if new_status != old_status or history_note:
            seq_no = requests_repo.next_history_seq_no(cursor, request_id)
            requests_repo.insert_history(
                cursor,
                request_id=request_id,
                history_seq_no=seq_no,
                status_from=old_status,
                status_to=new_status,
                actor_user_id=actor.user_account_id,
                note=history_note,
            )

        after = requests_repo.get_request_by_id(cursor, request_id)
    return ServiceRequestOut(**(after or {}))


def get_request_with_access_check(
    db: DatabaseSession, request_id: int, actor: CurrentUser
) -> ServiceRequestOut:
    cursor = db.cursor()
    try:
        row = requests_repo.get_request_by_id(cursor, request_id)
    finally:
        cursor.close()
    if row is None:
        raise NotFoundError(f"Service request {request_id} not found.")
    if actor.role_code == "APP_CITIZEN":
        if actor.citizen_id is None or int(row["citizen_id"]) != actor.citizen_id:
            raise ForbiddenError("Citizens may only view their own service requests.")
    return ServiceRequestOut(**row)
