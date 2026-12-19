-- =============================================================================
-- 02_create_tables.sql
-- Waste Management & Recycling System (CNC314, Fall 2026)
-- Creates all 28 base tables in dbo with defaults, soft-delete columns,
-- PERSISTED computed columns, and Dynamic Data Masking (DDM).
-- Constraints (PK, FK, UQ, CHECK) and indexes live in 02_constraints_indexes/.
-- Note: Do NOT include USE <database_name>; statements (Azure SQL portability).
-- =============================================================================

-- =============================================================================
-- M1: Geography & Smart Bins (5 tables)
-- =============================================================================

-- 1. waste_code (Regulatory List-of-Waste classification)
CREATE TABLE dbo.waste_code
(
    waste_code_id   INT             IDENTITY(1, 1)  NOT NULL,
    code            NVARCHAR(10)                    NOT NULL,
    description     NVARCHAR(200)                   NOT NULL,
    is_hazardous    BIT                             NOT NULL
        CONSTRAINT df_waste_code_is_hazardous DEFAULT (0),
    created_at      DATETIME2(0)                    NOT NULL
        CONSTRAINT df_waste_code_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at      DATETIME2(0)                    NULL
);
GO

-- 2. zone (Municipal service zone)
CREATE TABLE dbo.zone
(
    zone_id         INT             IDENTITY(1, 1)  NOT NULL,
    code            NVARCHAR(10)                    NOT NULL,
    name            NVARCHAR(100)                   NOT NULL,
    district        NVARCHAR(100)                   NOT NULL,
    area_km2        DECIMAL(8, 2)                   NULL,
    population      INT                             NULL,
    created_at      DATETIME2(0)                    NOT NULL
        CONSTRAINT df_zone_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at      DATETIME2(0)                    NULL
);
GO

-- 3. waste_stream (Operational waste category)
CREATE TABLE dbo.waste_stream
(
    waste_stream_id     INT             IDENTITY(1, 1)  NOT NULL,
    code                NVARCHAR(10)                    NOT NULL,
    name                NVARCHAR(50)                    NOT NULL,
    bulk_density_kg_m3  DECIMAL(7, 2)                   NULL,
    is_divertible       BIT                             NOT NULL
        CONSTRAINT df_waste_stream_is_divertible DEFAULT (1),
    is_hazmat_required  BIT                             NOT NULL
        CONSTRAINT df_waste_stream_is_hazmat_required DEFAULT (0),
    waste_code_id       INT                             NOT NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_waste_stream_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at          DATETIME2(0)                    NULL
);
GO

-- 4. smart_bin (Physical container)
CREATE TABLE dbo.smart_bin
(
    bin_id              INT             IDENTITY(1, 1)  NOT NULL,
    bin_code            NVARCHAR(20)                    NOT NULL,
    zone_id             INT                             NOT NULL,
    waste_stream_id     INT                             NOT NULL,
    location_lat        DECIMAL(9, 6)                   NOT NULL,
    location_lng        DECIMAL(9, 6)                   NOT NULL,
    capacity_liters     DECIMAL(10, 2)                  NOT NULL,
    empty_depth_cm      DECIMAL(5, 2)                   NOT NULL,
    full_depth_cm       DECIMAL(5, 2)                   NOT NULL,
    alert_threshold_pct DECIMAL(5, 2)                   NOT NULL
        CONSTRAINT df_smart_bin_alert_threshold_pct DEFAULT (80.00),
    current_fill_pct    DECIMAL(5, 2)                   NOT NULL
        CONSTRAINT df_smart_bin_current_fill_pct DEFAULT (0.00),
    last_reading_at     DATETIME2(0)                    NULL,
    status              NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_smart_bin_status DEFAULT (N'ACTIVE'),
    installed_date      DATE                            NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_smart_bin_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at          DATETIME2(0)                    NULL
);
GO

-- 5. bin_sensor_reading (Weak entity, append-only telemetry)
CREATE TABLE dbo.bin_sensor_reading
(
    bin_id                  INT             NOT NULL,
    reading_at              DATETIME2(0)    NOT NULL,
    measured_distance_cm    DECIMAL(5, 2)   NOT NULL,
    fill_pct                DECIMAL(5, 2)   NOT NULL,
    temperature_c           DECIMAL(5, 2)   NULL,
    battery_pct             DECIMAL(5, 2)   NULL,
    is_tilted               BIT             NOT NULL
        CONSTRAINT df_bin_sensor_reading_is_tilted DEFAULT (0),
    rssi_dbm                SMALLINT        NULL,
    received_at             DATETIME2(0)    NOT NULL
        CONSTRAINT df_bin_sensor_reading_received_at DEFAULT (SYSUTCDATETIME())
);
GO

-- =============================================================================
-- M2: Fleet & Workforce (7 tables)
-- =============================================================================

-- 6. truck
CREATE TABLE dbo.truck
(
    truck_id                INT             IDENTITY(1, 1)  NOT NULL,
    plate_number            NVARCHAR(15)                    NOT NULL,
    vin                     CHAR(17)                        NULL,
    truck_type              NVARCHAR(30)                    NOT NULL,
    max_payload_kg          DECIMAL(10, 2)                  NOT NULL,
    tare_weight_kg          DECIMAL(10, 2)                  NOT NULL,
    compaction_ratio        DECIMAL(4, 2)                   NULL,
    has_sealed_body         BIT                             NOT NULL
        CONSTRAINT df_truck_has_sealed_body DEFAULT (0),
    status                  NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_truck_status DEFAULT (N'ACTIVE'),
    last_tare_verified_at   DATETIME2(0)                    NULL,
    created_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_truck_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at              DATETIME2(0)                    NULL
);
GO

-- 7. truck_stream_compatibility (Associative M:N)
CREATE TABLE dbo.truck_stream_compatibility
(
    truck_id        INT             NOT NULL,
    waste_stream_id INT             NOT NULL,
    created_at      DATETIME2(0)    NOT NULL
        CONSTRAINT df_truck_stream_compat_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 8. employee (Supertype; DDM on phone, email, salary_egp)
CREATE TABLE dbo.employee
(
    employee_id         INT             IDENTITY(1, 1)  NOT NULL,
    employee_code       NVARCHAR(20)                    NOT NULL,
    first_name          NVARCHAR(50)                    NOT NULL,
    last_name           NVARCHAR(50)                    NOT NULL,
    phone               NVARCHAR(20)    MASKED WITH (FUNCTION = 'partial(2,"XXXXXX",2)') NULL,
    email               NVARCHAR(100)   MASKED WITH (FUNCTION = 'email()') NULL,
    role_discriminator  NVARCHAR(20)                    NOT NULL,
    hire_date           DATE                            NOT NULL,
    salary_egp          DECIMAL(10, 2)  MASKED WITH (FUNCTION = 'default()') NULL,
    user_account_id     INT                             NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_employee_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at          DATETIME2(0)                    NULL
);
GO

-- 9. driver (Disjoint subtype of employee)
CREATE TABLE dbo.driver
(
    employee_id                 INT             NOT NULL,
    license_number              NVARCHAR(30)    NOT NULL,
    license_class               NVARCHAR(20)    NOT NULL,
    license_expiry_date         DATE            NOT NULL,
    is_hazmat_certified         BIT             NOT NULL
        CONSTRAINT df_driver_is_hazmat_certified DEFAULT (0),
    medical_cert_expiry_date    DATE            NULL
);
GO

-- 10. facility_inspector (Disjoint subtype of employee)
CREATE TABLE dbo.facility_inspector
(
    employee_id         INT             NOT NULL,
    center_id           INT             NOT NULL,
    certification_code  NVARCHAR(30)    NOT NULL,
    cert_expiry_date    DATE            NOT NULL
);
GO

-- 11. fuel_log (Fuel transactions with PERSISTED computed total_cost_egp)
CREATE TABLE dbo.fuel_log
(
    fuel_log_id         INT             IDENTITY(1, 1)  NOT NULL,
    truck_id            INT                             NOT NULL,
    driver_id           INT                             NOT NULL,
    fueled_at           DATETIME2(0)                    NOT NULL,
    odometer_km         INT                             NOT NULL,
    liters_dispensed    DECIMAL(8, 2)                   NOT NULL,
    unit_price_egp      DECIMAL(8, 3)                   NOT NULL,
    total_cost_egp      AS CAST(liters_dispensed * unit_price_egp AS DECIMAL(12, 2)) PERSISTED NOT NULL,
    fuel_card_ref       NVARCHAR(30)                    NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_fuel_log_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 12. vehicle_maintenance_order (Workshop PM & repairs)
CREATE TABLE dbo.vehicle_maintenance_order
(
    maintenance_order_id    INT             IDENTITY(1, 1)  NOT NULL,
    truck_id                INT                             NOT NULL,
    mechanic_id             INT                             NULL,
    maintenance_type        NVARCHAR(20)                    NOT NULL,
    reported_at             DATETIME2(0)                    NOT NULL,
    started_at              DATETIME2(0)                    NULL,
    completed_at            DATETIME2(0)                    NULL,
    status                  NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_vehicle_maint_order_status DEFAULT (N'OPEN'),
    labor_cost_egp          DECIMAL(10, 2)                  NULL,
    parts_cost_egp          DECIMAL(10, 2)                  NULL,
    notes                   NVARCHAR(500)                   NULL,
    created_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_vehicle_maint_order_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- =============================================================================
-- M3: Scheduling, Routes & Collection (5 tables)
-- =============================================================================

-- 13. collection_route (Route template)
CREATE TABLE dbo.collection_route
(
    route_id                INT             IDENTITY(1, 1)  NOT NULL,
    route_code              NVARCHAR(20)                    NOT NULL,
    route_name              NVARCHAR(100)                   NOT NULL,
    zone_id                 INT                             NOT NULL,
    waste_stream_id         INT                             NOT NULL,
    estimated_distance_km   DECIMAL(6, 2)                   NULL,
    estimated_duration_min  INT                             NULL,
    created_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_collection_route_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at              DATETIME2(0)                    NULL
);
GO

-- 14. route_bin_stop (Associative M:N, ordered planned stops)
CREATE TABLE dbo.route_bin_stop
(
    route_id                INT         NOT NULL,
    bin_id                  INT         NOT NULL,
    stop_sequence           INT         NOT NULL,
    estimated_service_min   INT         NULL,
    arm_side                CHAR(1)     NOT NULL
);
GO

-- 15. collection_schedule (Recurring cadence)
CREATE TABLE dbo.collection_schedule
(
    schedule_id     INT             IDENTITY(1, 1)  NOT NULL,
    route_id        INT                             NOT NULL,
    day_of_week     TINYINT                         NOT NULL,
    shift_start     TIME(0)                         NOT NULL,
    shift_end       TIME(0)                         NOT NULL,
    frequency       NVARCHAR(20)                    NOT NULL,
    effective_from  DATE                            NOT NULL,
    effective_to    DATE                            NULL,
    created_at      DATETIME2(0)                    NOT NULL
        CONSTRAINT df_collection_schedule_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at      DATETIME2(0)                    NULL
);
GO

-- 16. collection_trip (Actual run)
CREATE TABLE dbo.collection_trip
(
    trip_id             INT             IDENTITY(1, 1)  NOT NULL,
    route_id            INT                             NOT NULL,
    schedule_id         INT                             NULL,
    truck_id            INT                             NOT NULL,
    driver_id           INT                             NOT NULL,
    trip_date           DATE                            NOT NULL,
    started_at          DATETIME2(0)                    NULL,
    completed_at        DATETIME2(0)                    NULL,
    trip_status         NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_collection_trip_trip_status DEFAULT (N'SCHEDULED'),
    total_collected_kg  DECIMAL(12, 2)                  NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_collection_trip_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 17. trip_bin_pickup (Associative M:N, per-bin outcome)
CREATE TABLE dbo.trip_bin_pickup
(
    trip_id             INT             NOT NULL,
    bin_id              INT             NOT NULL,
    pickup_sequence     INT             NOT NULL,
    picked_at           DATETIME2(0)    NOT NULL,
    pre_fill_pct        DECIMAL(5, 2)   NULL,
    lifted_weight_kg    DECIMAL(10, 2)  NULL,
    outcome             NVARCHAR(20)    NOT NULL,
    exception_reason    NVARCHAR(200)   NULL,
    proof_photo_url     NVARCHAR(500)   NULL
);
GO

-- =============================================================================
-- M4: Recycling Operations (4 tables)
-- =============================================================================

-- 18. recycling_center
CREATE TABLE dbo.recycling_center
(
    center_id               INT             IDENTITY(1, 1)  NOT NULL,
    center_code             NVARCHAR(20)                    NOT NULL,
    name                    NVARCHAR(100)                   NOT NULL,
    address                 NVARCHAR(200)                   NULL,
    zone_id                 INT                             NOT NULL,
    center_type             NVARCHAR(20)                    NOT NULL,
    daily_capacity_tons     DECIMAL(10, 2)                  NULL,
    max_contamination_pct   DECIMAL(5, 2)                   NOT NULL
        CONSTRAINT df_recycling_center_max_contam_pct DEFAULT (10.00),
    created_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_recycling_center_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at              DATETIME2(0)                    NULL
);
GO

-- 19. intake_load (Weighbridge ticket; PERSISTED net_weight_kg & accepted_weight_kg)
CREATE TABLE dbo.intake_load
(
    intake_load_id          INT             IDENTITY(1, 1)  NOT NULL,
    trip_id                 INT                             NOT NULL,
    center_id               INT                             NOT NULL,
    inspector_id            INT                             NOT NULL,
    batch_id                INT                             NULL,
    gross_weight_kg         DECIMAL(10, 2)                  NOT NULL,
    tare_weight_kg          DECIMAL(10, 2)                  NOT NULL,
    net_weight_kg           AS (gross_weight_kg - tare_weight_kg) PERSISTED NOT NULL,
    rejected_weight_kg      DECIMAL(10, 2)                  NOT NULL
        CONSTRAINT df_intake_load_rejected_weight_kg DEFAULT (0.00),
    accepted_weight_kg      AS (gross_weight_kg - tare_weight_kg - rejected_weight_kg) PERSISTED NOT NULL,
    contamination_pct       DECIMAL(5, 2)                   NULL,
    has_prohibitive_item    BIT                             NOT NULL
        CONSTRAINT df_intake_load_has_prohibitive_item DEFAULT (0),
    inspection_decision     NVARCHAR(20)                    NOT NULL,
    weighed_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_intake_load_weighed_at DEFAULT (SYSUTCDATETIME()),
    created_at              DATETIME2(0)                    NOT NULL
        CONSTRAINT df_intake_load_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 20. processing_batch
CREATE TABLE dbo.processing_batch
(
    batch_id        INT             IDENTITY(1, 1)  NOT NULL,
    center_id       INT                             NOT NULL,
    inspector_id    INT                             NOT NULL,
    batch_status    NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_processing_batch_batch_status DEFAULT (N'OPEN'),
    opened_at       DATETIME2(0)                    NOT NULL
        CONSTRAINT df_processing_batch_opened_at DEFAULT (SYSUTCDATETIME()),
    completed_at    DATETIME2(0)                    NULL
);
GO

-- 21. processed_material_output (Weak entity)
CREATE TABLE dbo.processed_material_output
(
    batch_id            INT             NOT NULL,
    output_line_no      INT             NOT NULL,
    material_grade      NVARCHAR(30)    NOT NULL,
    disposition_type    NVARCHAR(20)    NOT NULL,
    output_weight_kg    DECIMAL(10, 2)  NOT NULL,
    purity_pct          DECIMAL(5, 2)   NULL,
    sale_price_egp      DECIMAL(10, 2)  NULL
);
GO

-- =============================================================================
-- M5: Citizens & Service Requests (3 tables)
-- =============================================================================

-- 22. citizen (DDM on phone, email; citizen_id = 0 seeded via IDENTITY_INSERT)
CREATE TABLE dbo.citizen
(
    citizen_id          INT             IDENTITY(1, 1)  NOT NULL,
    first_name          NVARCHAR(50)                    NOT NULL,
    last_name           NVARCHAR(50)                    NOT NULL,
    phone               NVARCHAR(20)    MASKED WITH (FUNCTION = 'partial(2,"XXXXXX",2)') NULL,
    email               NVARCHAR(100)   MASKED WITH (FUNCTION = 'email()') NULL,
    street              NVARCHAR(150)                   NULL,
    city                NVARCHAR(50)                    NULL,
    zone_id             INT                             NOT NULL,
    user_account_id     INT                             NULL,
    registration_date   DATE                            NOT NULL
        CONSTRAINT df_citizen_registration_date DEFAULT (CAST(SYSUTCDATETIME() AS DATE)),
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_citizen_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at          DATETIME2(0)                    NULL
);
GO

-- 23. service_request (PERSISTED sla_due_at & is_sla_met; base columns inlined)
CREATE TABLE dbo.service_request
(
    request_id              INT             IDENTITY(1, 1)  NOT NULL,
    request_code            NVARCHAR(20)                    NOT NULL,
    citizen_id              INT                             NOT NULL,
    zone_id                 INT                             NOT NULL,
    bin_id                  INT                             NULL,
    category                NVARCHAR(30)                    NOT NULL,
    priority                NVARCHAR(20)                    NOT NULL,
    description             NVARCHAR(1000)                  NULL,
    photo_url               NVARCHAR(500)                   NULL,
    submitted_at            DATETIME2(0)                    NOT NULL
        CONSTRAINT df_service_request_submitted_at DEFAULT (SYSUTCDATETIME()),
    sla_due_at              AS DATEADD(
                                HOUR,
                                CASE priority
                                    WHEN N'P1_URGENT'   THEN 4
                                    WHEN N'P2_HIGH'     THEN 24
                                    WHEN N'P3_STANDARD' THEN 48
                                    ELSE 120
                                END,
                                submitted_at
                            ) PERSISTED NOT NULL,
    assigned_employee_id    INT                             NULL,
    status                  NVARCHAR(20)                    NOT NULL
        CONSTRAINT df_service_request_status DEFAULT (N'OPEN'),
    resolved_at             DATETIME2(0)                    NULL,
    resolution_notes        NVARCHAR(1000)                  NULL,
    duplicate_of_request_id INT                             NULL,
    is_sla_met              AS CAST(
                                CASE
                                    WHEN resolved_at IS NULL THEN NULL
                                    WHEN resolved_at <= DATEADD(
                                        HOUR,
                                        CASE priority
                                            WHEN N'P1_URGENT'   THEN 4
                                            WHEN N'P2_HIGH'     THEN 24
                                            WHEN N'P3_STANDARD' THEN 48
                                            ELSE 120
                                        END,
                                        submitted_at
                                    ) THEN 1
                                    ELSE 0
                                END AS BIT
                            ) PERSISTED,
    is_escalated            BIT                             NOT NULL
        CONSTRAINT df_service_request_is_escalated DEFAULT (0),
    csat_score              TINYINT                         NULL
);
GO

-- 24. request_status_history (Weak entity)
CREATE TABLE dbo.request_status_history
(
    request_id      INT             NOT NULL,
    history_seq_no  INT             NOT NULL,
    status_from     NVARCHAR(20)    NULL,
    status_to       NVARCHAR(20)    NOT NULL,
    changed_at      DATETIME2(0)    NOT NULL
        CONSTRAINT df_request_status_history_changed_at DEFAULT (SYSUTCDATETIME()),
    actor_user_id   INT             NOT NULL,
    note            NVARCHAR(500)   NULL
);
GO

-- =============================================================================
-- M6: Auth, OTP, Audit & Security (4 tables)
-- =============================================================================

-- 25. role (Application RBAC role)
CREATE TABLE dbo.role
(
    role_id     INT             IDENTITY(1, 1)  NOT NULL,
    role_code   NVARCHAR(30)                    NOT NULL,
    description NVARCHAR(200)                   NOT NULL,
    created_at  DATETIME2(0)                    NOT NULL
        CONSTRAINT df_role_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 26. user_account (email intentionally unmasked per approved plan & catalog)
CREATE TABLE dbo.user_account
(
    user_account_id     INT             IDENTITY(1, 1)  NOT NULL,
    username            NVARCHAR(50)                    NOT NULL,
    email               NVARCHAR(100)                   NOT NULL,
    password_hash       NVARCHAR(200)                   NOT NULL,
    password_salt       NVARCHAR(50)                    NOT NULL,
    role_id             INT                             NOT NULL,
    is_active           BIT                             NOT NULL
        CONSTRAINT df_user_account_is_active DEFAULT (1),
    failed_login_count  TINYINT                         NOT NULL
        CONSTRAINT df_user_account_failed_login_count DEFAULT (0),
    locked_until        DATETIME2(0)                    NULL,
    last_login_at       DATETIME2(0)                    NULL,
    created_at          DATETIME2(0)                    NOT NULL
        CONSTRAINT df_user_account_created_at DEFAULT (SYSUTCDATETIME()),
    deleted_at          DATETIME2(0)                    NULL
);
GO

-- 27. otp_verification (Weak entity)
CREATE TABLE dbo.otp_verification
(
    user_account_id INT             NOT NULL,
    otp_seq_no      INT             NOT NULL,
    purpose         NVARCHAR(20)    NOT NULL,
    code_hash       NVARCHAR(200)   NOT NULL,
    expires_at      DATETIME2(0)    NOT NULL,
    consumed_at     DATETIME2(0)    NULL,
    attempt_count   TINYINT         NOT NULL
        CONSTRAINT df_otp_verification_attempt_count DEFAULT (0),
    created_at      DATETIME2(0)    NOT NULL
        CONSTRAINT df_otp_verification_created_at DEFAULT (SYSUTCDATETIME())
);
GO

-- 28. audit_log (Append-only)
CREATE TABLE dbo.audit_log
(
    audit_log_id    BIGINT          IDENTITY(1, 1)  NOT NULL,
    user_account_id INT                             NULL,
    table_name      NVARCHAR(100)                   NOT NULL,
    record_pk       NVARCHAR(50)                    NOT NULL,
    action          NVARCHAR(20)                    NOT NULL,
    before_json     NVARCHAR(MAX)                   NULL,
    after_json      NVARCHAR(MAX)                   NULL,
    logged_at       DATETIME2(0)                    NOT NULL
        CONSTRAINT df_audit_log_logged_at DEFAULT (SYSUTCDATETIME())
);
GO
