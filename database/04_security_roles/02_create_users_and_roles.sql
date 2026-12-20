-- =============================================================================
-- 02_create_users_and_roles.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Database-level CREATE USER, 6 custom CREATE ROLE definitions (db_role_*),
-- GRANT, DENY, and UNMASK permissions per SRS.md §3.1, §5 BR-08, and
-- ARCHITECTURE.md §2.3.
--
-- T-SQL notes (for developers coming from MySQL):
--   - DENY explicitly overrides any GRANT (even via role membership).
--   - GRANT UNMASK lifts Dynamic Data Masking (MASKED WITH) for privileged roles.
--   - Schema permissions: SCHEMA::dbo (base tables/views), SCHEMA::rpt (reporting
--     synonyms), SCHEMA::ops (operational synonyms).
--
-- Run inside the target application database after 01_create_logins.sql.
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- =============================================================================
-- 1. Create Database Users mapped to Server Logins
-- =============================================================================
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_admin')
    CREATE USER usr_wm_admin FOR LOGIN login_wm_admin;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_dispatch')
    CREATE USER usr_wm_dispatch FOR LOGIN login_wm_dispatch;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_driver')
    CREATE USER usr_wm_driver FOR LOGIN login_wm_driver;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_inspector')
    CREATE USER usr_wm_inspector FOR LOGIN login_wm_inspector;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_analyst')
    CREATE USER usr_wm_analyst FOR LOGIN login_wm_analyst;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_citizen_app')
    CREATE USER usr_wm_citizen_app FOR LOGIN login_wm_citizen_app;
GO

-- =============================================================================
-- 2. Create 6 Custom Database Roles
-- =============================================================================
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_sys_admin' AND type = 'R')
    CREATE ROLE db_role_sys_admin;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_dispatcher' AND type = 'R')
    CREATE ROLE db_role_dispatcher;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_field_driver' AND type = 'R')
    CREATE ROLE db_role_field_driver;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_facility_inspector' AND type = 'R')
    CREATE ROLE db_role_facility_inspector;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_env_analyst' AND type = 'R')
    CREATE ROLE db_role_env_analyst;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_citizen_portal' AND type = 'R')
    CREATE ROLE db_role_citizen_portal;
GO

-- Map users to roles
ALTER ROLE db_role_sys_admin          ADD MEMBER usr_wm_admin;
ALTER ROLE db_role_dispatcher         ADD MEMBER usr_wm_dispatch;
ALTER ROLE db_role_field_driver       ADD MEMBER usr_wm_driver;
ALTER ROLE db_role_facility_inspector ADD MEMBER usr_wm_inspector;
ALTER ROLE db_role_env_analyst        ADD MEMBER usr_wm_analyst;
ALTER ROLE db_role_citizen_portal     ADD MEMBER usr_wm_citizen_app;
GO

-- =============================================================================
-- 3. Role 1: db_role_sys_admin
--    Full CRUD on master & system tables; SELECT-only on audit_log; UNMASK.
-- =============================================================================
GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::dbo TO db_role_sys_admin;
GRANT SELECT ON SCHEMA::rpt TO db_role_sys_admin;
GRANT SELECT ON SCHEMA::ops TO db_role_sys_admin;

-- Enforce append-only audit_log: inserts happen via triggers/procedures only
DENY INSERT, UPDATE, DELETE ON dbo.audit_log TO db_role_sys_admin;

GRANT EXECUTE ON dbo.sp_flag_offline_bins TO db_role_sys_admin;
GRANT EXECUTE ON dbo.sp_escalate_overdue_requests TO db_role_sys_admin;
GRANT UNMASK TO db_role_sys_admin;
GO

-- =============================================================================
-- 4. Role 2: db_role_dispatcher
--    CRUD on routes, schedules, trips, service_requests; read views/synonyms.
-- =============================================================================
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.collection_route TO db_role_dispatcher;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.route_bin_stop TO db_role_dispatcher;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.collection_schedule TO db_role_dispatcher;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.collection_trip TO db_role_dispatcher;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.service_request TO db_role_dispatcher;
GRANT SELECT, INSERT ON dbo.request_status_history TO db_role_dispatcher;

GRANT SELECT ON dbo.vw_active_smart_bins TO db_role_dispatcher;
GRANT SELECT ON dbo.vw_active_fleet TO db_role_dispatcher;
GRANT SELECT ON ops.syn_live_bin_status TO db_role_dispatcher;
GRANT SELECT ON ops.syn_active_fleet TO db_role_dispatcher;
GRANT SELECT ON dbo.employee TO db_role_dispatcher;
GRANT SELECT ON dbo.citizen TO db_role_dispatcher;

GRANT EXECUTE ON dbo.sp_flag_offline_bins TO db_role_dispatcher;
GRANT EXECUTE ON dbo.sp_escalate_overdue_requests TO db_role_dispatcher;

DENY SELECT, INSERT, UPDATE, DELETE ON dbo.audit_log TO db_role_dispatcher;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.user_account TO db_role_dispatcher;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.otp_verification TO db_role_dispatcher;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.role TO db_role_dispatcher;

-- Portability note (SRS.md §5 BR-08): SQL Server 2019 supports database-wide
-- GRANT UNMASK only. On SQL Server 2022 / Azure SQL, narrow this to:
--   GRANT UNMASK ON dbo.citizen (phone) TO db_role_dispatcher;
--   GRANT UNMASK ON dbo.employee (phone) TO db_role_dispatcher;
GRANT UNMASK TO db_role_dispatcher;
GO

-- =============================================================================
-- 5. Role 3: db_role_field_driver
--    Read assigned stops view; restricted trip status updates & pickup logging.
-- =============================================================================
GRANT SELECT ON dbo.vw_driver_assigned_stops TO db_role_field_driver;
GRANT SELECT, UPDATE (trip_status, started_at, completed_at) ON dbo.collection_trip TO db_role_field_driver;
GRANT SELECT, INSERT, UPDATE ON dbo.trip_bin_pickup TO db_role_field_driver;

DENY SELECT, INSERT, UPDATE, DELETE ON dbo.employee TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.citizen TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.audit_log TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.user_account TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.otp_verification TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.intake_load TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.processing_batch TO db_role_field_driver;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.processed_material_output TO db_role_field_driver;
GO

-- =============================================================================
-- 6. Role 4: db_role_facility_inspector
--    CRUD on intake_load, processing_batch, processed_material_output;
--    SELECT on dbo.vw_incoming_recycling_trips.
-- =============================================================================
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.intake_load TO db_role_facility_inspector;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.processing_batch TO db_role_facility_inspector;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.processed_material_output TO db_role_facility_inspector;
GRANT SELECT ON dbo.vw_incoming_recycling_trips TO db_role_facility_inspector;

DENY SELECT, INSERT, UPDATE, DELETE ON dbo.employee TO db_role_facility_inspector;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.citizen TO db_role_facility_inspector;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.audit_log TO db_role_facility_inspector;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.user_account TO db_role_facility_inspector;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.otp_verification TO db_role_facility_inspector;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.service_request TO db_role_facility_inspector;
GO

-- =============================================================================
-- 7. Role 5: db_role_env_analyst
--    Read-only strictly via KPI views & rpt synonyms. Zero base-table access.
--    Note: Do NOT DENY SELECT ON SCHEMA::dbo (it would block view ownership
--    chaining). Only explicit DML writes and unreferenced sensitive tables denied.
-- =============================================================================
GRANT SELECT ON dbo.vw_zone_waste_kpis TO db_role_env_analyst;
GRANT SELECT ON dbo.vw_recycling_efficiency_kpis TO db_role_env_analyst;
GRANT SELECT ON rpt.syn_zone_waste_kpis TO db_role_env_analyst;
GRANT SELECT ON rpt.syn_recycling_efficiency TO db_role_env_analyst;

DENY INSERT, UPDATE, DELETE ON SCHEMA::dbo TO db_role_env_analyst;
DENY SELECT ON dbo.employee TO db_role_env_analyst;
DENY SELECT ON dbo.citizen TO db_role_env_analyst;
DENY SELECT ON dbo.user_account TO db_role_env_analyst;
DENY SELECT ON dbo.otp_verification TO db_role_env_analyst;
DENY SELECT ON dbo.audit_log TO db_role_env_analyst;
DENY SELECT ON dbo.role TO db_role_env_analyst;
GO

-- =============================================================================
-- 8. Role 6: db_role_citizen_portal
--    Public zone schedules view; scoped INSERT/SELECT on service_request & OTP.
-- =============================================================================
GRANT SELECT ON dbo.vw_public_zone_schedules TO db_role_citizen_portal;
GRANT SELECT, INSERT ON dbo.service_request TO db_role_citizen_portal;
GRANT SELECT, INSERT ON dbo.otp_verification TO db_role_citizen_portal;

DENY UPDATE, DELETE ON dbo.service_request TO db_role_citizen_portal;
DENY UPDATE, DELETE ON dbo.otp_verification TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.employee TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.audit_log TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.user_account TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.role TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.intake_load TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.truck TO db_role_citizen_portal;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.driver TO db_role_citizen_portal;
GO
