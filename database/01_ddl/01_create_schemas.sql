-- =============================================================================
-- 01_create_schemas.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Creates the three application schemas inside the target database safely using
-- IF NOT EXISTS guards.
--
-- Schema shorthand meanings (SQL Server note: unlike MySQL where SCHEMA is a
-- synonym for DATABASE, a single SQL Server database contains multiple schemas
-- acting as object namespaces and permission boundaries):
--   - dbo (Database Owner): SQL Server default schema. Holds all 28 base tables,
--     8 governed views, 2 stored procedures, and 3 triggers. Keeping tables and
--     views in dbo preserves ownership chaining so restricted roles can query
--     views without direct SELECT permissions on underlying base tables.
--   - rpt (Reporting): Consumer-facing namespace for analytical KPI synonyms
--     (e.g., rpt.syn_zone_waste_kpis) queried by Environmental Analysts.
--   - ops (Operations): Consumer-facing namespace for live operational synonyms
--     (e.g., ops.syn_live_bin_status) queried by Dispatchers.
--
-- T-SQL notes:
--   - GO is a client batch separator (SSMS / sqlcmd), not a SQL statement.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- dbo: Database Owner (default schema for tables, views, procedures, triggers)
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'dbo')
BEGIN
    EXEC(N'CREATE SCHEMA dbo');
END;
GO

-- rpt: Reporting (analytical KPI synonyms for BI and Environmental Analysts)
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'rpt')
BEGIN
    EXEC(N'CREATE SCHEMA rpt');
END;
GO

-- ops: Operations (live fleet and bin status synonyms for Dispatchers)
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'ops')
BEGIN
    EXEC(N'CREATE SCHEMA ops');
END;
GO
