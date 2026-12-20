-- =============================================================================
-- 01_create_logins.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Server-level SQL Server LOGIN provisioning for all 6 stakeholder roles.
--
-- T-SQL note (for developers coming from MySQL):
--   MySQL combines authentication and permissions in 'user'@'host'. SQL Server
--   splits authentication (CREATE LOGIN at the server / master level) from
--   database authorization (CREATE USER + CREATE ROLE inside the target DB in
--   02_create_users_and_roles.sql).
--
-- Deployment note:
--   - Local SQL Server: run against server context (e.g. master).
--   - Azure SQL Database: run this script in the [master] database BEFORE
--     running 02_create_users_and_roles.sql in the target application database.
--   - Replace placeholder passwords with strong secrets before shared deployment.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_admin')
    CREATE LOGIN login_wm_admin WITH PASSWORD = N'CHANGE_ME_Admin#2026!';
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_dispatch')
    CREATE LOGIN login_wm_dispatch WITH PASSWORD = N'CHANGE_ME_Dispatch#2026!';
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_driver')
    CREATE LOGIN login_wm_driver WITH PASSWORD = N'CHANGE_ME_Driver#2026!';
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_inspector')
    CREATE LOGIN login_wm_inspector WITH PASSWORD = N'CHANGE_ME_Inspector#2026!';
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_analyst')
    CREATE LOGIN login_wm_analyst WITH PASSWORD = N'CHANGE_ME_Analyst#2026!';
GO

IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'login_wm_citizen_app')
    CREATE LOGIN login_wm_citizen_app WITH PASSWORD = N'CHANGE_ME_Citizen#2026!';
GO
