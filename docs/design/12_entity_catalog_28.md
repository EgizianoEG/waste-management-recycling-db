# 12 — Entity Catalog (28 Entities, Industry-Standard Attributes)

**Design-lifecycle step 2 → 4 bridge** — the frozen entity + attribute contract for R#2 (ERD) and R#3 (schema + dictionary).
**Target DBMS:** Microsoft SQL Server (per team decision, 2026-12-16).
**Scope:** 28 entities = the audited 25-entity baseline (`SRS.md` §8) + 3 additions.

**Why only 3 additions, and why these 3** — every entity must trace to the project spec or to the reference SRS:

| Addition | Traces to |
| --- | --- |
| `waste_code` | SRS FR-01/FR-08 hazardous classification (`is_hazmat_required`, `is_hazmat_certified`, truck type `ENCLOSED_HAZMAT`) needs a regulatory code catalogue to key off |
| `fuel_log` | Spec #6 *"collection efficiency"* reporting — fuel per route/tonne is the standard efficiency denominator |
| `vehicle_maintenance_order` | SRS FR-06 already blocks a truck moving to `MAINTENANCE` while on an `IN_PROGRESS` trip; that rule presupposes maintenance records |

**Deliberately NOT added** — `fee_payment` and `notification` were dropped on 2026-12-17: `SRS.md` §1.3 lists *"Billing and payment processing"* and *"External SMS or email gateways"* as **explicit out-of-scope boundaries**, and neither appears in the spec's project-#6 description. Adding them contradicted the reference.
**Conventions:** `snake_case` tables, singular names, `<entity>_id` surrogate PKs, explicit constraint prefixes (`pk_`, `fk_`, `uq_`, `ck_`), per `CODE_STYLE.md`.

---

## Industry-standard type decisions (applied uniformly)

| Concept | SQL Server type | Industry rationale |
| --- | --- | --- |
| Surrogate ID | `INT IDENTITY(1,1)` | Repo standard; `BIGINT` only where sensor/audit volumes demand it |
| Short code / slug | `NVARCHAR(10..30)` | Arabic-safe; Unicode |
| Name / description | `NVARCHAR(50..200)` | Arabic-safe |
| Free-text note | `NVARCHAR(500)` or `NVARCHAR(MAX)` | Arabic-safe |
| Vehicle plate | `NVARCHAR(15)` | Fits `ALX-100-AA` with hyphens |
| VIN | `CHAR(17)` | ISO 3779 |
| GPS lat / lng | `DECIMAL(9,6)` | 6 decimals ≈ 11 cm precision; standard GIS |
| Weight (kg) | `DECIMAL(10,2)` | Exact decimal arithmetic — mass-balance sums (SRS FR-17) must not drift as binary `FLOAT` does. 2 dp also carries the finer resolution of on-board bin-lift scales |
| Money (EGP) | `DECIMAL(10,2)` | Standard financial precision |
| Fuel unit price | `DECIMAL(8,3)` | 3-decimal pricing common at pump |
| Percentage | `DECIMAL(5,2)` with `CHECK BETWEEN 0 AND 100` | Clamped to real-world range |
| Timestamp (UTC) | `DATETIME2(0)` | SQL Server best practice |
| Date | `DATE` | |
| Boolean flag | `BIT` | SQL Server native |
| Status / enum | `NVARCHAR(20)` + `CHECK IN (...)` | No lookup-table bloat (`SRS.md` §5 BR-02) |
| Soft delete | `deleted_at DATETIME2(0) NULL` | Reference pattern (`SRS.md` §5 BR-04); filtered unique indexes handle active uniqueness |

> **Citation note.** The reference repo uses the `BR-xx` prefix twice: `docs/business-requirements.md` §4 numbers business *requirements* BR-01…BR-06, and `SRS.md` §5 numbers business *rules* BR-01…BR-07. They are different lists. This catalog always cites the file and section (`SRS.md` §5 BR-04`) so the two can never be confused.

**Column suffix rules** (from `CODE_STYLE.md`): `_id` for PK/FK, `_at` for timestamps, `_date` for dates, `_kg`/`_l`/`_km`/`_pct`/`_c`/`_egp` for physical units.

---

## Entity list by module

### M1 — Geography & Smart Bins (5 entities)

#### 1. `waste_code` — Regulatory waste classification (NEW)

| Column | Type | Null | Key | Constraint / Default | Notes |
| --- | --- | :-: | :-: | --- | --- |
| `waste_code_id` | INT IDENTITY(1,1) | N | PK | `pk_waste_code` | surrogate |
| `code` | NVARCHAR(10) | N | UQ | `uq_waste_code_code` | List-of-Waste code, e.g. `20 01 01`; hazardous entries carry a trailing asterisk (`20 01 21*`). Established by **Commission Decision 2000/532/EC**, as amended by **2014/955/EU**; Directive 2008/98/EC Art. 7 refers to that list |
| `description` | NVARCHAR(200) | N | | | |
| `is_hazardous` | BIT | N | | DEFAULT 0 | 1 = entry asterisked as hazardous in the List of Waste (regulatory classification; distinct from `waste_stream.is_hazmat_required`, which governs driver/transport certification) |
| `created_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() | |
| `deleted_at` | DATETIME2(0) | Y | | | soft delete |

#### 2. `zone` — Municipal service zone

| Column | Type | Null | Key | Constraint / Default | Notes |
| --- | --- | :-: | :-: | --- | --- |
| `zone_id` | INT IDENTITY(1,1) | N | PK | | |
| `code` | NVARCHAR(10) | N | UQ (filtered `WHERE deleted_at IS NULL`) | | e.g. `ALX-DWN` |
| `name` | NVARCHAR(100) | N | | | |
| `district` | NVARCHAR(100) | N | | | |
| `area_km2` | DECIMAL(8,2) | Y | | `ck_zone_area_positive` (> 0) | |
| `population` | INT | Y | | `ck_zone_pop_nonneg` (>= 0) | |
| `created_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() | |
| `deleted_at` | DATETIME2(0) | Y | | | |

#### 3. `waste_stream` — Operational waste category

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `waste_stream_id` | INT IDENTITY(1,1) | N | PK | |
| `code` | NVARCHAR(10) | N | UQ (filtered) | `GEN`, `REC`, `ORG`, `BULKY`, `HAZ` — the 5 categories named in SRS FR-01 |
| `name` | NVARCHAR(50) | N | | |
| `bulk_density_kg_m3` | DECIMAL(7,2) | Y | | > 0 |
| `is_divertible` | BIT | N | | DEFAULT 1 |
| `is_hazmat_required` | BIT | N | | DEFAULT 0 (driver/transport certification requirement; distinct from `waste_code.is_hazardous`) |
| `waste_code_id` | INT | N | FK → `waste_code` | regulatory classification |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 4. `smart_bin` — Physical container

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `bin_id` | INT IDENTITY(1,1) | N | PK | |
| `bin_code` | NVARCHAR(20) | N | UQ (filtered) | e.g. `BIN-DWN-0001` |
| `zone_id` | INT | N | FK → `zone` | |
| `waste_stream_id` | INT | N | FK → `waste_stream` | |
| `location_lat` | DECIMAL(9,6) | N | | `ck_bin_lat` BETWEEN -90 AND 90 |
| `location_lng` | DECIMAL(9,6) | N | | `ck_bin_lng` BETWEEN -180 AND 180 |
| `capacity_liters` | DECIMAL(10,2) | N | | > 0 |
| `empty_depth_cm` | DECIMAL(5,2) | N | | `ck_bin_depth` empty > full >= 3.0 |
| `full_depth_cm` | DECIMAL(5,2) | N | | |
| `alert_threshold_pct` | DECIMAL(5,2) | N | | DEFAULT 80, BETWEEN 0 AND 100 |
| `current_fill_pct` | DECIMAL(5,2) | N | | DEFAULT 0 — documented snapshot cache (`SRS.md` §5 BR-06), **not** a derived attribute: it is an aggregate over another relation, so no intra-relation FD exists. See `10_normalization_proof_28.md` §5b |
| `last_reading_at` | DATETIME2(0) | Y | | snapshot cache (`SRS.md` §5 BR-06) |
| `status` | NVARCHAR(20) | N | | DEFAULT 'ACTIVE'; IN ('ACTIVE','ALERT_FULL','OVERFLOWING','MAINTENANCE','SENSOR_OFFLINE','RETIRED') |
| `installed_date` | DATE | Y | | |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | Plain non-unique index on `(location_lat, location_lng)` for map queries (no `UQ` on coordinates; see Design Decisions below) |

#### 5. `bin_sensor_reading` — Weak entity, append-only telemetry

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `bin_id` | INT | N | PK + FK → `smart_bin` ON DELETE NO ACTION | part 1 of composite PK; `NO ACTION` per `SRS.md` §5 BR-07 (immutable telemetry, soft-deleted masters, avoids cascade paths) |
| `reading_at` | DATETIME2(0) | N | PK | part 2 of composite PK |
| `measured_distance_cm` | DECIMAL(5,2) | N | | >= 0 |
| `fill_pct` | DECIMAL(5,2) | N | | BETWEEN 0 AND 100 (clamped) |
| `temperature_c` | DECIMAL(5,2) | Y | | |
| `battery_pct` | DECIMAL(5,2) | Y | | BETWEEN 0 AND 100 |
| `is_tilted` | BIT | N | | DEFAULT 0 |
| `rssi_dbm` | SMALLINT | Y | | signal strength |
| `received_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |

---

### M2 — Fleet & Workforce (7 entities)

#### 6. `truck`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `truck_id` | INT IDENTITY(1,1) | N | PK | |
| `plate_number` | NVARCHAR(15) | N | UQ (filtered) | e.g. `ALX-100-AA` |
| `vin` | CHAR(17) | Y | UQ (filtered) | ISO 3779. Nullable → **not** a candidate key (a candidate key cannot be NULL, Lecture 4); it is a filtered-unique constraint only |
| `truck_type` | NVARCHAR(30) | N | | IN ('COMPACTOR','FLATBED','REAR_LOADER','SIDE_LOADER','FRONT_LOADER','SPLIT_BODY','ROLL_OFF','ENCLOSED_HAZMAT'); note: even `SPLIT_BODY` trucks run single-stream trips under `SRS.md` §5 BR-03 |
| `max_payload_kg` | DECIMAL(10,2) | N | | > 0 |
| `tare_weight_kg` | DECIMAL(10,2) | N | | > 0 |
| `compaction_ratio` | DECIMAL(4,2) | Y | | >= 1.0 |
| `has_sealed_body` | BIT | N | | DEFAULT 0 |
| `status` | NVARCHAR(20) | N | | DEFAULT 'ACTIVE'; IN ('ACTIVE','IN_SERVICE','MAINTENANCE','RETIRED') |
| `last_tare_verified_at` | DATETIME2(0) | Y | | stored-tare re-verification cadence |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 7. `truck_stream_compatibility` — Associative M:N

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `truck_id` | INT | N | PK + FK → `truck` ON DELETE CASCADE | a compatibility row is meaningless without the truck |
| `waste_stream_id` | INT | N | PK + FK → `waste_stream` ON DELETE CASCADE | likewise for the stream |
| `created_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |

#### 8. `employee` — Supertype

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `employee_id` | INT IDENTITY(1,1) | N | PK | |
| `employee_code` | NVARCHAR(20) | N | UQ (filtered) | HR payroll code (alternate key) |
| `first_name` | NVARCHAR(50) | N | | |
| `last_name` | NVARCHAR(50) | N | | |
| `phone` | NVARCHAR(20) | Y | | DDM: `MASKED WITH (FUNCTION = 'partial(2,"XXXXXX",2)')` |
| `email` | NVARCHAR(100) | Y | UQ (filtered, nullable) | DDM: `MASKED WITH (FUNCTION = 'email()')` |
| `role_discriminator` | NVARCHAR(20) | N | | IN ('DRIVER','FACILITY_INSPECTOR','DISPATCHER','MECHANIC','ADMIN') |
| `hire_date` | DATE | N | | |
| `salary_egp` | DECIMAL(10,2) | Y | | > 0; DDM: `MASKED WITH (FUNCTION = 'default()')` |
| `user_account_id` | INT | Y | FK → `user_account`, UQ (filtered) | optional 1:1 portal access; filtered unique index `WHERE user_account_id IS NOT NULL AND deleted_at IS NULL` |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 9. `driver` — Disjoint subtype of `employee`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `employee_id` | INT | N | PK + FK → `employee` ON DELETE CASCADE | subtype identity |
| `license_number` | NVARCHAR(30) | N | UQ | Egyptian professional license number (plain `UNIQUE`; `driver` has no `deleted_at` column) |
| `license_class` | NVARCHAR(20) | N | | IN ('PROF_1','PROF_2','PROF_3') — 1st class = heavy trucks (Egyptian system); mapped from CDL A/B/C in docs |
| `license_expiry_date` | DATE | N | | |
| `is_hazmat_certified` | BIT | N | | DEFAULT 0 |
| `medical_cert_expiry_date` | DATE | Y | | |

#### 10. `facility_inspector` — Disjoint subtype of `employee`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `employee_id` | INT | N | PK + FK → `employee` ON DELETE CASCADE | |
| `center_id` | INT | N | FK → `recycling_center` | |
| `certification_code` | NVARCHAR(30) | N | | |
| `cert_expiry_date` | DATE | N | | |

#### 11. `fuel_log` — Fuel transactions (NEW)

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `fuel_log_id` | INT IDENTITY(1,1) | N | PK | |
| `truck_id` | INT | N | FK → `truck` | |
| `driver_id` | INT | N | FK → `driver` | subtype FK enforces role declaratively (no trigger) |
| `fueled_at` | DATETIME2(0) | N | | |
| `odometer_km` | INT | N | | >= 0 |
| `liters_dispensed` | DECIMAL(8,2) | N | | > 0 |
| `unit_price_egp` | DECIMAL(8,3) | N | | > 0 (3-decimal pump pricing) |
| `total_cost_egp` | AS CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2)) PERSISTED | N | | computed (`PERSISTED`, `DECIMAL(12,2)` for `DECIMAL(8,2) * DECIMAL(8,3)` safety) |
| `fuel_card_ref` | NVARCHAR(30) | Y | | |
| `created_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |

#### 12. `vehicle_maintenance_order` — Workshop PM & repairs (NEW)

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `maintenance_order_id` | INT IDENTITY(1,1) | N | PK | work-order surrogate PK |
| `truck_id` | INT | N | FK → `truck` | |
| `mechanic_id` | INT | Y | FK → `employee` | must have `role_discriminator = 'MECHANIC'` (enforced by trigger/service layer, not cross-table `CHECK`) |
| `maintenance_type` | NVARCHAR(20) | N | | IN ('PM','CORRECTIVE','INSPECTION') |
| `reported_at` | DATETIME2(0) | N | | |
| `started_at` | DATETIME2(0) | Y | | |
| `completed_at` | DATETIME2(0) | Y | | `ck_wo_dates` completed >= started >= reported |
| `status` | NVARCHAR(20) | N | | DEFAULT 'OPEN'; IN ('OPEN','IN_PROGRESS','PARTS_PENDING','COMPLETED','CANCELLED') |
| `labor_cost_egp` | DECIMAL(10,2) | Y | | >= 0 |
| `parts_cost_egp` | DECIMAL(10,2) | Y | | >= 0 |
| `notes` | NVARCHAR(500) | Y | | |
| `created_at` | DATETIME2(0) | N | | |

---

### M3 — Scheduling, Routes & Collection (5 entities)

#### 13. `collection_route` — Route template

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `route_id` | INT IDENTITY(1,1) | N | PK | |
| `route_code` | NVARCHAR(20) | N | UQ (filtered) | e.g. `R-DWN-A` |
| `route_name` | NVARCHAR(100) | N | | |
| `zone_id` | INT | N | FK → `zone` | |
| `waste_stream_id` | INT | N | FK → `waste_stream` | one route = one zone x one stream (`SRS.md` §5 BR-03) |
| `estimated_distance_km` | DECIMAL(6,2) | Y | | > 0 |
| `estimated_duration_min` | INT | Y | | > 0 |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 14. `route_bin_stop` — Associative, ordered planned stops

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `route_id` | INT | N | PK + FK → `collection_route` ON DELETE CASCADE | a planned stop has no meaning without its route |
| `bin_id` | INT | N | PK + FK → `smart_bin` ON DELETE CASCADE | per SRS FR-09 the bin's `zone_id` **and** `waste_stream_id` must both match the route's (trigger-enforced) |
| `stop_sequence` | INT | N | UQ (route_id, stop_sequence) | > 0 |
| `estimated_service_min` | INT | Y | | |
| `arm_side` | CHAR(1) | N | | IN ('L','R') |

#### 15. `collection_schedule` — Recurring cadence

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `schedule_id` | INT IDENTITY(1,1) | N | PK | |
| `route_id` | INT | N | FK → `collection_route` | |
| `day_of_week` | TINYINT | N | | 1..7 (1=Sun) |
| `shift_start` | TIME(0) | N | | |
| `shift_end` | TIME(0) | N | | `ck_sched_shift` end > start |
| `frequency` | NVARCHAR(20) | N | | IN ('WEEKLY','BIWEEKLY','MONTHLY') |
| `effective_from` | DATE | N | | |
| `effective_to` | DATE | Y | | `ck_sched_range` to >= from |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 16. `collection_trip` — Actual run

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `trip_id` | INT IDENTITY(1,1) | N | PK | |
| `route_id` | INT | N | FK → `collection_route` | |
| `schedule_id` | INT | Y | FK → `collection_schedule` | NULL = ad-hoc recovery trip |
| `truck_id` | INT | N | FK → `truck` | |
| `driver_id` | INT | N | FK → `driver` | subtype FK enforces role declaratively (no trigger) |
| `trip_date` | DATE | N | | |
| `started_at` | DATETIME2(0) | Y | | |
| `completed_at` | DATETIME2(0) | Y | | `ck_trip_dates` completed >= started |
| `trip_status` | NVARCHAR(20) | N | | DEFAULT 'SCHEDULED'; IN ('SCHEDULED','IN_PROGRESS','COMPLETED','ABORTED','DISRUPTED') |
| `total_collected_kg` | DECIMAL(12,2) | Y | | snapshot cache (`SRS.md` §5 BR-06) — aggregate over `intake_load`, see `10_normalization_proof_28.md` §5b |
| `created_at` | DATETIME2(0) | N | | |

#### 17. `trip_bin_pickup` — Associative, per-bin outcome

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `trip_id` | INT | N | PK + FK → `collection_trip` ON DELETE NO ACTION | `NO ACTION` per `SRS.md` §5 BR-07 (append-only operational history; prevents accidental wipeout) |
| `bin_id` | INT | N | PK + FK → `smart_bin` ON DELETE NO ACTION | `NO ACTION` per `SRS.md` §5 BR-07 (retiring/deleting a bin must not erase pickup history) |
| `pickup_sequence` | INT | N | | > 0 |
| `picked_at` | DATETIME2(0) | N | | |
| `pre_fill_pct` | DECIMAL(5,2) | Y | | BETWEEN 0 AND 100 |
| `lifted_weight_kg` | DECIMAL(10,2) | Y | | >= 0 |
| `outcome` | NVARCHAR(20) | N | | IN ('COLLECTED','SKIPPED_LOW_FILL','BLOCKED','NOT_OUT','MISSED') |
| `exception_reason` | NVARCHAR(200) | Y | | required with `proof_photo_url` when outcome IN ('BLOCKED','NOT_OUT','MISSED') |
| `proof_photo_url` | NVARCHAR(500) | Y | | |

---

### M4 — Recycling Operations (4 entities)

#### 18. `recycling_center`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `center_id` | INT IDENTITY(1,1) | N | PK | |
| `center_code` | NVARCHAR(20) | N | UQ (filtered) | |
| `name` | NVARCHAR(100) | N | | |
| `address` | NVARCHAR(200) | Y | | |
| `zone_id` | INT | N | FK → `zone` | |
| `center_type` | NVARCHAR(20) | N | | IN ('MRF_CLEAN','MRF_SINGLE_STREAM','COMPOST','TRANSFER') — per SRS FR-14 |
| `daily_capacity_tons` | DECIMAL(10,2) | Y | | > 0 |
| `max_contamination_pct` | DECIMAL(5,2) | N | | DEFAULT 10.0; BETWEEN 0 AND 100 |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 19. `intake_load` — Weighbridge ticket

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `intake_load_id` | INT IDENTITY(1,1) | N | PK | |
| `trip_id` | INT | N | FK → `collection_trip` | |
| `center_id` | INT | N | FK → `recycling_center` | |
| `inspector_id` | INT | N | FK → `facility_inspector` | subtype FK enforces role declaratively |
| `batch_id` | INT | Y | FK → `processing_batch` | NULL = not yet assigned / rejected |
| `gross_weight_kg` | DECIMAL(10,2) | N | | > 0 |
| `tare_weight_kg` | DECIMAL(10,2) | N | | >= 0; `ck_intake_gross_gt_tare` gross > tare |
| `net_weight_kg` | AS (gross_weight_kg - tare_weight_kg) PERSISTED | N | | computed |
| `rejected_weight_kg` | DECIMAL(10,2) | N | | DEFAULT 0; `ck_intake_rej_range` BETWEEN 0 AND (gross_weight_kg - tare_weight_kg) |
| `accepted_weight_kg` | AS (gross_weight_kg - tare_weight_kg - rejected_weight_kg) PERSISTED | N | | computed |
| `contamination_pct` | DECIMAL(5,2) | Y | | BETWEEN 0 AND 100 |
| `has_prohibitive_item` | BIT | N | | DEFAULT 0 |
| `inspection_decision` | NVARCHAR(20) | N | | IN ('ACCEPTED','PARTIAL_REJECT','FULL_REJECT') |
| `weighed_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |
| `created_at` | DATETIME2(0) | N | | |

#### 20. `processing_batch`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `batch_id` | INT IDENTITY(1,1) | N | PK | |
| `center_id` | INT | N | FK → `recycling_center` | |
| `inspector_id` | INT | N | FK → `facility_inspector` | subtype FK enforces role declaratively |
| `batch_status` | NVARCHAR(20) | N | | DEFAULT 'OPEN'; IN ('OPEN','SORTING','COMPLETED') |
| `opened_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |
| `completed_at` | DATETIME2(0) | Y | | `ck_batch_dates` completed > opened |

#### 21. `processed_material_output` — Weak entity

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `batch_id` | INT | N | PK + FK → `processing_batch` ON DELETE NO ACTION | `NO ACTION` per `SRS.md` §5 BR-07 (operational output history must not be wiped silently) |
| `output_line_no` | INT | N | PK | 1..N |
| `material_grade` | NVARCHAR(30) | N | | e.g. 'PET_GRADE_A', 'OCC', 'HDPE', 'ALU', 'LANDFILL_RESIDUE' |
| `disposition_type` | NVARCHAR(20) | N | | IN ('RECYCLED_SALE','COMPOSTING','LANDFILL_RESIDUE') |
| `output_weight_kg` | DECIMAL(10,2) | N | | > 0 |
| `purity_pct` | DECIMAL(5,2) | Y | | BETWEEN 0 AND 100 |
| `sale_price_egp` | DECIMAL(10,2) | Y | | >= 0; NULL for residue |

---

### M5 — Citizens & Service Requests (3 entities)

#### 22. `citizen`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `citizen_id` | INT IDENTITY(1,1) | N | PK | surrogate; `citizen_id = 0` reserved via `IDENTITY_INSERT` in `05_seed/` for anonymous/dispatched citizen reports |
| `first_name` | NVARCHAR(50) | N | | |
| `last_name` | NVARCHAR(50) | N | | |
| `phone` | NVARCHAR(20) | Y | | non-unique contact field (numbers are recycled/reassigned across people over time, so not a candidate key); DDM: `MASKED WITH (FUNCTION = 'partial(2,"XXXXXX",2)')` |
| `email` | NVARCHAR(100) | Y | UQ (filtered, nullable) | DDM: `MASKED WITH (FUNCTION = 'email()')` |
| `street` | NVARCHAR(150) | Y | | split composite address |
| `city` | NVARCHAR(50) | Y | | |
| `zone_id` | INT | N | FK → `zone` | |
| `user_account_id` | INT | Y | FK → `user_account`, UQ (filtered) | optional 1:1 portal access; filtered unique index `WHERE user_account_id IS NOT NULL AND deleted_at IS NULL` |
| `registration_date` | DATE | N | | DEFAULT CAST(SYSUTCDATETIME() AS DATE) |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 23. `service_request`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `request_id` | INT IDENTITY(1,1) | N | PK | |
| `request_code` | NVARCHAR(20) | N | UQ | human-readable ticket id e.g. `SR-2026-000123` |
| `citizen_id` | INT | N | FK → `citizen` | NOT NULL (total participation); anonymous/dispatched phone reports use reserved sentinel `citizen_id = 0` |
| `zone_id` | INT | N | FK → `zone` | |
| `bin_id` | INT | Y | FK → `smart_bin` ON DELETE SET NULL | |
| `category` | NVARCHAR(30) | N | | IN ('MISSED_PICKUP','OVERFLOW','DAMAGED_BIN','ILLEGAL_DUMP','BULKY_PICKUP','OTHER') |
| `priority` | NVARCHAR(20) | N | | IN ('P1_URGENT','P2_HIGH','P3_STANDARD','P4_LOW') |
| `description` | NVARCHAR(1000) | Y | | |
| `photo_url` | NVARCHAR(500) | Y | | |
| `submitted_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |
| `sla_due_at` | AS DATEADD(hour, CASE priority WHEN 'P1_URGENT' THEN 4 WHEN 'P2_HIGH' THEN 24 WHEN 'P3_STANDARD' THEN 48 ELSE 120 END, submitted_at) PERSISTED | N | | computed (`PERSISTED`); SLA clock pausing intentionally omitted |
| `assigned_employee_id` | INT | Y | FK → `employee` | |
| `status` | NVARCHAR(20) | N | | DEFAULT 'OPEN'; IN ('OPEN','ASSIGNED','IN_PROGRESS','ON_HOLD','RESOLVED','CLOSED','CANCELLED') |
| `resolved_at` | DATETIME2(0) | Y | | |
| `resolution_notes` | NVARCHAR(1000) | Y | | required when status IN ('RESOLVED','CLOSED') (trigger) |
| `duplicate_of_request_id` | INT | Y | FK → `service_request` (self) | |
| `is_sla_met` | AS CAST(CASE WHEN resolved_at IS NULL THEN NULL WHEN resolved_at <= DATEADD(hour, CASE priority WHEN 'P1_URGENT' THEN 4 WHEN 'P2_HIGH' THEN 24 WHEN 'P3_STANDARD' THEN 48 ELSE 120 END, submitted_at) THEN 1 ELSE 0 END AS BIT) PERSISTED | Y | | computed (`PERSISTED`); base columns inlined (`SRS.md` §5 BR-05); `NULL` while unresolved |
| `is_escalated` | BIT | N | | DEFAULT 0; set to 1 by `dbo.sp_escalate_overdue_requests` (`SRS.md` FR-21, RPT-06) |
| `csat_score` | TINYINT | Y | | BETWEEN 1 AND 5 |

#### 24. `request_status_history` — Weak entity

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `request_id` | INT | N | PK + FK → `service_request` ON DELETE NO ACTION | `NO ACTION` per `SRS.md` §5 BR-07 (immutable audit trail) |
| `history_seq_no` | INT | N | PK | 1..N |
| `status_from` | NVARCHAR(20) | Y | | NULL for initial insert |
| `status_to` | NVARCHAR(20) | N | | |
| `changed_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |
| `actor_user_id` | INT | N | FK → `user_account` | |
| `note` | NVARCHAR(500) | Y | | |

### M6 — Auth, OTP, Audit & Security (4 entities)

#### 25. `role` — Application RBAC role

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `role_id` | INT IDENTITY(1,1) | N | PK | |
| `role_code` | NVARCHAR(30) | N | UQ | e.g. `APP_ADMIN`, `APP_DRIVER` |
| `description` | NVARCHAR(200) | N | | |
| `created_at` | DATETIME2(0) | N | | |

#### 26. `user_account`

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `user_account_id` | INT IDENTITY(1,1) | N | PK | |
| `username` | NVARCHAR(50) | N | UQ (filtered) | |
| `email` | NVARCHAR(100) | N | UQ (filtered) | |
| `password_hash` | NVARCHAR(200) | N | | salted hash |
| `password_salt` | NVARCHAR(50) | N | | |
| `role_id` | INT | N | FK → `role` | |
| `is_active` | BIT | N | | DEFAULT 1 |
| `failed_login_count` | TINYINT | N | | DEFAULT 0 |
| `locked_until` | DATETIME2(0) | Y | | |
| `last_login_at` | DATETIME2(0) | Y | | |
| `created_at` / `deleted_at` | DATETIME2(0) | N/Y | | |

#### 27. `otp_verification` — Weak entity

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `user_account_id` | INT | N | PK + FK → `user_account` ON DELETE CASCADE | `CASCADE` kept: ephemeral 5-minute security challenges, not long-term audit history |
| `otp_seq_no` | INT | N | PK | 1..N |
| `purpose` | NVARCHAR(20) | N | | IN ('LOGIN','PASSWORD_RESET','REGISTRATION') |
| `code_hash` | NVARCHAR(200) | N | | salted hash of 6-digit code |
| `expires_at` | DATETIME2(0) | N | | 5-minute TTL enforced in service |
| `consumed_at` | DATETIME2(0) | Y | | NULL = unused |
| `attempt_count` | TINYINT | N | | DEFAULT 0 |
| `created_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |

#### 28. `audit_log` — Append-only

| Column | Type | Null | Key | Notes |
| --- | --- | :-: | :-: | --- |
| `audit_log_id` | BIGINT IDENTITY(1,1) | N | PK | high-volume |
| `user_account_id` | INT | Y | FK → `user_account` | NULL for system actions |
| `table_name` | NVARCHAR(100) | N | | |
| `record_pk` | NVARCHAR(50) | N | | |
| `action` | NVARCHAR(20) | N | | IN ('INSERT','UPDATE','DELETE','SOFT_DELETE') |
| `before_json` | NVARCHAR(MAX) | Y | | |
| `after_json` | NVARCHAR(MAX) | Y | | |
| `logged_at` | DATETIME2(0) | N | | DEFAULT SYSUTCDATETIME() |

---

## Structural totals (for TA defense)

| Type | Count | Entities |
| --- | :-: | --- |
| **Strong** | 19 | waste_code, zone, waste_stream, smart_bin, truck, employee, fuel_log, vehicle_maintenance_order, collection_route, collection_schedule, collection_trip, recycling_center, intake_load, processing_batch, citizen, service_request, role, user_account, audit_log |
| **Weak** | 4 | bin_sensor_reading, processed_material_output, request_status_history, otp_verification |
| **Associative (M:N junction)** | 3 | truck_stream_compatibility, route_bin_stop, trip_bin_pickup |
| **EER disjoint subtype** | 2 | driver, facility_inspector |
| **TOTAL** | **28** | |

Matches the reference baseline (`SRS.md` §8: 16 strong, 4 weak, 3 associative, 2 subtype = 25) plus the 3 additions justified at the top of this file: 16 + 3 = 19 strong.

### How 28 entities appear in each deliverable

The same design is counted two different ways, and both numbers are correct. State this on the ERD so nobody counts boxes and finds a discrepancy:

| View | Count | Why |
| --- | :-: | --- |
| **Chen ERD (R#2)** | **25 boxes** + 3 relationship diamonds | In Chen notation an M:N relationship is a *diamond*, not a box. The 3 associative entities exist only as diamonds with their own attribute ovals. |
| **Relational schema (R#3)** | **28 relations** | Lecture-5 Step 5 turns each M:N diamond into a junction relation. |

---

## Relationship summary — 42 relationships

Participation is stated **for each side**, as Lecture 3 requires: *total* (double line, every instance must participate) or *partial* (single line).

| # | Relationship | Degree / Cardinality | FK column(s) | Left participation | Right participation |
| --- | --- | :-: | --- | --- | --- |
| R1 | waste_code **classifies** waste_stream | 1:N | waste_stream.waste_code_id | partial | **total** |
| R2 | zone **houses** citizen | 1:N | citizen.zone_id | partial | **total** |
| R3 | zone **contains** smart_bin | 1:N | smart_bin.zone_id | partial | **total** |
| R4 | zone **served_by** collection_route | 1:N | collection_route.zone_id | partial | **total** |
| R5 | zone **sites** recycling_center | 1:N | recycling_center.zone_id | partial | **total** |
| R6 | waste_stream **flows_into** smart_bin | 1:N | smart_bin.waste_stream_id | partial | **total** |
| R7 | waste_stream **routed_by** collection_route | 1:N | collection_route.waste_stream_id | partial | **total** |
| R8 | smart_bin **reports** bin_sensor_reading | 1:N identifying (weak) | bin_sensor_reading.bin_id ⊂ PK | partial (a new bin has no readings yet) | **total** |
| R9 | truck **compatible_with** waste_stream | M:N | truck_stream_compatibility (truck_id, waste_stream_id) | partial | partial |
| R10 | employee **ISA** driver | EER disjoint specialization | driver.employee_id | partial (not every employee drives) | **total** (every driver is an employee) |
| R11 | employee **ISA** facility_inspector | EER disjoint specialization | facility_inspector.employee_id | partial | **total** |
| R12 | recycling_center **staffed_by** facility_inspector | 1:N | facility_inspector.center_id | partial | **total** |
| R13 | truck **fueled_by** fuel_log | 1:N | fuel_log.truck_id | partial | **total** |
| R14 | driver **refuels** fuel_log | 1:N | fuel_log.driver_id | partial | **total** |
| R15 | truck **serviced_by** vehicle_maintenance_order | 1:N | vehicle_maintenance_order.truck_id | partial | **total** |
| R16 | employee **performs** vehicle_maintenance_order | 1:N | vehicle_maintenance_order.mechanic_id (NULL ok) | partial | partial |
| R17 | collection_route **has_stop** smart_bin | M:N (with attributes) | route_bin_stop (route_id, bin_id) | partial | partial |
| R18 | collection_route **scheduled_as** collection_schedule | 1:N | collection_schedule.route_id | partial | **total** |
| R19 | collection_schedule **generates** collection_trip | 1:N | collection_trip.schedule_id (NULL ok) | partial | partial (ad-hoc trips, FR-13) |
| R20 | collection_route **executed_by** collection_trip | 1:N | collection_trip.route_id | partial | **total** |
| R21 | truck **assigned_to** collection_trip | 1:N | collection_trip.truck_id | partial | **total** |
| R22 | driver **drives** collection_trip | 1:N | collection_trip.driver_id | partial | **total** |
| R23 | collection_trip **picks_up** smart_bin | M:N (with attributes) | trip_bin_pickup (trip_id, bin_id) | partial | partial |
| R24 | collection_trip **delivers** intake_load | 1:N | intake_load.trip_id | partial | **total** |
| R25 | recycling_center **receives** intake_load | 1:N | intake_load.center_id | partial | **total** |
| R26 | facility_inspector **inspects** intake_load | 1:N | intake_load.inspector_id | partial | **total** |
| R27 | recycling_center **runs** processing_batch | 1:N | processing_batch.center_id | partial | **total** |
| R28 | facility_inspector **supervises** processing_batch | 1:N | processing_batch.inspector_id | partial | **total** |
| R29 | processing_batch **split_into** processed_material_output | 1:N identifying (weak) | processed_material_output.batch_id ⊂ PK | partial (an OPEN batch has no lines yet) | **total** |
| R30 | processing_batch **groups** intake_load | 1:N | intake_load.batch_id (NULL ok) | partial | partial (rejected loads stay unbatched, FR-15) |
| R31 | citizen **files** service_request | 1:N | service_request.citizen_id | partial | **total** |
| R32 | zone **scopes** service_request | 1:N | service_request.zone_id | partial | **total** |
| R33 | smart_bin **target_of** service_request | 1:N | service_request.bin_id (NULL ok) | partial | partial |
| R34 | employee **assigned** service_request | 1:N | service_request.assigned_employee_id (NULL ok) | partial | partial |
| R35 | service_request **duplicate_of** service_request | **unary (recursive) 1:N** · roles: *original* / *duplicate* | service_request.duplicate_of_request_id (NULL ok) | partial | partial |
| R36 | service_request **logged_by** request_status_history | 1:N identifying (weak) | request_status_history.request_id ⊂ PK | **total** (FR-21 appends a row on every transition, including the first) | **total** |
| R37 | user_account **actor_of** request_status_history | 1:N | request_status_history.actor_user_id | partial | **total** |
| R38 | role **held_by** user_account | 1:N | user_account.role_id | partial | **total** |
| R39 | user_account **challenged_by** otp_verification | 1:N identifying (weak) | otp_verification.user_account_id ⊂ PK | partial (only OTP-login users) | **total** |
| R40 | employee **has_login** user_account | 1:1 | employee.user_account_id (NULL, UQ) | partial | partial |
| R41 | citizen **has_login** user_account | 1:1 | citizen.user_account_id (NULL, UQ) | partial | partial |
| R42 | user_account **acts_in** audit_log | 1:N | audit_log.user_account_id (NULL ok) | partial | partial (NULL = system action) |

### Relationship totals — reconciled

| Category | Count | Mapped in Lecture-5 step | Which |
| --- | :-: | --- | --- |
| Binary 1:N (parent → child) | 34 | Step 4 (30 FKs) + Step 2 (4 weak-owner FKs) | all rows not listed below |
| Binary M:N → associative relation | 3 | Step 5 | R9, R17, R23 |
| Binary 1:1 | 2 | Step 3 | R40, R41 |
| EER disjoint specialization | 2 | Step 3 (shared-PK) | R10, R11 |
| Unary / recursive 1:N | 1 | Step 4 | R35 |
| **TOTAL relationships** | **42** | | |

Of the 34 binary 1:N relationships, **4 are weak-identifying** (R8, R29, R36, R39 — double diamonds, owner FK inside the composite PK, mapped in Step 2) and the other 30 are ordinary parent-child FKs mapped in Step 4.

**Nullable FKs → partial participation on the child side (9):** R16 `mechanic_id`, R19 `schedule_id`, R30 `batch_id`, R33 `bin_id`, R34 `assigned_employee_id`, R35 `duplicate_of_request_id`, R42 `user_account_id`, R40 / R41 `user_account_id`.

**FK constraint count (not the same as relationship count):** 42 relationships yield **45 FK constraints**, because each of the 3 M:N junctions carries two FKs. Breakdown: Step 2 → 4, Step 3 → 4, Step 4 → 31 (30 binary + 1 recursive), Step 5 → 6. This is the number `09_er_to_rm_mapping_28.md` §8 must reproduce.

---

## Key design decisions (review log)

- **28 entities kept (under the 30-entity ceiling):** Added `waste_code` (regulatory classification), `fuel_log` (fuel efficiency denominator), and `vehicle_maintenance_order` (supports `SRS.md` FR-06 maintenance gating). Excluded `fee_payment` and `notification` per `SRS.md` §1.3.
- **Regulatory vs. transport hazard flags:** `waste_code.is_hazardous` records whether an entry is hazardous under the regulatory List of Waste; `waste_stream.is_hazmat_required` records whether hauling that operational stream requires a hazmat-certified driver.
- **No unique constraint on `smart_bin` coordinates:** Dropped the filtered unique index on `(location_lat, location_lng)` because multiple bins for different waste streams (for example, General and Recyclable) frequently sit side by side at the same station coordinates. Uniqueness relies on `bin_code`, and a plain **non-unique** index on `(location_lat, location_lng)` supports map UI spatial lookups.
- **SLA timing without clock pausing:** Dropped `is_sla_clock_paused` so `service_request.sla_due_at` and `is_sla_met` remain deterministic `PERSISTED` computed columns (with base columns inlined per `SRS.md` §5 BR-05). `is_sla_met` returns `NULL` while `resolved_at IS NULL` so open tickets are not counted as missed.
- **Consistent nullable 1:1 portal links:** Both `employee.user_account_id` and `citizen.user_account_id` are nullable (supporting staff without logins and citizens added via phone/field reports). In SQL Server, each uses a **filtered unique index** (`WHERE user_account_id IS NOT NULL AND deleted_at IS NULL`) because a plain `UNIQUE` constraint permits only one `NULL`.
- **Referential `ON DELETE` rules (45 FKs):** All operational and audit history tables (`bin_sensor_reading`, `processed_material_output`, `request_status_history`, `trip_bin_pickup`) use **`NO ACTION`** (master tables use soft deletes, logs are immutable per `SRS.md` §5 BR-07, and `NO ACTION` prevents accidental history wipeout and SQL Server multiple-cascade-path errors). `otp_verification` keeps **`ON DELETE CASCADE`** because OTP rows are ephemeral 5-minute security challenges rather than long-term audit history.
- **Pickup exception proof:** `trip_bin_pickup` requires both `exception_reason` and `proof_photo_url` whenever `outcome IN ('BLOCKED', 'NOT_OUT', 'MISSED')`.
- **Data governance & PII protection (`national_id` omitted, DDM added):** Removed `national_id` from `employee` and `citizen` (no `FR` or `RPT` depends on it; avoids plain-text statutory PII exposure without breaking `BR-01` via a fake 1:1 PII table in the same database). `employee` keeps `employee_code` as its alternate key; `citizen` uses surrogate `citizen_id` as its sole candidate key (`phone` stays nullable and non-unique because phone numbers are frequently shared, reassigned, and recycled across different people over time). Dispatched/anonymous reports keep `service_request.citizen_id` `NOT NULL` by pointing to a reserved sentinel row (`citizen_id = 0`, seeded via `SET IDENTITY_INSERT dbo.citizen ON` in `05_seed/` and excluded from per-citizen counts where appropriate). Remaining contact/payroll PII uses SQL Server Dynamic Data Masking (`MASKED WITH (FUNCTION = 'email()')` on `email`, `'partial(2,"XXXXXX",2)'` on `phone`, `'default()'` on `salary_egp`), supported identically on local SQL Server 2016+ and Azure SQL Database.

---

## Companion documents

This catalog is the **frozen contract**; the following build on it and must agree with it column-for-column:

| Document | Role | Agreement check |
| --- | --- | --- |
| `DESIGN_RATIONALE.md` | Why every decision here was made, and what was rejected | — |
| `ENTITY_REFERENCE.md` | Per-entity / per-relationship / per-FK reasoning, generated from this file | 28 entities, 42 relationships, 45 FKs |
| `09_er_to_rm_mapping_28.md` | Lecture-5 7-step ER→RM mapping | 28 relations, 45 FK constraints |
| `10_normalization_proof_28.md` | Per-table 1NF / 2NF / 3NF proof | 28 tables in the summary matrix |
| `../erd/svg/01`–`07_erd_*` (and `pdf/`) | Chen ERD (R#2), seven A3 sheets | 25 boxes + 3 M:N diamonds; every attribute below appears as an oval |
| `../erd/svg/08_erd_full_poster.svg` (and `pdf/`) | Same ERD on one sheet | identical content, poster size |
| `../erd/svg/15_relational_schema.svg` (and `pdf/`) | Relational schema (R#3) | 28 relation cards, 45 FK arrows |
| `../erd/svg/09`–`12_*` (and `pdf/`) | Normalization evidence | 14 fixes, numbering identical to the proof §7.1 |

These are **generated from this file** by `tools/diagram-build/` (`erdgen.py`, `schemagen.py`, `normgen.py`). After editing this catalog, run `bash tools/diagram-build/build_all.sh` then `bash tools/diagram-build/verify_all.sh` — the four checks fail loudly if a diagram no longer matches.

**Still outstanding for the hard copy** (not design work — production work):
SQL Server DDL, seed data, the 10 DQL reports from `SRS.md` §6.2 with relational algebra and output screenshots, the bonus GUI / views / synonyms / roles, and the cover page.
