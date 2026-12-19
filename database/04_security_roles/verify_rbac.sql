-- =============================================================================
-- verify_rbac.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
-- Standalone T-SQL verification script using EXECUTE AS USER to prove:
--   1. Every custom DB role's GRANT and DENY boundaries work as expected.
--   2. Dynamic Data Masking (DDM) masks phone, email, and salary_egp for
--      non-UNMASK users and reveals them for UNMASK roles (admin/dispatcher).
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

SET NOCOUNT ON;
GO

-- =============================================================================
-- 1. Verify db_role_sys_admin (usr_wm_admin): full read + UNMASK + no audit DML
-- =============================================================================
PRINT N'--- [1] Testing usr_wm_admin (db_role_sys_admin) ---';
EXECUTE AS USER = N'usr_wm_admin';

-- Expected: UNMASKED phone, email, salary_egp
SELECT TOP (3) employee_code, phone, email, salary_egp
FROM dbo.employee
ORDER BY employee_id;

-- Expected: ALLOWED (SELECT on audit_log)
SELECT COUNT(*) AS admin_audit_log_count
FROM dbo.audit_log;

-- Expected: DENIED (direct INSERT on audit_log)
BEGIN TRY
    INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action)
    VALUES (NULL, N'test', N'0', N'INSERT');
    PRINT N'FAIL: usr_wm_admin should NOT be able to INSERT into audit_log';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_admin INSERT audit_log blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 2. Verify db_role_dispatcher (usr_wm_dispatch): ops synonyms + UNMASK
-- =============================================================================
PRINT N'--- [2] Testing usr_wm_dispatch (db_role_dispatcher) ---';
EXECUTE AS USER = N'usr_wm_dispatch';

-- Expected: ALLOWED (ops synonyms)
SELECT TOP (3) bin_code, zone_code, current_fill_pct, status
FROM ops.syn_live_bin_status;

SELECT TOP (3) plate_number, truck_type, compatible_streams
FROM ops.syn_active_fleet;

-- Expected: DENIED (audit_log)
BEGIN TRY
    SELECT TOP (1) audit_log_id FROM dbo.audit_log;
    PRINT N'FAIL: usr_wm_dispatch should NOT read audit_log';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_dispatch SELECT audit_log blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 3. Verify db_role_field_driver (usr_wm_driver): assigned stops only
-- =============================================================================
PRINT N'--- [3] Testing usr_wm_driver (db_role_field_driver) ---';
EXECUTE AS USER = N'usr_wm_driver';

-- Expected: ALLOWED
SELECT TOP (3) trip_id, route_code, stop_sequence, bin_code
FROM dbo.vw_driver_assigned_stops;

-- Expected: DENIED (employee PII / salary)
BEGIN TRY
    SELECT TOP (1) salary_egp FROM dbo.employee;
    PRINT N'FAIL: usr_wm_driver should NOT read dbo.employee';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_driver SELECT employee blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 4. Verify db_role_facility_inspector (usr_wm_inspector)
-- =============================================================================
PRINT N'--- [4] Testing usr_wm_inspector (db_role_facility_inspector) ---';
EXECUTE AS USER = N'usr_wm_inspector';

-- Expected: ALLOWED
SELECT TOP (3) trip_id, route_code, stream_code, plate_number
FROM dbo.vw_incoming_recycling_trips;

SELECT COUNT(*) AS inspector_intake_count
FROM dbo.intake_load;

-- Expected: DENIED (service_request)
BEGIN TRY
    SELECT TOP (1) request_id FROM dbo.service_request;
    PRINT N'FAIL: usr_wm_inspector should NOT read dbo.service_request';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_inspector SELECT service_request blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 5. Verify db_role_env_analyst (usr_wm_analyst): rpt synonyms only, zero base tables
-- =============================================================================
PRINT N'--- [5] Testing usr_wm_analyst (db_role_env_analyst) ---';
EXECUTE AS USER = N'usr_wm_analyst';

-- Expected: ALLOWED via ownership chaining on views/synonyms
SELECT zone_code, total_trips, total_collected_kg, inbound_rejection_rate_pct
FROM rpt.syn_zone_waste_kpis;

SELECT center_code, total_inbound_net_kg, processing_recovery_rate_pct, net_recycling_rate_pct
FROM rpt.syn_recycling_efficiency;

-- Expected: DENIED (direct base-table access to smart_bin & employee)
BEGIN TRY
    SELECT TOP (1) bin_id FROM dbo.smart_bin;
    PRINT N'FAIL: usr_wm_analyst should NOT read base table dbo.smart_bin';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_analyst SELECT dbo.smart_bin blocked -> ', ERROR_MESSAGE());
END CATCH;

BEGIN TRY
    SELECT TOP (1) email FROM dbo.employee;
    PRINT N'FAIL: usr_wm_analyst should NOT read dbo.employee';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_analyst SELECT dbo.employee blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 6. Verify db_role_citizen_portal (usr_wm_citizen_app)
-- =============================================================================
PRINT N'--- [6] Testing usr_wm_citizen_app (db_role_citizen_portal) ---';
EXECUTE AS USER = N'usr_wm_citizen_app';

-- Expected: ALLOWED
SELECT TOP (3) zone_code, stream_code, day_of_week, shift_start, shift_end
FROM dbo.vw_public_zone_schedules;

-- Expected: DENIED (DELETE on service_request)
BEGIN TRY
    DELETE FROM dbo.service_request WHERE request_id = 1;
    PRINT N'FAIL: usr_wm_citizen_app should NOT DELETE from service_request';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_citizen_app DELETE service_request blocked -> ', ERROR_MESSAGE());
END CATCH;

-- Expected: DENIED (employee)
BEGIN TRY
    SELECT TOP (1) first_name FROM dbo.employee;
    PRINT N'FAIL: usr_wm_citizen_app should NOT read dbo.employee';
END TRY
BEGIN CATCH
    PRINT CONCAT(N'PASS: usr_wm_citizen_app SELECT employee blocked -> ', ERROR_MESSAGE());
END CATCH;

REVERT;
GO

-- =============================================================================
-- 7. Dedicated Dynamic Data Masking (DDM) Verification (WITHOUT LOGIN user)
--    Creates a temporary read-only user without UNMASK, verifies masked output
--    for employee.{phone, email, salary_egp} and citizen.{phone, email}, then drops it.
-- =============================================================================
PRINT N'--- [7] Testing Dynamic Data Masking (DDM) without UNMASK ---';

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_ddm_verify_temp')
    CREATE USER usr_ddm_verify_temp WITHOUT LOGIN;

GRANT SELECT ON dbo.employee TO usr_ddm_verify_temp;
GRANT SELECT ON dbo.citizen TO usr_ddm_verify_temp;
GO

EXECUTE AS USER = N'usr_ddm_verify_temp';

-- Expected: phone -> '01XXXXXX67', email -> 'kXXX@XXXX.com', salary_egp -> 0.00
SELECT TOP (3) employee_code, phone, email, salary_egp
FROM dbo.employee
ORDER BY employee_id;

-- Expected: phone -> '01XXXXXX99', email -> 'yXXX@XXXX.com'
SELECT TOP (3) citizen_id, first_name, phone, email
FROM dbo.citizen
WHERE citizen_id > 0
ORDER BY citizen_id;

REVERT;
GO

DROP USER usr_ddm_verify_temp;
GO
