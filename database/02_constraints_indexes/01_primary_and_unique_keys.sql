-- =============================================================================
-- 01_primary_and_unique_keys.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Adds all 28 Primary Keys (pk_<table>) and plain UNIQUE constraints
-- (uq_<table>_<column>) for tables that do NOT use soft deletes (deleted_at).
--
-- T-SQL notes (for developers coming from MySQL):
--   - PRIMARY KEY CLUSTERED defines the physical B+-tree row order of the table
--     (similar to InnoDB's clustered primary key).
--   - Why are other unique keys in 04_indexes.sql instead of here?
--     In MySQL, a plain UNIQUE index allows multiple NULL values. In SQL Server,
--     a plain UNIQUE constraint treats two NULLs as duplicates and cannot filter
--     out soft-deleted rows (deleted_at IS NOT NULL). Filtered unique indexes in
--     04_indexes.sql solve both cases cleanly (SRS BR-04).
--   - Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- M1: Geography & Smart Bins
ALTER TABLE dbo.waste_code
    ADD CONSTRAINT pk_waste_code PRIMARY KEY CLUSTERED (waste_code_id);
GO

ALTER TABLE dbo.zone
    ADD CONSTRAINT pk_zone PRIMARY KEY CLUSTERED (zone_id);
GO

ALTER TABLE dbo.waste_stream
    ADD CONSTRAINT pk_waste_stream PRIMARY KEY CLUSTERED (waste_stream_id);
GO

ALTER TABLE dbo.smart_bin
    ADD CONSTRAINT pk_smart_bin PRIMARY KEY CLUSTERED (bin_id);
GO

ALTER TABLE dbo.bin_sensor_reading
    ADD CONSTRAINT pk_bin_sensor_reading PRIMARY KEY CLUSTERED (bin_id, reading_at);
GO

-- M2: Fleet & Workforce
ALTER TABLE dbo.truck
    ADD CONSTRAINT pk_truck PRIMARY KEY CLUSTERED (truck_id);
GO

ALTER TABLE dbo.truck_stream_compatibility
    ADD CONSTRAINT pk_truck_stream_compatibility PRIMARY KEY CLUSTERED (truck_id, waste_stream_id);
GO

ALTER TABLE dbo.employee
    ADD CONSTRAINT pk_employee PRIMARY KEY CLUSTERED (employee_id);
GO

ALTER TABLE dbo.driver
    ADD CONSTRAINT pk_driver PRIMARY KEY CLUSTERED (employee_id),
        CONSTRAINT uq_driver_license_number UNIQUE (license_number);
GO

ALTER TABLE dbo.facility_inspector
    ADD CONSTRAINT pk_facility_inspector PRIMARY KEY CLUSTERED (employee_id);
GO

ALTER TABLE dbo.fuel_log
    ADD CONSTRAINT pk_fuel_log PRIMARY KEY CLUSTERED (fuel_log_id);
GO

ALTER TABLE dbo.vehicle_maintenance_order
    ADD CONSTRAINT pk_vehicle_maintenance_order PRIMARY KEY CLUSTERED (maintenance_order_id);
GO

-- M3: Scheduling, Routes & Collection
ALTER TABLE dbo.collection_route
    ADD CONSTRAINT pk_collection_route PRIMARY KEY CLUSTERED (route_id);
GO

ALTER TABLE dbo.route_bin_stop
    ADD CONSTRAINT pk_route_bin_stop PRIMARY KEY CLUSTERED (route_id, bin_id),
        CONSTRAINT uq_route_bin_stop_route_seq UNIQUE (route_id, stop_sequence);
GO

ALTER TABLE dbo.collection_schedule
    ADD CONSTRAINT pk_collection_schedule PRIMARY KEY CLUSTERED (schedule_id);
GO

ALTER TABLE dbo.collection_trip
    ADD CONSTRAINT pk_collection_trip PRIMARY KEY CLUSTERED (trip_id);
GO

ALTER TABLE dbo.trip_bin_pickup
    ADD CONSTRAINT pk_trip_bin_pickup PRIMARY KEY CLUSTERED (trip_id, bin_id);
GO

-- M4: Recycling Operations
ALTER TABLE dbo.recycling_center
    ADD CONSTRAINT pk_recycling_center PRIMARY KEY CLUSTERED (center_id);
GO

ALTER TABLE dbo.intake_load
    ADD CONSTRAINT pk_intake_load PRIMARY KEY CLUSTERED (intake_load_id);
GO

ALTER TABLE dbo.processing_batch
    ADD CONSTRAINT pk_processing_batch PRIMARY KEY CLUSTERED (batch_id);
GO

ALTER TABLE dbo.processed_material_output
    ADD CONSTRAINT pk_processed_material_output PRIMARY KEY CLUSTERED (batch_id, output_line_no);
GO

-- M5: Citizens & Service Requests
ALTER TABLE dbo.citizen
    ADD CONSTRAINT pk_citizen PRIMARY KEY CLUSTERED (citizen_id);
GO

ALTER TABLE dbo.service_request
    ADD CONSTRAINT pk_service_request PRIMARY KEY CLUSTERED (request_id),
        CONSTRAINT uq_service_request_request_code UNIQUE (request_code);
GO

ALTER TABLE dbo.request_status_history
    ADD CONSTRAINT pk_request_status_history PRIMARY KEY CLUSTERED (request_id, history_seq_no);
GO

-- M6: Auth, OTP, Audit & Security
ALTER TABLE dbo.role
    ADD CONSTRAINT pk_role PRIMARY KEY CLUSTERED (role_id),
        CONSTRAINT uq_role_role_code UNIQUE (role_code);
GO

ALTER TABLE dbo.user_account
    ADD CONSTRAINT pk_user_account PRIMARY KEY CLUSTERED (user_account_id);
GO

ALTER TABLE dbo.otp_verification
    ADD CONSTRAINT pk_otp_verification PRIMARY KEY CLUSTERED (user_account_id, otp_seq_no);
GO

ALTER TABLE dbo.audit_log
    ADD CONSTRAINT pk_audit_log PRIMARY KEY CLUSTERED (audit_log_id);
GO
