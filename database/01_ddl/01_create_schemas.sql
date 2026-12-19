-- =============================================================================
-- 01_create_schemas.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
-- Creates application schemas (dbo, rpt, ops) safely with IF NOT EXISTS guards.
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'dbo')
BEGIN
    EXEC(N'CREATE SCHEMA dbo');
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'rpt')
BEGIN
    EXEC(N'CREATE SCHEMA rpt');
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'ops')
BEGIN
    EXEC(N'CREATE SCHEMA ops');
END;
GO
