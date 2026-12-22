-- =============================================================================
-- 04_indexes.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Creates:
--   1. Filtered unique indexes (uq_<table>_<col>) for soft-deleted master tables
--      and nullable 1:1 foreign keys (SRS BR-04).
--   2. A plain non-unique spatial index on smart_bin(location_lat, location_lng)
--      so co-located bins of different waste streams can share GPS coordinates.
--   3. Non-clustered B+-tree covering indexes (ix_<table>_<cols>) for Elmasri
--      Ch. 18 operational and reporting access paths.
--
-- T-SQL notes (for developers coming from MySQL):
--   - WHERE deleted_at IS NULL / WHERE col IS NOT NULL: Filtered (partial)
--     index. Required in SQL Server because plain UNIQUE constraints treat two
--     NULLs as equal (unlike MySQL) and cannot ignore soft-deleted rows.
--   - INCLUDE (...): Adds non-key columns to index leaf pages so SELECT queries
--     are satisfied directly from the index (covering index) without key lookups.
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- =============================================================================
-- 1. Filtered Unique Indexes (Soft-Delete Active Uniqueness & Nullable Links)
-- =============================================================================

CREATE UNIQUE NONCLUSTERED INDEX uq_waste_code_code
    ON dbo.waste_code (code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_zone_code
    ON dbo.zone (code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_waste_stream_code
    ON dbo.waste_stream (code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_smart_bin_bin_code
    ON dbo.smart_bin (bin_code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_truck_plate_number
    ON dbo.truck (plate_number)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_truck_vin
    ON dbo.truck (vin)
    WHERE vin IS NOT NULL AND deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_employee_employee_code
    ON dbo.employee (employee_code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_employee_email
    ON dbo.employee (email)
    WHERE email IS NOT NULL AND deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_employee_user_account_id
    ON dbo.employee (user_account_id)
    WHERE user_account_id IS NOT NULL AND deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_collection_route_route_code
    ON dbo.collection_route (route_code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_recycling_center_center_code
    ON dbo.recycling_center (center_code)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_citizen_email
    ON dbo.citizen (email)
    WHERE email IS NOT NULL AND deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_citizen_user_account_id
    ON dbo.citizen (user_account_id)
    WHERE user_account_id IS NOT NULL AND deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_user_account_username
    ON dbo.user_account (username)
    WHERE deleted_at IS NULL;
GO

CREATE UNIQUE NONCLUSTERED INDEX uq_user_account_email
    ON dbo.user_account (email)
    WHERE deleted_at IS NULL;
GO

-- =============================================================================
-- 2. Spatial Map Lookup Index (Plain Non-Unique per Design Decision)
--    Multiple bins for different streams may share station coordinates.
-- =============================================================================

CREATE NONCLUSTERED INDEX ix_smart_bin_location_lat_lng
    ON dbo.smart_bin (location_lat, location_lng)
    INCLUDE (bin_code, zone_id, waste_stream_id, status, current_fill_pct)
    WHERE deleted_at IS NULL;
GO

-- =============================================================================
-- 3. Operational & Reporting Covering Indexes (Elmasri Ch. 18 Access Paths)
-- =============================================================================

CREATE NONCLUSTERED INDEX ix_smart_bin_zone_stream_status
    ON dbo.smart_bin (zone_id, waste_stream_id, status)
    INCLUDE (bin_code, current_fill_pct, last_reading_at)
    WHERE deleted_at IS NULL;
GO

CREATE NONCLUSTERED INDEX ix_collection_trip_route_status_date
    ON dbo.collection_trip (route_id, trip_status, trip_date)
    INCLUDE (truck_id, driver_id, total_collected_kg);
GO

CREATE NONCLUSTERED INDEX ix_intake_load_center_batch
    ON dbo.intake_load (center_id, batch_id)
    INCLUDE (trip_id, net_weight_kg, rejected_weight_kg, accepted_weight_kg, contamination_pct, inspection_decision);
GO

CREATE NONCLUSTERED INDEX ix_intake_load_trip_id
    ON dbo.intake_load (trip_id)
    INCLUDE (net_weight_kg, accepted_weight_kg, rejected_weight_kg);
GO

CREATE NONCLUSTERED INDEX ix_service_request_status_sla
    ON dbo.service_request (status, is_escalated, sla_due_at)
    INCLUDE (zone_id, priority, category, submitted_at, resolved_at, is_sla_met);
GO

CREATE NONCLUSTERED INDEX ix_fuel_log_truck_fueled_at
    ON dbo.fuel_log (truck_id, fueled_at)
    INCLUDE (liters_dispensed, total_cost_egp, odometer_km);
GO

CREATE NONCLUSTERED INDEX ix_audit_log_user_logged_at
    ON dbo.audit_log (user_account_id, logged_at)
    INCLUDE (table_name, action, record_pk);
GO

CREATE NONCLUSTERED INDEX ix_intake_load_trip_decision_weighed
    ON dbo.intake_load (trip_id, inspection_decision, weighed_at);
GO

CREATE NONCLUSTERED INDEX ix_tbp_trip_outcome
    ON dbo.trip_bin_pickup (trip_id, outcome);
GO

CREATE NONCLUSTERED INDEX ix_bsr_bin_reading_at
    ON dbo.bin_sensor_reading (bin_id, reading_at DESC)
    INCLUDE (is_tilted);
GO
