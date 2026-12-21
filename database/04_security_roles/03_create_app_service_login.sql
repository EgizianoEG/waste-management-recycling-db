-- =============================================================================
-- 03_create_app_service_login.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Optional additive SQL Server LOGIN / USER / ROLE for the FastAPI backend
-- service when connecting via SQL Authentication (DB_TRUSTED_CONNECTION=no).
--
-- Why this script exists (D-6):
--   The 6 stakeholder logins in 01_create_logins.sql / 02_create_users_and_roles.sql
--   demonstrate least-privilege RBAC (and db_role_sys_admin denies INSERT on
--   dbo.audit_log). FastAPI connects through one service login with UNMASK and
--   INSERT on dbo.audit_log while enforcing role-scoped access via JWT + Pydantic.
--
-- Deployment note:
--   - Local Windows Auth (DB_TRUSTED_CONNECTION=yes): this script is optional.
--   - SQL Auth / Azure SQL: run the CREATE LOGIN block in [master], then the
--     USER/ROLE/GRANT block in [WasteManagementDB]. Replace the placeholder password.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- Part A: Server / [master] context
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_api')
    CREATE LOGIN login_wm_api WITH PASSWORD = N'CHANGE_ME_ApiService#2026!';
GO

-- Part B: Target application database ([WasteManagementDB]) context
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'usr_wm_api')
    CREATE USER usr_wm_api FOR LOGIN login_wm_api;
GO

IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'db_role_app_service' AND type = 'R')
    CREATE ROLE db_role_app_service;
GO

ALTER ROLE db_role_app_service ADD MEMBER usr_wm_api;
GO

GRANT SELECT, INSERT, UPDATE, DELETE ON SCHEMA::dbo TO db_role_app_service;
GRANT SELECT ON SCHEMA::rpt TO db_role_app_service;
GRANT SELECT ON SCHEMA::ops TO db_role_app_service;

-- audit_log remains append-only even for the API service login
DENY UPDATE, DELETE ON dbo.audit_log TO db_role_app_service;

GRANT EXECUTE ON dbo.sp_flag_offline_bins TO db_role_app_service;
GRANT EXECUTE ON dbo.sp_escalate_overdue_requests TO db_role_app_service;
GRANT UNMASK TO db_role_app_service;
GO
