"""Repository for reference tables, staff dropdowns, and dbo.vw_public_zone_schedules."""

from __future__ import annotations

from typing import Any

from app.core.database import DatabaseSession
from app.repositories.base import execute_scalar_identity, fetch_all_dicts, fetch_one_dict
from app.services import audit_service

_REF_TABLES: dict[str, tuple[str, str, list[str]]] = {
    "zone": (
        "dbo.zone",
        "zone_id",
        ["zone_id", "code", "name", "district", "area_km2", "population", "created_at"],
    ),
    "waste_code": (
        "dbo.waste_code",
        "waste_code_id",
        ["waste_code_id", "code", "description", "is_hazardous", "created_at"],
    ),
    "waste_stream": (
        "dbo.waste_stream",
        "waste_stream_id",
        [
            "waste_stream_id",
            "code",
            "name",
            "bulk_density_kg_m3",
            "is_divertible",
            "is_hazmat_required",
            "waste_code_id",
            "created_at",
        ],
    ),
    "recycling_center": (
        "dbo.recycling_center",
        "center_id",
        [
            "center_id",
            "center_code",
            "name",
            "address",
            "zone_id",
            "center_type",
            "daily_capacity_tons",
            "max_contamination_pct",
            "created_at",
        ],
    ),
}


# --- Generic reference-table CRUD ---

def list_ref(db: DatabaseSession, key: str, limit: int, offset: int) -> tuple[list[dict[str, Any]], int]:
    table, pk_col, cols = _REF_TABLES[key]
    col_sql = ", ".join(cols)
    cursor = db.cursor()
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE deleted_at IS NULL")
        total = int(cursor.fetchone()[0])
        cursor.execute(
            f"""
            SELECT {col_sql}
            FROM {table}
            WHERE deleted_at IS NULL
            ORDER BY {pk_col} ASC
            OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
            """,
            (offset, limit),
        )
        return fetch_all_dicts(cursor), total
    finally:
        cursor.close()


def get_ref_by_id(db: DatabaseSession, key: str, record_id: int) -> dict[str, Any] | None:
    table, pk_col, cols = _REF_TABLES[key]
    col_sql = ", ".join(cols)
    cursor = db.cursor()
    try:
        cursor.execute(
            f"SELECT {col_sql} FROM {table} WHERE {pk_col} = ? AND deleted_at IS NULL",
            (record_id,),
        )
        return fetch_one_dict(cursor)
    finally:
        cursor.close()


def create_ref(
    db: DatabaseSession, key: str, data: dict[str, Any], actor_user_id: int
) -> dict[str, Any]:
    table, pk_col, cols = _REF_TABLES[key]
    allowed_cols = [c for c in cols if c not in (pk_col, "created_at")]
    insert_cols = [c for c in allowed_cols if c in data]
    placeholders = ", ".join("?" for _ in insert_cols)
    col_list = ", ".join(insert_cols)
    values = tuple(data[c] for c in insert_cols)
    select_sql = ", ".join(cols)

    with db.transaction() as cursor:
        new_id = execute_scalar_identity(
            cursor,
            f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
            values,
        )
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name=key,
            record_pk=new_id,
            action="INSERT",
            after=data,
        )
        cursor.execute(f"SELECT {select_sql} FROM {table} WHERE {pk_col} = ?", (new_id,))
        return fetch_one_dict(cursor) or {}


def update_ref(
    db: DatabaseSession, key: str, record_id: int, updates: dict[str, Any], actor_user_id: int
) -> dict[str, Any] | None:
    table, pk_col, cols = _REF_TABLES[key]
    allowed = {c for c in cols if c not in (pk_col, "created_at")}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    select_sql = ", ".join(cols)

    with db.transaction() as cursor:
        cursor.execute(
            f"SELECT {select_sql} FROM {table} WHERE {pk_col} = ? AND deleted_at IS NULL",
            (record_id,),
        )
        before = fetch_one_dict(cursor)
        if before is None:
            return None
        if filtered:
            set_sql = ", ".join(f"{col} = ?" for col in filtered)
            cursor.execute(
                f"UPDATE {table} SET {set_sql} WHERE {pk_col} = ? AND deleted_at IS NULL",
                (*filtered.values(), record_id),
            )
            audit_service.log_mutation(
                cursor,
                actor_user_id=actor_user_id,
                table_name=key,
                record_pk=record_id,
                action="UPDATE",
                before=before,
                after=filtered,
            )
        cursor.execute(f"SELECT {select_sql} FROM {table} WHERE {pk_col} = ?", (record_id,))
        return fetch_one_dict(cursor)


def soft_delete_ref(db: DatabaseSession, key: str, record_id: int, actor_user_id: int) -> bool:
    table, pk_col, cols = _REF_TABLES[key]
    select_sql = ", ".join(cols)
    with db.transaction() as cursor:
        cursor.execute(
            f"SELECT {select_sql} FROM {table} WHERE {pk_col} = ? AND deleted_at IS NULL",
            (record_id,),
        )
        before = fetch_one_dict(cursor)
        if before is None:
            return False
        cursor.execute(
            f"UPDATE {table} SET deleted_at = SYSUTCDATETIME() WHERE {pk_col} = ? AND deleted_at IS NULL",
            (record_id,),
        )
        audit_service.log_mutation(
            cursor,
            actor_user_id=actor_user_id,
            table_name=key,
            record_pk=record_id,
            action="SOFT_DELETE",
            before=before,
        )
        return True


# --- Staff dropdowns & public schedules ---

def list_employees(db: DatabaseSession, include_salary: bool) -> list[dict[str, Any]]:
    salary_col = "salary_egp" if include_salary else "CAST(NULL AS DECIMAL(10, 2)) AS salary_egp"
    cursor = db.cursor()
    try:
        cursor.execute(
            f"""
            SELECT
                employee_id,
                employee_code,
                first_name,
                last_name,
                phone,
                email,
                role_discriminator,
                hire_date,
                {salary_col},
                user_account_id
            FROM dbo.employee
            WHERE deleted_at IS NULL
            ORDER BY employee_id ASC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def list_drivers(db: DatabaseSession) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                d.employee_id,
                e.employee_code,
                e.first_name,
                e.last_name,
                d.license_number,
                d.license_class,
                d.license_expiry_date,
                d.is_hazmat_certified,
                d.medical_cert_expiry_date
            FROM dbo.driver AS d
            INNER JOIN dbo.employee AS e
                ON e.employee_id = d.employee_id
            WHERE e.deleted_at IS NULL
            ORDER BY d.employee_id ASC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def list_inspectors(db: DatabaseSession) -> list[dict[str, Any]]:
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            SELECT
                fi.employee_id,
                e.employee_code,
                e.first_name,
                e.last_name,
                fi.center_id,
                rc.name AS center_name,
                fi.certification_code,
                fi.cert_expiry_date
            FROM dbo.facility_inspector AS fi
            INNER JOIN dbo.employee AS e
                ON e.employee_id = fi.employee_id
            INNER JOIN dbo.recycling_center AS rc
                ON rc.center_id = fi.center_id
            WHERE e.deleted_at IS NULL
            ORDER BY fi.employee_id ASC
            """
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()


def list_public_schedules(
    db: DatabaseSession, *, zone_code: str | None = None, stream_code: str | None = None
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if zone_code:
        clauses.append("zone_code = ?")
        params.append(zone_code)
    if stream_code:
        clauses.append("stream_code = ?")
        params.append(stream_code)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    cursor = db.cursor()
    try:
        cursor.execute(
            f"""
            SELECT
                schedule_id,
                zone_code,
                zone_name,
                stream_code,
                stream_name,
                route_code,
                route_name,
                day_of_week,
                shift_start,
                shift_end,
                frequency,
                effective_from,
                effective_to
            FROM dbo.vw_public_zone_schedules
            {where_sql}
            ORDER BY zone_code ASC, day_of_week ASC, shift_start ASC
            """,
            tuple(params),
        )
        return fetch_all_dicts(cursor)
    finally:
        cursor.close()
