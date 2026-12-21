-- =============================================================================
-- 01_seed_sample_data.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
--
-- Realistic, FK-consistent sample data for all 28 tables in Alexandria, Egypt.
-- Includes the reserved sentinel row citizen_id = 0 via SET IDENTITY_INSERT ON
-- (SQL Server blocks explicit inserts into IDENTITY columns unless enabled)
-- for anonymous/dispatched citizen reports (SRS BR-08).
--
-- Execution order note:
--   Recommended: run after 01_ddl and 02_constraints_indexes, and BEFORE
--   03_views_synonyms/04_triggers.sql so section 28's curated audit_log rows
--   are not duplicated by AFTER triggers. (Running in strict numerical order
--   01 -> 05 also succeeds without errors, but triggers will append extra
--   NULL-actor audit_log rows for seeded intake_load and service_request rows.)
--
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

SET NOCOUNT ON;
GO

-- =============================================================================
-- 1. dbo.role (6 application RBAC roles)
-- =============================================================================
INSERT INTO dbo.role (role_code, description)
VALUES
    (N'APP_ADMIN',      N'System administrator with full domain and user management access'),
    (N'APP_DISPATCHER', N'Operations dispatcher managing routes, schedules, trips, and tickets'),
    (N'APP_DRIVER',     N'Collection truck driver executing assigned routes and logging pickups'),
    (N'APP_INSPECTOR',  N'Recycling center inspector overseeing weighbridge intake and sorting batches'),
    (N'APP_ANALYST',    N'Environmental analyst with read-only KPI and reporting access'),
    (N'APP_CITIZEN',    N'Registered citizen submitting and tracking service requests');
GO

-- =============================================================================
-- 2. dbo.user_account (PBKDF2-HMAC-SHA256, 200k iters; demo password: DemoPass#2026)
-- =============================================================================
INSERT INTO dbo.user_account (username, email, password_hash, password_salt, role_id, is_active, failed_login_count, last_login_at)
VALUES
    (N'admin_kareem',   N'kareem.admin@alxwaste.gov.eg',     N'9f8430e6bc2b039911c9327084a3df4201f6b8eddacf03f624a980396f1fb244',   N'salt_adm_01', 1, 1, 0, '2026-12-19 08:15:00'),
    (N'disp_salma',     N'salma.dispatch@alxwaste.gov.eg',   N'1b39265842ab6f5fd9c3379a443dbb176e707a3e1a5c6d9e79dd86f79baf85b6',   N'salt_dsp_01', 2, 1, 0, '2026-12-19 07:45:00'),
    (N'drv_hassan',     N'hassan.driver@alxwaste.gov.eg',    N'b627049264422eb0e5bc179638169f5476114666904073e068738628c55a1c3e',   N'salt_drv_01', 3, 1, 0, '2026-12-19 06:00:00'),
    (N'drv_tarek',      N'tarek.driver@alxwaste.gov.eg',     N'41e39a9960eabe9404632976b798c0096cc01a1393963c3ea08fabbde15e8254',   N'salt_drv_02', 3, 1, 0, '2026-12-19 06:10:00'),
    (N'drv_mahmoud',    N'mahmoud.driver@alxwaste.gov.eg',   N'a4142440c3662108de6c5e8aa5a5d04d4f0112f9945f0f3c1c4114512c65c2f4',   N'salt_drv_03', 3, 1, 0, '2026-12-18 14:20:00'),
    (N'insp_nadia',     N'nadia.inspector@alxwaste.gov.eg',  N'f05bd135085107e5e7f0935918cb84dff5f0b5b0fea8b2c04bb60733579b4c73',   N'salt_ins_01', 4, 1, 0, '2026-12-19 09:00:00'),
    (N'insp_omar',      N'omar.inspector@alxwaste.gov.eg',   N'c9d158fda188e8f561ee4e8a9f8607cb9b9824b7175515612bfcd80ddc9baadc',   N'salt_ins_02', 4, 1, 0, '2026-12-19 09:05:00'),
    (N'anly_dina',      N'dina.analyst@alxwaste.gov.eg',     N'bc48e426cbfb8438a17e6c8159b64a2fd2ea6d2d3bbad6650f7e624a6d39c948',   N'salt_anl_01', 5, 1, 0, '2026-12-19 10:00:00'),
    (N'cit_youssef',    N'youssef.ali@example.com',          N'9daa1325663545c072e2454ca6ede79b7cf4db93f0a1241a5ec4fc620e24acc2',   N'salt_cit_01', 6, 1, 0, '2026-12-18 19:30:00'),
    (N'cit_mona',       N'mona.farid@example.com',           N'f3cee7a2b50e04372193bda0021fd28999e78861aeace0aa6752aee4dd85a7b1',   N'salt_cit_02', 6, 1, 1, '2026-12-19 11:15:00');
GO

-- =============================================================================
-- 3. dbo.waste_code (EU List-of-Waste 2000/532/EC & 2014/955/EU)
-- =============================================================================
INSERT INTO dbo.waste_code (code, description, is_hazardous)
VALUES
    (N'20 03 01',  N'Mixed municipal waste',                                  0),
    (N'20 01 01',  N'Paper, cardboard, and clean dry recyclables',            0),
    (N'20 01 08',  N'Biodegradable kitchen and canteen organic waste',        0),
    (N'20 03 07',  N'Bulky municipal waste (furniture and large items)',      0),
    (N'20 01 21*', N'Fluorescent tubes and mercury-containing hazardous waste', 1);
GO

-- =============================================================================
-- 4. dbo.zone (Alexandria municipal service zones)
-- =============================================================================
INSERT INTO dbo.zone (code, name, district, area_km2, population)
VALUES
    (N'ALX-DWN', N'Downtown Mansheya', N'Central',   6.40, 145000),
    (N'ALX-SMH', N'Smouha',            N'East',      9.80, 210000),
    (N'ALX-STN', N'Stanley',           N'East',      4.20,  98000),
    (N'ALX-MNT', N'Montaza',           N'Far East', 14.50, 260000);
GO

-- =============================================================================
-- 5. dbo.waste_stream (5 operational streams per SRS FR-01)
-- =============================================================================
INSERT INTO dbo.waste_stream (code, name, bulk_density_kg_m3, is_divertible, is_hazmat_required, waste_code_id)
VALUES
    (N'GEN',   N'General Municipal Waste',  320.00, 0, 0, 1),
    (N'REC',   N'Dry Recyclables',          110.00, 1, 0, 2),
    (N'ORG',   N'Organic Biowaste',         450.00, 1, 0, 3),
    (N'BULKY', N'Bulky Waste',              180.00, 0, 0, 4),
    (N'HAZ',   N'Household Hazardous',      260.00, 0, 1, 5);
GO

-- =============================================================================
-- 6. dbo.smart_bin (10 bins across zones & streams; includes co-located pair)
-- =============================================================================
INSERT INTO dbo.smart_bin
    (bin_code, zone_id, waste_stream_id, location_lat, location_lng,
     capacity_liters, empty_depth_cm, full_depth_cm, alert_threshold_pct,
     current_fill_pct, last_reading_at, status, installed_date)
VALUES
    -- Co-located station in Downtown (GEN + REC share exact GPS coordinates)
    (N'BIN-DWN-0001', 1, 1, 31.198500, 29.892600, 1100.00, 120.00, 10.00, 80.00, 45.00, '2026-12-19 16:00:00', N'ACTIVE',         '2025-03-10'),
    (N'BIN-DWN-0002', 1, 2, 31.198500, 29.892600, 1100.00, 120.00, 10.00, 80.00, 88.50, '2026-12-19 16:05:00', N'ALERT_FULL',     '2025-03-10'),
    (N'BIN-DWN-0003', 1, 2, 31.201200, 29.900100, 1100.00, 120.00, 10.00, 80.00, 96.20, '2026-12-19 16:10:00', N'OVERFLOWING',    '2025-03-12'),
    -- Smouha bins
    (N'BIN-SMH-0001', 2, 1, 31.215600, 29.942100, 1100.00, 125.00, 10.00, 80.00, 30.00, '2026-12-19 15:50:00', N'ACTIVE',         '2025-04-01'),
    (N'BIN-SMH-0002', 2, 2, 31.216000, 29.944000, 1100.00, 125.00, 10.00, 80.00, 72.00, '2026-12-19 15:55:00', N'ACTIVE',         '2025-04-01'),
    (N'BIN-SMH-0003', 2, 3, 31.217500, 29.946500,  660.00, 100.00,  8.00, 80.00, 52.00, '2026-12-19 15:40:00', N'ACTIVE',         '2025-04-15'),
    -- Stanley bins (one stale > 24h to test sp_flag_offline_bins)
    (N'BIN-STN-0001', 3, 2, 31.234500, 29.951200, 1100.00, 120.00, 10.00, 80.00, 61.00, '2026-12-17 09:00:00', N'ACTIVE',         '2025-05-20'),
    (N'BIN-STN-0002', 3, 1, 31.235100, 29.952800, 1100.00, 120.00, 10.00, 80.00, 15.00, '2026-12-19 14:30:00', N'MAINTENANCE',    '2025-05-20'),
    -- Montaza bins (including HAZ bin)
    (N'BIN-MNT-0001', 4, 3, 31.288200, 30.015400,  660.00, 100.00,  8.00, 80.00, 84.00, '2026-12-19 16:00:00', N'ALERT_FULL',     '2025-06-10'),
    (N'BIN-MNT-0002', 4, 5, 31.290100, 30.018900,  240.00,  90.00,  8.00, 75.00, 40.00, '2026-12-19 15:00:00', N'ACTIVE',         '2025-07-01');
GO

-- =============================================================================
-- 7. dbo.bin_sensor_reading (append-only telemetry)
-- =============================================================================
INSERT INTO dbo.bin_sensor_reading
    (bin_id, reading_at, measured_distance_cm, fill_pct, temperature_c, battery_pct, is_tilted, rssi_dbm)
VALUES
    (1, '2026-12-19 12:00:00', 76.00, 40.00, 24.50, 88.00, 0, -72),
    (1, '2026-12-19 16:00:00', 70.50, 45.00, 25.00, 87.50, 0, -71),
    (2, '2026-12-19 16:05:00', 22.65, 88.50, 26.20, 79.00, 0, -75),
    (3, '2026-12-19 16:10:00', 14.18, 96.20, 27.80, 64.00, 1, -80),
    (4, '2026-12-19 15:50:00', 90.50, 30.00, 23.10, 91.00, 0, -68),
    (5, '2026-12-19 15:55:00', 42.20, 72.00, 24.00, 83.00, 0, -70),
    (6, '2026-12-19 15:40:00', 52.16, 52.00, 29.40, 76.00, 0, -74),
    (7, '2026-12-17 09:00:00', 52.90, 61.00, 22.00, 42.00, 0, -85),
    (8, '2026-12-19 14:30:00', 103.50, 15.00, 61.50, 12.00, 0, -79),
    (9, '2026-12-19 16:00:00', 22.72, 84.00, 28.10, 68.00, 0, -76),
    (10, '2026-12-19 15:00:00', 57.20, 40.00, 23.50, 95.00, 0, -66);
GO

-- =============================================================================
-- 8. dbo.truck (5 fleet vehicles)
-- =============================================================================
INSERT INTO dbo.truck
    (plate_number, vin, truck_type, max_payload_kg, tare_weight_kg, compaction_ratio, has_sealed_body, status, last_tare_verified_at)
VALUES
    (N'س ر ف | 1482', '1HTMMAAM94H654321', N'COMPACTOR',       12000.00, 7800.00, 3.50, 1, N'ACTIVE',      '2026-11-15 09:00:00'),
    (N'س م ن | 5239', '1HTMMAAM94H654322', N'REAR_LOADER',     10000.00, 6900.00, 2.80, 0, N'ACTIVE',      '2026-11-20 09:00:00'),
    (N'أ ق ص | 3076', '1HTMMAAM94H654323', N'SPLIT_BODY',      11000.00, 7400.00, 2.50, 1, N'ACTIVE',      '2026-11-25 09:00:00'),
    (N'ج د ع | 8415', '1HTMMAAM94H654324', N'ENCLOSED_HAZMAT',  6000.00, 5200.00, 1.00, 1, N'ACTIVE',      '2026-12-01 09:00:00'),
    (N'ب و ل | 6923', NULL,                N'FLATBED',          8500.00, 5800.00, 1.00, 0, N'MAINTENANCE', '2026-10-10 09:00:00');
GO

-- =============================================================================
-- 9. dbo.truck_stream_compatibility
-- =============================================================================
INSERT INTO dbo.truck_stream_compatibility (truck_id, waste_stream_id)
VALUES
    (1, 1), (1, 2),
    (2, 1), (2, 3),
    (3, 2), (3, 3),
    (4, 5),
    (5, 4);
GO

-- =============================================================================
-- 10. dbo.recycling_center (3 facilities)
-- =============================================================================
INSERT INTO dbo.recycling_center (center_code, name, address, zone_id, center_type, daily_capacity_tons, max_contamination_pct)
VALUES
    (N'RC-ALX-01', N'Smouha Clean MRF',          N'14 Industrial Park Rd, Smouha',  2, N'MRF_CLEAN',   120.00, 10.00),
    (N'RC-ALX-02', N'Montaza Composting Plant',  N'Zone B East Highway, Montaza',   4, N'COMPOST',      80.00, 15.00),
    (N'RC-ALX-03', N'Central Transfer Station',  N'8 Port Ring Rd, Mansheya',       1, N'TRANSFER',    200.00, 25.00);
GO

-- =============================================================================
-- 11. dbo.employee (8 staff: 3 drivers, 2 inspectors, 1 dispatcher, 1 mechanic, 1 admin)
-- =============================================================================
INSERT INTO dbo.employee
    (employee_code, first_name, last_name, phone, email, role_discriminator, hire_date, salary_egp, user_account_id)
VALUES
    (N'EMP-0001', N'Kareem',  N'El-Sayed', N'01001234567', N'kareem.admin@alxwaste.gov.eg',    N'ADMIN',              '2022-01-15', 28000.00, 1),
    (N'EMP-0002', N'Salma',   N'Gamal',    N'01112345678', N'salma.dispatch@alxwaste.gov.eg',  N'DISPATCHER',         '2023-03-01', 16500.00, 2),
    (N'EMP-0003', N'Hassan',  N'Ibrahim',  N'01223456789', N'hassan.driver@alxwaste.gov.eg',   N'DRIVER',             '2021-06-10', 11500.00, 3),
    (N'EMP-0004', N'Tarek',   N'Mansour',  N'01098765432', N'tarek.driver@alxwaste.gov.eg',    N'DRIVER',             '2022-09-01', 12000.00, 4),
    (N'EMP-0005', N'Mahmoud', N'Nabil',    N'01551122334', N'mahmoud.driver@alxwaste.gov.eg',  N'DRIVER',             '2023-02-12', 13200.00, 5),
    (N'EMP-0006', N'Nadia',   N'Shaker',   N'01011223344', N'nadia.inspector@alxwaste.gov.eg', N'FACILITY_INSPECTOR', '2021-11-20', 15000.00, 6),
    (N'EMP-0007', N'Omar',    N'Fathy',    N'01200998877', N'omar.inspector@alxwaste.gov.eg',  N'FACILITY_INSPECTOR', '2023-05-05', 14800.00, 7),
    (N'EMP-0008', N'Yasser',  N'Kamel',    N'01144556677', NULL,                               N'MECHANIC',           '2020-08-18', 13500.00, NULL);
GO

-- =============================================================================
-- 12. dbo.driver (disjoint subtype of employee)
-- =============================================================================
INSERT INTO dbo.driver (employee_id, license_number, license_class, license_expiry_date, is_hazmat_certified, medical_cert_expiry_date)
VALUES
    (3, N'EGY-P1-440101', N'PROF_1', '2028-06-30', 0, '2027-06-30'),
    (4, N'EGY-P1-440102', N'PROF_1', '2027-12-31', 0, '2027-09-15'),
    (5, N'EGY-P1-440103', N'PROF_1', '2029-03-31', 1, '2027-12-31');
GO

-- =============================================================================
-- 13. dbo.facility_inspector (disjoint subtype of employee)
-- =============================================================================
INSERT INTO dbo.facility_inspector (employee_id, center_id, certification_code, cert_expiry_date)
VALUES
    (6, 1, N'CERT-MRF-2026-01', '2028-11-20'),
    (7, 2, N'CERT-CMP-2026-02', '2028-05-05');
GO

-- =============================================================================
-- 14. dbo.fuel_log (total_cost_egp is PERSISTED computed; omit from INSERT)
-- =============================================================================
INSERT INTO dbo.fuel_log (truck_id, driver_id, fueled_at, odometer_km, liters_dispensed, unit_price_egp, fuel_card_ref)
VALUES
    (1, 3, '2026-12-17 05:30:00', 84210, 120.50, 13.500, N'FC-ALX-101'),
    (2, 4, '2026-12-18 05:40:00', 61540,  95.00, 13.500, N'FC-ALX-102'),
    (3, 3, '2026-12-18 17:15:00', 48920, 110.25, 13.500, N'FC-ALX-103'),
    (4, 5, '2026-12-19 06:00:00', 22300,  65.00, 14.250, N'FC-ALX-104');
GO

-- =============================================================================
-- 15. dbo.vehicle_maintenance_order
-- =============================================================================
INSERT INTO dbo.vehicle_maintenance_order
    (truck_id, mechanic_id, maintenance_type, reported_at, started_at, completed_at, status, labor_cost_egp, parts_cost_egp, notes)
VALUES
    (5, 8, N'CORRECTIVE', '2026-12-16 10:00:00', '2026-12-17 08:30:00', NULL,                  N'IN_PROGRESS', 1800.00, 4200.00, N'Hydraulic lift cylinder seal replacement'),
    (1, 8, N'PM',         '2026-12-01 09:00:00', '2026-12-01 11:00:00', '2026-12-02 15:00:00', N'COMPLETED',    950.00, 1600.00, N'Scheduled 10,000 km oil and brake inspection');
GO

-- =============================================================================
-- 16. dbo.collection_route (1 route = 1 zone x 1 waste_stream)
-- =============================================================================
INSERT INTO dbo.collection_route (route_code, route_name, zone_id, waste_stream_id, estimated_distance_km, estimated_duration_min)
VALUES
    (N'R-DWN-REC', N'Downtown Recyclables Loop', 1, 2, 14.50,  95),
    (N'R-DWN-GEN', N'Downtown General Morning',  1, 1, 12.00,  80),
    (N'R-SMH-REC', N'Smouha Dry Recyclables',    2, 2, 18.20, 110),
    (N'R-SMH-ORG', N'Smouha Organic Market Run', 2, 3, 11.40,  75),
    (N'R-MNT-HAZ', N'Montaza Hazardous Pickup',  4, 5, 22.00, 120);
GO

-- =============================================================================
-- 17. dbo.route_bin_stop (all bins strictly match route zone_id & waste_stream_id)
-- =============================================================================
INSERT INTO dbo.route_bin_stop (route_id, bin_id, stop_sequence, estimated_service_min, arm_side)
VALUES
    (1, 2, 1, 6, 'R'),
    (1, 3, 2, 7, 'R'),
    (2, 1, 1, 5, 'R'),
    (3, 5, 1, 6, 'L'),
    (4, 6, 1, 6, 'R'),
    (5, 10, 1, 12, 'R');
GO

-- =============================================================================
-- 18. dbo.collection_schedule
-- =============================================================================
INSERT INTO dbo.collection_schedule (route_id, day_of_week, shift_start, shift_end, frequency, effective_from, effective_to)
VALUES
    (1, 2, '06:00:00', '10:00:00', N'WEEKLY',   '2026-01-01', NULL),
    (2, 1, '05:30:00', '09:30:00', N'WEEKLY',   '2026-01-01', NULL),
    (3, 4, '06:30:00', '11:00:00', N'WEEKLY',   '2026-01-01', NULL),
    (4, 6, '07:00:00', '10:30:00', N'BIWEEKLY', '2026-01-01', NULL),
    (5, 3, '08:00:00', '12:00:00', N'MONTHLY',  '2026-01-01', NULL);
GO

-- =============================================================================
-- 19. dbo.collection_trip (schedule_id NULL for ad-hoc recovery trip #4)
-- =============================================================================
INSERT INTO dbo.collection_trip
    (route_id, schedule_id, truck_id, driver_id, trip_date, started_at, completed_at, trip_status, total_collected_kg)
VALUES
    (1, 1,    1, 3, '2026-12-18', '2026-12-18 06:05:00', '2026-12-18 08:20:00', N'COMPLETED',   2850.00),
    (3, 3,    3, 4, '2026-12-18', '2026-12-18 06:40:00', '2026-12-18 09:10:00', N'COMPLETED',   1920.00),
    (4, 4,    2, 4, '2026-12-18', '2026-12-18 07:10:00', '2026-12-18 09:00:00', N'COMPLETED',   1400.00),
    (1, NULL, 1, 3, '2026-12-19', '2026-12-19 07:00:00', NULL,                  N'IN_PROGRESS', NULL),
    (5, 5,    4, 5, '2026-12-20', NULL,                  NULL,                  N'SCHEDULED',   NULL);
GO

-- =============================================================================
-- 20. dbo.trip_bin_pickup (exception_reason & proof_photo_url set on BLOCKED)
-- =============================================================================
INSERT INTO dbo.trip_bin_pickup
    (trip_id, bin_id, pickup_sequence, picked_at, pre_fill_pct, lifted_weight_kg, outcome, exception_reason, proof_photo_url)
VALUES
    (1, 2, 1, '2026-12-18 06:35:00', 86.00, 1450.00, N'COLLECTED', NULL, NULL),
    (1, 3, 2, '2026-12-18 07:15:00', 92.00, 1400.00, N'COLLECTED', NULL, NULL),
    (2, 5, 1, '2026-12-18 07:45:00', 78.00, 1920.00, N'COLLECTED', NULL, NULL),
    (3, 6, 1, '2026-12-18 08:10:00', 81.00, 1400.00, N'COLLECTED', NULL, NULL),
    (4, 2, 1, '2026-12-19 07:30:00', 88.50,    0.00, N'BLOCKED',   N'Double-parked delivery van blocking access', N'https://media.alxwaste.gov.eg/proof/trip4_bin2.jpg');
GO

-- =============================================================================
-- 21. dbo.processing_batch
-- =============================================================================
INSERT INTO dbo.processing_batch (center_id, inspector_id, batch_status, opened_at, completed_at)
VALUES
    (1, 6, N'COMPLETED', '2026-12-18 10:00:00', '2026-12-18 17:30:00'),
    (2, 7, N'SORTING',   '2026-12-18 11:00:00', NULL);
GO

-- =============================================================================
-- 22. dbo.intake_load (net_weight_kg & accepted_weight_kg are PERSISTED computed)
-- =============================================================================
INSERT INTO dbo.intake_load
    (trip_id, center_id, inspector_id, batch_id, gross_weight_kg, tare_weight_kg, rejected_weight_kg, contamination_pct, has_prohibitive_item, inspection_decision, weighed_at)
VALUES
    -- Trip 1: net = 2850, rej = 150, accepted = 2700 -> batch 1
    (1, 1, 6, 1,    10650.00, 7800.00,  150.00,  5.26, 0, N'PARTIAL_REJECT', '2026-12-18 09:00:00'),
    -- Trip 2: net = 1920, rej = 0, accepted = 1920 -> batch 1 (total accepted batch 1 = 4620 kg)
    (2, 1, 6, 1,     9320.00, 7400.00,    0.00,  3.10, 0, N'ACCEPTED',       '2026-12-18 09:45:00'),
    -- Trip 3: net = 1400, rej = 1400, accepted = 0, batch_id NULL (FULL_REJECT)
    (3, 2, 7, NULL,  8300.00, 6900.00, 1400.00, 32.00, 1, N'FULL_REJECT',    '2026-12-18 10:15:00');
GO

-- =============================================================================
-- 23. dbo.processed_material_output (sum for batch 1 = 4500 <= 4620 accepted kg)
-- =============================================================================
INSERT INTO dbo.processed_material_output
    (batch_id, output_line_no, material_grade, disposition_type, output_weight_kg, purity_pct, sale_price_egp)
VALUES
    (1, 1, N'PET_GRADE_A',      N'RECYCLED_SALE',    1850.00, 96.50, 27750.00),
    (1, 2, N'OCC_CARDBOARD',    N'RECYCLED_SALE',    2100.00, 94.00, 16800.00),
    (1, 3, N'LANDFILL_RESIDUE', N'LANDFILL_RESIDUE',  550.00, NULL,  NULL);
GO

-- =============================================================================
-- 24. dbo.citizen (sentinel citizen_id = 0 for anonymous/dispatched reports!)
-- =============================================================================
SET IDENTITY_INSERT dbo.citizen ON;
INSERT INTO dbo.citizen
    (citizen_id, first_name, last_name, phone, email, street, city, zone_id, user_account_id, registration_date)
VALUES
    (0, N'Anonymous', N'Citizen', NULL, NULL, NULL, N'Alexandria', 1, NULL, '2026-01-01');
SET IDENTITY_INSERT dbo.citizen OFF;
GO

INSERT INTO dbo.citizen
    (first_name, last_name, phone, email, street, city, zone_id, user_account_id, registration_date)
VALUES
    (N'Youssef', N'Ali',    N'01066778899', N'youssef.ali@example.com', N'22 Saad Zaghloul St', N'Alexandria', 1, 9,    '2026-02-10'),
    (N'Mona',    N'Farid',  N'01233445566', N'mona.farid@example.com',  N'5 Victor Emmanuel Sq', N'Alexandria', 2, 10,  '2026-03-14'),
    (N'Adel',    N'Sami',   N'01199887766', NULL,                       N'19 Stanley Bridge Rd', N'Alexandria', 3, NULL, '2026-05-02');
GO

-- =============================================================================
-- 25. dbo.service_request (sla_due_at & is_sla_met are PERSISTED computed)
-- =============================================================================
INSERT INTO dbo.service_request
    (request_code, citizen_id, zone_id, bin_id, category, priority, description, photo_url,
     submitted_at, assigned_employee_id, status, resolved_at, resolution_notes, duplicate_of_request_id, is_escalated, csat_score)
VALUES
    (N'SR-2026-000101', 1, 1, 3,    N'OVERFLOW',      N'P1_URGENT',   N'Recyclable bin near plaza is overflowing',         NULL, '2026-12-18 09:00:00', 2, N'RESOLVED',    '2026-12-18 12:15:00', N'Cleared via ad-hoc recovery dispatch', NULL, 0, 5),
    (N'SR-2026-000102', 0, 1, 3,    N'OVERFLOW',      N'P2_HIGH',     N'Anonymous hotline report for same overflowing bin', NULL, '2026-12-18 09:30:00', 2, N'CLOSED',      '2026-12-18 12:30:00', N'Linked to SR-2026-000101 and resolved', 1, 0, NULL),
    (N'SR-2026-000103', 2, 2, 5,    N'MISSED_PICKUP', N'P1_URGENT',   N'Scheduled pickup skipped on side street',          NULL, '2026-12-18 14:00:00', 2, N'OPEN',        NULL,                  NULL,                                     NULL, 0, NULL),
    (N'SR-2026-000104', 3, 3, 8,    N'DAMAGED_BIN',   N'P3_STANDARD', N'Sensor housing loose and lid cracked',             NULL, '2026-12-19 08:00:00', 8, N'IN_PROGRESS', NULL,                  NULL,                                     NULL, 0, NULL),
    (N'SR-2026-000105', 0, 4, NULL, N'ILLEGAL_DUMP',  N'P4_LOW',      N'Construction debris left near corner lot',         NULL, '2026-12-19 10:30:00', NULL, N'OPEN',     NULL,                  NULL,                                     NULL, 0, NULL);
GO

-- =============================================================================
-- 26. dbo.request_status_history
-- =============================================================================
INSERT INTO dbo.request_status_history (request_id, history_seq_no, status_from, status_to, changed_at, actor_user_id, note)
VALUES
    (1, 1, NULL,          N'OPEN',        '2026-12-18 09:00:00', 9, N'Submitted by citizen via portal'),
    (1, 2, N'OPEN',       N'ASSIGNED',    '2026-12-18 09:10:00', 2, N'Assigned to dispatcher Salma'),
    (1, 3, N'ASSIGNED',   N'RESOLVED',    '2026-12-18 12:15:00', 2, N'Cleared via ad-hoc recovery dispatch'),
    (2, 1, NULL,          N'OPEN',        '2026-12-18 09:30:00', 2, N'Logged from hotline as anonymous citizen'),
    (2, 2, N'OPEN',       N'CLOSED',      '2026-12-18 12:30:00', 2, N'Duplicate of SR-2026-000101'),
    (3, 1, NULL,          N'OPEN',        '2026-12-18 14:00:00', 10, N'Submitted by citizen'),
    (4, 1, NULL,          N'OPEN',        '2026-12-19 08:00:00', 2, N'Logged from field inspection'),
    (4, 2, N'OPEN',       N'IN_PROGRESS', '2026-12-19 09:30:00', 2, N'Mechanic dispatched for repair'),
    (5, 1, NULL,          N'OPEN',        '2026-12-19 10:30:00', 2, N'Anonymous illegal dump report');
GO

-- =============================================================================
-- 27. dbo.otp_verification (ephemeral 5-min hashed OTP challenges)
-- =============================================================================
INSERT INTO dbo.otp_verification (user_account_id, otp_seq_no, purpose, code_hash, expires_at, consumed_at, attempt_count, created_at)
VALUES
    (9,  1, N'LOGIN',          N'OTP_HASH_DEMO_123456_USED',    '2026-12-18 19:35:00', '2026-12-18 19:31:20', 1, '2026-12-18 19:30:00'),
    (10, 1, N'LOGIN',          N'OTP_HASH_DEMO_654321_EXPIRED', '2026-12-19 11:20:00', NULL,                  2, '2026-12-19 11:15:00'),
    (1,  1, N'PASSWORD_RESET', N'OTP_HASH_DEMO_987654_UNUSED',  '2026-12-19 20:30:00', NULL,                  0, '2026-12-19 20:25:00');
GO

-- =============================================================================
-- 28. dbo.audit_log (append-only audit trail)
-- =============================================================================
INSERT INTO dbo.audit_log (user_account_id, table_name, record_pk, action, before_json, after_json, logged_at)
VALUES
    (6,    N'intake_load',     N'1', N'INSERT', NULL, N'{"inspection_decision":"PARTIAL_REJECT","rejected_weight_kg":150.00}', '2026-12-18 09:00:05'),
    (7,    N'intake_load',     N'3', N'INSERT', NULL, N'{"inspection_decision":"FULL_REJECT","rejected_weight_kg":1400.00}',   '2026-12-18 10:15:05'),
    (2,    N'service_request', N'1', N'UPDATE', N'{"status":"ASSIGNED"}', N'{"status":"RESOLVED"}',                            '2026-12-18 12:15:05'),
    (NULL, N'smart_bin',       N'8', N'UPDATE', N'{"status":"ACTIVE"}',   N'{"status":"MAINTENANCE"}',                         '2026-12-19 14:30:05');
GO
