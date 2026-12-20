-- =============================================================================
-- 03_stored_procedures.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- On-demand maintenance stored procedures (sp_*) for SRS.md FR-04 and FR-21.
--
-- T-SQL notes (for developers coming from MySQL):
--   - SET NOCOUNT ON suppresses "(N rows affected)" network messages for pyodbc.
--   - DECLARE @var TABLE (...): In-memory table variable capturing changed rows.
--   - OUTPUT deleted/inserted.* INTO @tbl: Atomically captures modified rows from
--     UPDATE in a single pass (no direct MySQL equivalent).
--   - BEGIN TRY ... BEGIN CATCH / THROW: Equivalent to MySQL SIGNAL + HANDLER.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- 1. dbo.sp_flag_offline_bins (FR-04)
--    Flags non-retired, non-maintenance smart bins that have not reported a
--    reading within @hours_threshold hours (default 24h) as SENSOR_OFFLINE.
CREATE OR ALTER PROCEDURE dbo.sp_flag_offline_bins
    @hours_threshold    INT = 24,
    @actor_user_id      INT = NULL
AS
BEGIN
    SET NOCOUNT ON;

    IF @hours_threshold <= 0
    BEGIN
        THROW 50004, 'hours_threshold must be greater than zero.', 1;
    END;

    DECLARE @cutoff_at DATETIME2(0) = DATEADD(HOUR, -@hours_threshold, SYSUTCDATETIME());
    DECLARE @flagged TABLE
    (
        bin_id      INT             NOT NULL,
        old_status  NVARCHAR(20)    NOT NULL
    );

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE dbo.smart_bin
        SET status = N'SENSOR_OFFLINE'
        OUTPUT deleted.bin_id, deleted.status
            INTO @flagged (bin_id, old_status)
        WHERE deleted_at IS NULL
          AND status IN (N'ACTIVE', N'ALERT_FULL', N'OVERFLOWING')
          AND COALESCE(last_reading_at, created_at) < @cutoff_at;

        INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action, before_json, after_json)
        SELECT
            @actor_user_id,
            N'smart_bin',
            CAST(f.bin_id AS NVARCHAR(50)),
            N'UPDATE',
            CONCAT(N'{"status":"', f.old_status, N'"}'),
            N'{"status":"SENSOR_OFFLINE"}'
        FROM @flagged AS f;

        COMMIT TRANSACTION;

        SELECT COUNT(*) AS flagged_offline_count
        FROM @flagged;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO

-- 2. dbo.sp_escalate_overdue_requests (FR-21)
--    Flags open/assigned/in-progress/on-hold service requests whose persisted
--    sla_due_at timestamp has passed as is_escalated = 1.
CREATE OR ALTER PROCEDURE dbo.sp_escalate_overdue_requests
    @actor_user_id  INT = NULL
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @now_utc DATETIME2(0) = SYSUTCDATETIME();
    DECLARE @escalated TABLE
    (
        request_id  INT NOT NULL
    );

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE dbo.service_request
        SET is_escalated = 1
        OUTPUT inserted.request_id
            INTO @escalated (request_id)
        WHERE status IN (N'OPEN', N'ASSIGNED', N'IN_PROGRESS', N'ON_HOLD')
          AND is_escalated = 0
          AND sla_due_at < @now_utc;

        INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action, before_json, after_json)
        SELECT
            @actor_user_id,
            N'service_request',
            CAST(e.request_id AS NVARCHAR(50)),
            N'UPDATE',
            N'{"is_escalated":0}',
            N'{"is_escalated":1}'
        FROM @escalated AS e;

        COMMIT TRANSACTION;

        SELECT COUNT(*) AS escalated_request_count
        FROM @escalated;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO
