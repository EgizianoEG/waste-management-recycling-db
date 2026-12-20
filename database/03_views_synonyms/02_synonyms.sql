-- =============================================================================
-- 02_synonyms.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Creates 4 governed synonyms (syn_*) in the rpt (Reporting) and ops (Operations)
-- schemas per SRS.md §3.2.
--
-- T-SQL notes (for developers coming from MySQL):
--   - A SQL Server SYNONYM is a schema-scoped alias pointing to another object
--     (no direct MySQL equivalent). It decouples reporting/operational consumers
--     from internal dbo view names while keeping dbo ownership chaining intact.
--   - SQL Server does not support CREATE OR ALTER SYNONYM, so each synonym uses
--     DROP SYNONYM IF EXISTS followed by CREATE SYNONYM.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- Reporting synonyms (rpt schema)
DROP SYNONYM IF EXISTS rpt.syn_zone_waste_kpis;
CREATE SYNONYM rpt.syn_zone_waste_kpis
    FOR dbo.vw_zone_waste_kpis;
GO

DROP SYNONYM IF EXISTS rpt.syn_recycling_efficiency;
CREATE SYNONYM rpt.syn_recycling_efficiency
    FOR dbo.vw_recycling_efficiency_kpis;
GO

-- Operational synonyms (ops schema)
DROP SYNONYM IF EXISTS ops.syn_live_bin_status;
CREATE SYNONYM ops.syn_live_bin_status
    FOR dbo.vw_active_smart_bins;
GO

DROP SYNONYM IF EXISTS ops.syn_active_fleet;
CREATE SYNONYM ops.syn_active_fleet
    FOR dbo.vw_active_fleet;
GO
