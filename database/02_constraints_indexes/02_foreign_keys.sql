-- =============================================================================
-- 02_foreign_keys.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Adds all 45 Foreign Key constraints (fk_<child>_<parent>) with explicit
-- referential actions per SRS BR-07.
--
-- T-SQL notes (for developers coming from MySQL):
--   - SQL Server has no RESTRICT keyword; ON DELETE NO ACTION is the equivalent
--     enforcement (blocks parent deletion if dependent rows exist).
--   - SQL Server strictly rejects multiple or cyclic ON DELETE CASCADE paths
--     between two tables. Keeping historical/log tables on NO ACTION protects
--     immutable history and guarantees a cycle-free cascade graph.
--
-- Cascade-path audit:
--   - ON DELETE CASCADE (7 FKs): truck_stream_compatibility (2), driver (1),
--     facility_inspector (1), route_bin_stop (2), otp_verification (1).
--   - ON DELETE SET NULL (1 FK): service_request.bin_id (optional bin reference).
--   - ON DELETE NO ACTION (37 FKs): all history/weak logs, self-ref, & parents.
--   - ON UPDATE NO ACTION on all 45 FKs.
--   -> Zero multiple cascade paths and zero cyclic cascade paths in SQL Server.
--
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- =============================================================================
-- M1: Geography & Smart Bins (4 FKs)
-- =============================================================================

ALTER TABLE dbo.waste_stream
    ADD CONSTRAINT fk_waste_stream_waste_code
        FOREIGN KEY (waste_code_id) REFERENCES dbo.waste_code (waste_code_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.smart_bin
    ADD CONSTRAINT fk_smart_bin_zone
        FOREIGN KEY (zone_id) REFERENCES dbo.zone (zone_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_smart_bin_waste_stream
        FOREIGN KEY (waste_stream_id) REFERENCES dbo.waste_stream (waste_stream_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.bin_sensor_reading
    ADD CONSTRAINT fk_bin_sensor_reading_smart_bin
        FOREIGN KEY (bin_id) REFERENCES dbo.smart_bin (bin_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

-- =============================================================================
-- M2: Fleet & Workforce (10 FKs)
-- =============================================================================

ALTER TABLE dbo.truck_stream_compatibility
    ADD CONSTRAINT fk_truck_stream_compat_truck
        FOREIGN KEY (truck_id) REFERENCES dbo.truck (truck_id)
        ON DELETE CASCADE ON UPDATE NO ACTION,
        CONSTRAINT fk_truck_stream_compat_waste_stream
        FOREIGN KEY (waste_stream_id) REFERENCES dbo.waste_stream (waste_stream_id)
        ON DELETE CASCADE ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.employee
    ADD CONSTRAINT fk_employee_user_account
        FOREIGN KEY (user_account_id) REFERENCES dbo.user_account (user_account_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.driver
    ADD CONSTRAINT fk_driver_employee
        FOREIGN KEY (employee_id) REFERENCES dbo.employee (employee_id)
        ON DELETE CASCADE ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.facility_inspector
    ADD CONSTRAINT fk_facility_inspector_employee
        FOREIGN KEY (employee_id) REFERENCES dbo.employee (employee_id)
        ON DELETE CASCADE ON UPDATE NO ACTION,
        CONSTRAINT fk_facility_inspector_recycling_center
        FOREIGN KEY (center_id) REFERENCES dbo.recycling_center (center_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.fuel_log
    ADD CONSTRAINT fk_fuel_log_truck
        FOREIGN KEY (truck_id) REFERENCES dbo.truck (truck_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_fuel_log_driver
        FOREIGN KEY (driver_id) REFERENCES dbo.driver (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.vehicle_maintenance_order
    ADD CONSTRAINT fk_vehicle_maint_order_truck
        FOREIGN KEY (truck_id) REFERENCES dbo.truck (truck_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_vehicle_maint_order_mechanic
        FOREIGN KEY (mechanic_id) REFERENCES dbo.employee (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

-- =============================================================================
-- M3: Scheduling, Routes & Collection (11 FKs)
-- =============================================================================

ALTER TABLE dbo.collection_route
    ADD CONSTRAINT fk_collection_route_zone
        FOREIGN KEY (zone_id) REFERENCES dbo.zone (zone_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_collection_route_waste_stream
        FOREIGN KEY (waste_stream_id) REFERENCES dbo.waste_stream (waste_stream_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.route_bin_stop
    ADD CONSTRAINT fk_route_bin_stop_collection_route
        FOREIGN KEY (route_id) REFERENCES dbo.collection_route (route_id)
        ON DELETE CASCADE ON UPDATE NO ACTION,
        CONSTRAINT fk_route_bin_stop_smart_bin
        FOREIGN KEY (bin_id) REFERENCES dbo.smart_bin (bin_id)
        ON DELETE CASCADE ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.collection_schedule
    ADD CONSTRAINT fk_collection_schedule_collection_route
        FOREIGN KEY (route_id) REFERENCES dbo.collection_route (route_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.collection_trip
    ADD CONSTRAINT fk_collection_trip_collection_route
        FOREIGN KEY (route_id) REFERENCES dbo.collection_route (route_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_collection_trip_collection_schedule
        FOREIGN KEY (schedule_id) REFERENCES dbo.collection_schedule (schedule_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_collection_trip_truck
        FOREIGN KEY (truck_id) REFERENCES dbo.truck (truck_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_collection_trip_driver
        FOREIGN KEY (driver_id) REFERENCES dbo.driver (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.trip_bin_pickup
    ADD CONSTRAINT fk_trip_bin_pickup_collection_trip
        FOREIGN KEY (trip_id) REFERENCES dbo.collection_trip (trip_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_trip_bin_pickup_smart_bin
        FOREIGN KEY (bin_id) REFERENCES dbo.smart_bin (bin_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

-- =============================================================================
-- M4: Recycling Operations (8 FKs)
-- =============================================================================

ALTER TABLE dbo.recycling_center
    ADD CONSTRAINT fk_recycling_center_zone
        FOREIGN KEY (zone_id) REFERENCES dbo.zone (zone_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.intake_load
    ADD CONSTRAINT fk_intake_load_collection_trip
        FOREIGN KEY (trip_id) REFERENCES dbo.collection_trip (trip_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_intake_load_recycling_center
        FOREIGN KEY (center_id) REFERENCES dbo.recycling_center (center_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_intake_load_facility_inspector
        FOREIGN KEY (inspector_id) REFERENCES dbo.facility_inspector (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_intake_load_processing_batch
        FOREIGN KEY (batch_id) REFERENCES dbo.processing_batch (batch_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.processing_batch
    ADD CONSTRAINT fk_processing_batch_recycling_center
        FOREIGN KEY (center_id) REFERENCES dbo.recycling_center (center_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_processing_batch_facility_inspector
        FOREIGN KEY (inspector_id) REFERENCES dbo.facility_inspector (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.processed_material_output
    ADD CONSTRAINT fk_processed_material_output_batch
        FOREIGN KEY (batch_id) REFERENCES dbo.processing_batch (batch_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

-- =============================================================================
-- M5: Citizens & Service Requests (9 FKs)
-- =============================================================================

ALTER TABLE dbo.citizen
    ADD CONSTRAINT fk_citizen_zone
        FOREIGN KEY (zone_id) REFERENCES dbo.zone (zone_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_citizen_user_account
        FOREIGN KEY (user_account_id) REFERENCES dbo.user_account (user_account_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.service_request
    ADD CONSTRAINT fk_service_request_citizen
        FOREIGN KEY (citizen_id) REFERENCES dbo.citizen (citizen_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_service_request_zone
        FOREIGN KEY (zone_id) REFERENCES dbo.zone (zone_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_service_request_smart_bin
        FOREIGN KEY (bin_id) REFERENCES dbo.smart_bin (bin_id)
        ON DELETE SET NULL ON UPDATE NO ACTION,
        CONSTRAINT fk_service_request_assigned_employee
        FOREIGN KEY (assigned_employee_id) REFERENCES dbo.employee (employee_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_service_request_duplicate_of
        FOREIGN KEY (duplicate_of_request_id) REFERENCES dbo.service_request (request_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.request_status_history
    ADD CONSTRAINT fk_request_status_history_request
        FOREIGN KEY (request_id) REFERENCES dbo.service_request (request_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION,
        CONSTRAINT fk_request_status_history_actor_user
        FOREIGN KEY (actor_user_id) REFERENCES dbo.user_account (user_account_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

-- =============================================================================
-- M6: Auth, OTP, Audit & Security (3 FKs)
-- =============================================================================

ALTER TABLE dbo.user_account
    ADD CONSTRAINT fk_user_account_role
        FOREIGN KEY (role_id) REFERENCES dbo.role (role_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.otp_verification
    ADD CONSTRAINT fk_otp_verification_user_account
        FOREIGN KEY (user_account_id) REFERENCES dbo.user_account (user_account_id)
        ON DELETE CASCADE ON UPDATE NO ACTION;
GO

ALTER TABLE dbo.audit_log
    ADD CONSTRAINT fk_audit_log_user_account
        FOREIGN KEY (user_account_id) REFERENCES dbo.user_account (user_account_id)
        ON DELETE NO ACTION ON UPDATE NO ACTION;
GO
