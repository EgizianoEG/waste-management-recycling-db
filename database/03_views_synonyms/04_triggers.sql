-- =============================================================================
-- 04_triggers.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Set-based AFTER triggers (trg_*) enforcing audit logging, snapshot sync, and
-- cross-table business rules.
--
-- T-SQL notes (for developers coming from MySQL):
--   - Unlike MySQL's FOR EACH ROW triggers (NEW / OLD), SQL Server triggers fire
--     once per DML statement and expose multi-row virtual tables: inserted (new
--     rows) and deleted (old rows). All logic below is written set-based.
--   - FOR JSON PATH, WITHOUT_ARRAY_WRAPPER serializes row snapshots to JSON.
--   - Backend pyodbc note: on tables with AFTER triggers (intake_load,
--     service_request), use SELECT CAST(SCOPE_IDENTITY() AS INT) after INSERT
--     instead of OUTPUT INSERTED.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- 1. dbo.trg_intake_load_audit_sync (AFTER INSERT, UPDATE on dbo.intake_load)
--    - Writes set-based audit_log rows for all affected intake loads.
--    - Refreshes the collection_trip.total_collected_kg snapshot cache (BR-06).
CREATE OR ALTER TRIGGER dbo.trg_intake_load_audit_sync
ON dbo.intake_load
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF NOT EXISTS (SELECT 1 FROM inserted)
        RETURN;

    -- Refresh cached total_collected_kg on all affected collection trips (set-based)
    UPDATE ct
    SET ct.total_collected_kg = agg.total_net_kg
    FROM dbo.collection_trip AS ct
    INNER JOIN
    (
        SELECT DISTINCT trip_id FROM inserted
        UNION
        SELECT DISTINCT trip_id FROM deleted
    ) AS affected
        ON affected.trip_id = ct.trip_id
    LEFT OUTER JOIN
    (
        SELECT
            il.trip_id,
            SUM(il.net_weight_kg) AS total_net_kg
        FROM dbo.intake_load AS il
        GROUP BY il.trip_id
    ) AS agg
        ON agg.trip_id = ct.trip_id;

    -- Set-based audit trail entry (user_account_id NULL = DB-engine trigger action)
    INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action, before_json, after_json)
    SELECT
        NULL,
        N'intake_load',
        CAST(i.intake_load_id AS NVARCHAR(50)),
        CASE WHEN d.intake_load_id IS NULL THEN N'INSERT' ELSE N'UPDATE' END,
        CASE
            WHEN d.intake_load_id IS NULL THEN NULL
            ELSE (
                SELECT
                    d.trip_id,
                    d.center_id,
                    d.batch_id,
                    d.net_weight_kg,
                    d.rejected_weight_kg,
                    d.accepted_weight_kg,
                    d.inspection_decision
                FOR JSON PATH, WITHOUT_ARRAY_WRAPPER
            )
        END,
        (
            SELECT
                i.trip_id,
                i.center_id,
                i.batch_id,
                i.net_weight_kg,
                i.rejected_weight_kg,
                i.accepted_weight_kg,
                i.inspection_decision
            FOR JSON PATH, WITHOUT_ARRAY_WRAPPER
        )
    FROM inserted AS i
    LEFT OUTER JOIN deleted AS d
        ON d.intake_load_id = i.intake_load_id;
END;
GO

-- 2. dbo.trg_service_request_audit_guard (AFTER INSERT, UPDATE on dbo.service_request)
--    - Enforces non-empty resolution_notes when status IN ('RESOLVED','CLOSED') (FR-20).
--    - Writes set-based audit_log rows for all affected service requests.
CREATE OR ALTER TRIGGER dbo.trg_service_request_audit_guard
ON dbo.service_request
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF NOT EXISTS (SELECT 1 FROM inserted)
        RETURN;

    IF EXISTS
    (
        SELECT 1
        FROM inserted AS i
        WHERE i.status IN (N'RESOLVED', N'CLOSED')
          AND (
              i.resolution_notes IS NULL
              OR LEN(LTRIM(RTRIM(i.resolution_notes))) = 0
          )
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50020, 'resolution_notes is required when service_request status is RESOLVED or CLOSED (FR-20).', 1;
    END;

    INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action, before_json, after_json)
    SELECT
        NULL,
        N'service_request',
        CAST(i.request_id AS NVARCHAR(50)),
        CASE WHEN d.request_id IS NULL THEN N'INSERT' ELSE N'UPDATE' END,
        CASE
            WHEN d.request_id IS NULL THEN NULL
            ELSE (
                SELECT
                    d.status,
                    d.priority,
                    d.assigned_employee_id,
                    d.is_escalated,
                    d.resolved_at
                FOR JSON PATH, WITHOUT_ARRAY_WRAPPER
            )
        END,
        (
            SELECT
                i.status,
                i.priority,
                i.assigned_employee_id,
                i.is_escalated,
                i.resolved_at
            FOR JSON PATH, WITHOUT_ARRAY_WRAPPER
        )
    FROM inserted AS i
    LEFT OUTER JOIN deleted AS d
        ON d.request_id = i.request_id;
END;
GO

-- 3. dbo.trg_route_bin_stop_fr09_check (AFTER INSERT, UPDATE on dbo.route_bin_stop)
--    - Enforces SRS FR-09: every bin assigned to a collection route must match
--      that route's zone_id AND waste_stream_id. Fully set-based for multi-row DML.
CREATE OR ALTER TRIGGER dbo.trg_route_bin_stop_fr09_check
ON dbo.route_bin_stop
AFTER INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF NOT EXISTS (SELECT 1 FROM inserted)
        RETURN;

    IF EXISTS
    (
        SELECT 1
        FROM inserted AS i
        INNER JOIN dbo.collection_route AS cr
            ON cr.route_id = i.route_id
        INNER JOIN dbo.smart_bin AS sb
            ON sb.bin_id = i.bin_id
        WHERE sb.zone_id <> cr.zone_id
           OR sb.waste_stream_id <> cr.waste_stream_id
    )
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 50009, 'FR-09 violation: smart_bin zone_id and waste_stream_id must match the collection_route.', 1;
    END;
END;
GO
