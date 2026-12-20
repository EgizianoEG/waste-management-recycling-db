-- =============================================================================
-- 03_check_constraints.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Adds all domain, enumeration, numeric range, and date-order CHECK constraints
-- (per SRS BR-02: simple enumerations use CHECK constraints rather than trivial
-- lookup tables).
--
-- Naming prefix legend (ck_ = CHECK constraint):
--   Most constraints use ck_<table>_<rule>. A few long table names use short
--   prefixes: ck_wo_ (vehicle_maintenance_order / work order), ck_sched_
--   (collection_schedule), ck_pmo_ (processed_material_output), and ck_sr_
--   (service_request).
--
-- T-SQL note: N'...' denotes Unicode NVARCHAR string literals.
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- =============================================================================
-- M1: Geography & Smart Bins
-- =============================================================================

ALTER TABLE dbo.zone
    ADD CONSTRAINT ck_zone_area_positive
            CHECK (area_km2 IS NULL OR area_km2 > 0),
        CONSTRAINT ck_zone_pop_nonneg
            CHECK (population IS NULL OR population >= 0);
GO

ALTER TABLE dbo.waste_stream
    ADD CONSTRAINT ck_waste_stream_code
            CHECK (code IN (N'GEN', N'REC', N'ORG', N'BULKY', N'HAZ')),
        CONSTRAINT ck_waste_stream_density_positive
            CHECK (bulk_density_kg_m3 IS NULL OR bulk_density_kg_m3 > 0);
GO

-- Ultrasonic sensor sits in the lid: >= 3 cm blind zone; empty depth > full depth
ALTER TABLE dbo.smart_bin
    ADD CONSTRAINT ck_smart_bin_lat
            CHECK (location_lat BETWEEN -90.000000 AND 90.000000),
        CONSTRAINT ck_smart_bin_lng
            CHECK (location_lng BETWEEN -180.000000 AND 180.000000),
        CONSTRAINT ck_smart_bin_capacity_positive
            CHECK (capacity_liters > 0),
        CONSTRAINT ck_smart_bin_depth
            CHECK (full_depth_cm >= 3.00 AND empty_depth_cm > full_depth_cm),
        CONSTRAINT ck_smart_bin_alert_threshold_pct
            CHECK (alert_threshold_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_smart_bin_current_fill_pct
            CHECK (current_fill_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_smart_bin_status
            CHECK (status IN (N'ACTIVE', N'ALERT_FULL', N'OVERFLOWING', N'MAINTENANCE', N'SENSOR_OFFLINE', N'RETIRED'));
GO

ALTER TABLE dbo.bin_sensor_reading
    ADD CONSTRAINT ck_bin_sensor_reading_distance_nonneg
            CHECK (measured_distance_cm >= 0),
        CONSTRAINT ck_bin_sensor_reading_fill_pct
            CHECK (fill_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_bin_sensor_reading_battery_pct
            CHECK (battery_pct IS NULL OR battery_pct BETWEEN 0.00 AND 100.00);
GO

-- =============================================================================
-- M2: Fleet & Workforce
-- =============================================================================

ALTER TABLE dbo.truck
    ADD CONSTRAINT ck_truck_type
            CHECK (truck_type IN (N'COMPACTOR', N'FLATBED', N'REAR_LOADER', N'SIDE_LOADER', N'FRONT_LOADER', N'SPLIT_BODY', N'ROLL_OFF', N'ENCLOSED_HAZMAT')),
        CONSTRAINT ck_truck_max_payload_positive
            CHECK (max_payload_kg > 0),
        CONSTRAINT ck_truck_tare_weight_positive
            CHECK (tare_weight_kg > 0),
        CONSTRAINT ck_truck_compaction_ratio
            CHECK (compaction_ratio IS NULL OR compaction_ratio >= 1.00),
        CONSTRAINT ck_truck_status
            CHECK (status IN (N'ACTIVE', N'IN_SERVICE', N'MAINTENANCE', N'RETIRED'));
GO

ALTER TABLE dbo.employee
    ADD CONSTRAINT ck_employee_role_discriminator
            CHECK (role_discriminator IN (N'DRIVER', N'FACILITY_INSPECTOR', N'DISPATCHER', N'MECHANIC', N'ADMIN')),
        CONSTRAINT ck_employee_salary_positive
            CHECK (salary_egp IS NULL OR salary_egp > 0);
GO

-- Egyptian commercial driver license tiers: PROF_1 (Class 1) .. PROF_3 (Class 3)
ALTER TABLE dbo.driver
    ADD CONSTRAINT ck_driver_license_class
            CHECK (license_class IN (N'PROF_1', N'PROF_2', N'PROF_3'));
GO

ALTER TABLE dbo.fuel_log
    ADD CONSTRAINT ck_fuel_log_odometer_nonneg
            CHECK (odometer_km >= 0),
        CONSTRAINT ck_fuel_log_liters_positive
            CHECK (liters_dispensed > 0),
        CONSTRAINT ck_fuel_log_unit_price_positive
            CHECK (unit_price_egp > 0);
GO

ALTER TABLE dbo.vehicle_maintenance_order
    ADD CONSTRAINT ck_wo_type
            CHECK (maintenance_type IN (N'PM', N'CORRECTIVE', N'INSPECTION')),
        CONSTRAINT ck_wo_status
            CHECK (status IN (N'OPEN', N'IN_PROGRESS', N'PARTS_PENDING', N'COMPLETED', N'CANCELLED')),
        CONSTRAINT ck_wo_dates
            CHECK (
                (started_at IS NULL OR started_at >= reported_at)
                AND (completed_at IS NULL OR (started_at IS NOT NULL AND completed_at >= started_at))
            ),
        CONSTRAINT ck_wo_labor_cost_nonneg
            CHECK (labor_cost_egp IS NULL OR labor_cost_egp >= 0),
        CONSTRAINT ck_wo_parts_cost_nonneg
            CHECK (parts_cost_egp IS NULL OR parts_cost_egp >= 0);
GO

-- =============================================================================
-- M3: Scheduling, Routes & Collection
-- =============================================================================

ALTER TABLE dbo.collection_route
    ADD CONSTRAINT ck_collection_route_distance_positive
            CHECK (estimated_distance_km IS NULL OR estimated_distance_km > 0),
        CONSTRAINT ck_collection_route_duration_positive
            CHECK (estimated_duration_min IS NULL OR estimated_duration_min > 0);
GO

-- arm_side: 'L' (Left) or 'R' (Right) curb side for side-loader collection arms
ALTER TABLE dbo.route_bin_stop
    ADD CONSTRAINT ck_route_bin_stop_seq_positive
            CHECK (stop_sequence > 0),
        CONSTRAINT ck_route_bin_stop_service_min_positive
            CHECK (estimated_service_min IS NULL OR estimated_service_min > 0),
        CONSTRAINT ck_route_bin_stop_arm_side
            CHECK (arm_side IN ('L', 'R'));
GO

-- day_of_week: 1..7 (ISO-style day numbering); shift_end must follow shift_start
ALTER TABLE dbo.collection_schedule
    ADD CONSTRAINT ck_sched_day_of_week
            CHECK (day_of_week BETWEEN 1 AND 7),
        CONSTRAINT ck_sched_shift
            CHECK (shift_end > shift_start),
        CONSTRAINT ck_sched_frequency
            CHECK (frequency IN (N'WEEKLY', N'BIWEEKLY', N'MONTHLY')),
        CONSTRAINT ck_sched_range
            CHECK (effective_to IS NULL OR effective_to >= effective_from);
GO

ALTER TABLE dbo.collection_trip
    ADD CONSTRAINT ck_trip_dates
            CHECK (completed_at IS NULL OR (started_at IS NOT NULL AND completed_at >= started_at)),
        CONSTRAINT ck_trip_status
            CHECK (trip_status IN (N'SCHEDULED', N'IN_PROGRESS', N'COMPLETED', N'ABORTED', N'DISRUPTED')),
        CONSTRAINT ck_trip_total_collected_nonneg
            CHECK (total_collected_kg IS NULL OR total_collected_kg >= 0);
GO

-- Exception outcomes (BLOCKED, NOT_OUT, MISSED) require non-empty reason + proof photo
ALTER TABLE dbo.trip_bin_pickup
    ADD CONSTRAINT ck_trip_bin_pickup_seq_positive
            CHECK (pickup_sequence > 0),
        CONSTRAINT ck_trip_bin_pickup_pre_fill_pct
            CHECK (pre_fill_pct IS NULL OR pre_fill_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_trip_bin_pickup_lifted_weight_nonneg
            CHECK (lifted_weight_kg IS NULL OR lifted_weight_kg >= 0),
        CONSTRAINT ck_trip_bin_pickup_outcome
            CHECK (outcome IN (N'COLLECTED', N'SKIPPED_LOW_FILL', N'BLOCKED', N'NOT_OUT', N'MISSED')),
        CONSTRAINT ck_trip_bin_pickup_exception_proof
            CHECK (
                outcome NOT IN (N'BLOCKED', N'NOT_OUT', N'MISSED')
                OR (
                    exception_reason IS NOT NULL
                    AND LEN(LTRIM(RTRIM(exception_reason))) > 0
                    AND proof_photo_url IS NOT NULL
                    AND LEN(LTRIM(RTRIM(proof_photo_url))) > 0
                )
            );
GO

-- =============================================================================
-- M4: Recycling Operations
-- =============================================================================

ALTER TABLE dbo.recycling_center
    ADD CONSTRAINT ck_recycling_center_type
            CHECK (center_type IN (N'MRF_CLEAN', N'MRF_SINGLE_STREAM', N'COMPOST', N'TRANSFER')),
        CONSTRAINT ck_recycling_center_daily_capacity_positive
            CHECK (daily_capacity_tons IS NULL OR daily_capacity_tons > 0),
        CONSTRAINT ck_recycling_center_max_contam_pct
            CHECK (max_contamination_pct BETWEEN 0.00 AND 100.00);
GO

-- Weighbridge mass-balance guards (SRS FR-15): gross > tare >= 0; 0 <= rejected <= net
ALTER TABLE dbo.intake_load
    ADD CONSTRAINT ck_intake_gross_positive
            CHECK (gross_weight_kg > 0),
        CONSTRAINT ck_intake_tare_nonneg
            CHECK (tare_weight_kg >= 0),
        CONSTRAINT ck_intake_gross_gt_tare
            CHECK (gross_weight_kg > tare_weight_kg),
        CONSTRAINT ck_intake_rej_range
            CHECK (rejected_weight_kg >= 0 AND rejected_weight_kg <= (gross_weight_kg - tare_weight_kg)),
        CONSTRAINT ck_intake_contam_pct
            CHECK (contamination_pct IS NULL OR contamination_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_intake_decision
            CHECK (inspection_decision IN (N'ACCEPTED', N'PARTIAL_REJECT', N'FULL_REJECT'));
GO

ALTER TABLE dbo.processing_batch
    ADD CONSTRAINT ck_batch_status
            CHECK (batch_status IN (N'OPEN', N'SORTING', N'COMPLETED')),
        CONSTRAINT ck_batch_dates
            CHECK (completed_at IS NULL OR completed_at > opened_at);
GO

ALTER TABLE dbo.processed_material_output
    ADD CONSTRAINT ck_pmo_line_no_positive
            CHECK (output_line_no > 0),
        CONSTRAINT ck_pmo_disposition_type
            CHECK (disposition_type IN (N'RECYCLED_SALE', N'COMPOSTING', N'LANDFILL_RESIDUE')),
        CONSTRAINT ck_pmo_output_weight_positive
            CHECK (output_weight_kg > 0),
        CONSTRAINT ck_pmo_purity_pct
            CHECK (purity_pct IS NULL OR purity_pct BETWEEN 0.00 AND 100.00),
        CONSTRAINT ck_pmo_sale_price_nonneg
            CHECK (sale_price_egp IS NULL OR sale_price_egp >= 0);
GO

-- =============================================================================
-- M5: Citizens & Service Requests
-- =============================================================================

-- SRS FR-18/FR-19/FR-20: valid categories/priorities/statuses; no self-duplicate link; CSAT 1..5
ALTER TABLE dbo.service_request
    ADD CONSTRAINT ck_sr_category
            CHECK (category IN (N'MISSED_PICKUP', N'OVERFLOW', N'DAMAGED_BIN', N'ILLEGAL_DUMP', N'BULKY_PICKUP', N'OTHER')),
        CONSTRAINT ck_sr_priority
            CHECK (priority IN (N'P1_URGENT', N'P2_HIGH', N'P3_STANDARD', N'P4_LOW')),
        CONSTRAINT ck_sr_status
            CHECK (status IN (N'OPEN', N'ASSIGNED', N'IN_PROGRESS', N'ON_HOLD', N'RESOLVED', N'CLOSED', N'CANCELLED')),
        CONSTRAINT ck_sr_resolved_after_submitted
            CHECK (resolved_at IS NULL OR resolved_at >= submitted_at),
        CONSTRAINT ck_sr_not_self_duplicate
            CHECK (duplicate_of_request_id IS NULL OR duplicate_of_request_id <> request_id),
        CONSTRAINT ck_sr_csat_score
            CHECK (csat_score IS NULL OR csat_score BETWEEN 1 AND 5);
GO

-- =============================================================================
-- M6: Auth, OTP, Audit & Security
-- =============================================================================

ALTER TABLE dbo.otp_verification
    ADD CONSTRAINT ck_otp_seq_no_positive
            CHECK (otp_seq_no > 0),
        CONSTRAINT ck_otp_purpose
            CHECK (purpose IN (N'LOGIN', N'PASSWORD_RESET', N'REGISTRATION')),
        CONSTRAINT ck_otp_expires_after_created
            CHECK (expires_at > created_at);
GO

ALTER TABLE dbo.audit_log
    ADD CONSTRAINT ck_audit_log_action
            CHECK (action IN (N'INSERT', N'UPDATE', N'DELETE', N'SOFT_DELETE'));
GO
