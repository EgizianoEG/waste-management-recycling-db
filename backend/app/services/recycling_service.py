"""Business logic for intake_load auto-reject and processing_batch mass balance (FR-15..FR-17)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.core.database import DatabaseSession
from app.core.errors import BusinessRuleError, NotFoundError
from app.repositories import recycling_repo
from app.schemas.recycling import (
    BatchCreate,
    BatchOut,
    BatchUpdate,
    IntakeLoadCreate,
    IntakeLoadOut,
    MaterialOutputCreate,
    MaterialOutputOut,
)
from app.services import audit_service


def create_intake_load(
    db: DatabaseSession, payload: IntakeLoadCreate
) -> IntakeLoadOut:
    """Create weighbridge intake ticket.

    Audit logging is handled by AFTER trigger dbo.trg_intake_load_audit_sync (D-6).
    """
    weighed_at = (payload.weighed_at or datetime.now(timezone.utc)).replace(
        tzinfo=None, microsecond=0
    )
    net_weight = payload.gross_weight_kg - payload.tare_weight_kg

    with db.transaction() as cursor:
        max_contam = recycling_repo.get_center_max_contamination(cursor, payload.center_id)
        if max_contam is None:
            raise NotFoundError(f"Recycling center {payload.center_id} not found.")

        auto_reject = payload.has_prohibitive_item or (
            payload.contamination_pct is not None and payload.contamination_pct > max_contam
        )
        if auto_reject:
            decision = "FULL_REJECT"
            rejected_kg = net_weight
            batch_id: int | None = None
        else:
            rejected_kg = payload.rejected_weight_kg
            batch_id = payload.batch_id
            if payload.inspection_decision is not None:
                decision = payload.inspection_decision
            elif rejected_kg == Decimal("0"):
                decision = "ACCEPTED"
            elif rejected_kg >= net_weight:
                decision = "FULL_REJECT"
                batch_id = None
            else:
                decision = "PARTIAL_REJECT"

        if batch_id is not None:
            batch = recycling_repo.get_batch_by_id(cursor, batch_id, lock_for_update=True)
            if batch is None:
                raise NotFoundError(f"Processing batch {batch_id} not found.")
            if int(batch["center_id"]) != payload.center_id:
                raise BusinessRuleError(
                    "Intake load and processing batch must belong to the same recycling center."
                )
            if str(batch["batch_status"]) == "COMPLETED":
                raise BusinessRuleError(
                    "Cannot attach an intake load to an already COMPLETED batch."
                )

        new_id = recycling_repo.insert_intake_load(
            cursor,
            trip_id=payload.trip_id,
            center_id=payload.center_id,
            inspector_id=payload.inspector_id,
            batch_id=batch_id,
            gross_weight_kg=payload.gross_weight_kg,
            tare_weight_kg=payload.tare_weight_kg,
            rejected_weight_kg=rejected_kg,
            contamination_pct=payload.contamination_pct,
            has_prohibitive_item=payload.has_prohibitive_item,
            inspection_decision=decision,
            weighed_at=weighed_at,
        )
        row = recycling_repo.get_intake_load_by_id(cursor, new_id)

    return IntakeLoadOut(**(row or {}))


def create_batch(db: DatabaseSession, payload: BatchCreate, actor_user_id: int) -> BatchOut:
    with db.transaction() as cursor:
        new_id = recycling_repo.insert_batch(
            cursor,
            center_id=payload.center_id,
            inspector_id=payload.inspector_id,
            batch_status=payload.batch_status,
        )
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="processing_batch",
            record_pk=new_id,
            action="INSERT",
            after=payload.model_dump(),
        )
        row = recycling_repo.get_batch_by_id(cursor, new_id)
    return BatchOut(**(row or {}), total_accepted_kg=Decimal("0.00"), total_output_kg=Decimal("0.00"))


def update_batch(
    db: DatabaseSession, batch_id: int, payload: BatchUpdate, actor_user_id: int
) -> BatchOut:
    with db.transaction() as cursor:
        before = recycling_repo.get_batch_by_id(cursor, batch_id, lock_for_update=True)
        if before is None:
            raise NotFoundError(f"Processing batch {batch_id} not found.")
        if str(before["batch_status"]) == "COMPLETED":
            raise BusinessRuleError("Completed processing batches cannot be modified.")

        total_accepted, total_output = recycling_repo.get_batch_mass_balance_locked(
            cursor, batch_id
        )
        if payload.batch_status == "COMPLETED":
            if total_accepted <= 0:
                raise BusinessRuleError(
                    "Cannot complete a batch with zero accepted intake weight."
                )
            if total_output > total_accepted:
                raise BusinessRuleError(
                    f"Mass-balance violation: output ({total_output} kg) exceeds accepted intake ({total_accepted} kg)."
                )

        recycling_repo.update_batch_status(cursor, batch_id, payload.batch_status)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="processing_batch",
            record_pk=batch_id,
            action="UPDATE",
            before={"batch_status": before["batch_status"]},
            after={"batch_status": payload.batch_status},
        )
        after = recycling_repo.get_batch_by_id(cursor, batch_id)
    return BatchOut(**(after or {}), total_accepted_kg=total_accepted, total_output_kg=total_output)


def add_batch_output(
    db: DatabaseSession, batch_id: int, payload: MaterialOutputCreate, actor_user_id: int
) -> MaterialOutputOut:
    data = payload.model_dump()
    with db.transaction() as cursor:
        batch = recycling_repo.get_batch_by_id(cursor, batch_id, lock_for_update=True)
        if batch is None:
            raise NotFoundError(f"Processing batch {batch_id} not found.")
        if str(batch["batch_status"]) == "COMPLETED":
            raise BusinessRuleError("Cannot add output lines to a COMPLETED processing batch.")
        line_no = recycling_repo.next_output_line_no(cursor, batch_id)
        inserted = recycling_repo.insert_batch_output(cursor, batch_id, line_no, data)
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name="processed_material_output",
            record_pk=f"{batch_id}:{line_no}",
            action="INSERT",
            after=data,
        )
    return MaterialOutputOut(**inserted)
