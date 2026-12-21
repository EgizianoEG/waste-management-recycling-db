# Software Requirements Specification (SRS)

**Project:** Waste Management & Recycling System  
**Course:** Database Systems (`CNC314`), Fall 2026 Mini-Project  
**Deliverable:** R#1 (Business & System Requirements Specification)  
**Target Entity Count:** 28 Entities (24 Domain, 4 System; 25 entity boxes + 3 M:N relationship diamonds in Chen notation)  
**Target Stack:** Microsoft SQL Server, Python (FastAPI + `pyodbc`), React + Vite  
**Deadline:** Tuesday, December 22, 2026 (Lab Discussion Day, Week 14)

---

## 1. Document Purpose & Project Scope

This specification defines the business rules, functional requirements, user roles, analytical reports, and 28-entity data scope for the **Waste Management & Recycling System**. It serves as the single source of truth alongside the detailed catalog in `docs/design/12_entity_catalog_28.md` for the Entity-Relationship Diagram (R#2), SQL Server schema and data dictionary (R#3), Relational Algebra and query optimization reports (R#4), and the working web application (`#Bonus`).

### 1.1 Baseline System Scope

From the official course specification, the platform manages municipal waste collection, recycling operations, smart bins, collection routes, and citizen reports. Specifically, the system:

1. Schedules waste collection by geographic zone.
2. Tracks bin fill levels and sensor health alerts.
3. Assigns and tracks collection routes for trucks and drivers.
4. Records recycling center intake, contamination inspection, sorting, and material recovery.
5. Handles citizen complaints and service requests with service-level tracking.
6. Generates analytical reports on recycling rates, collection efficiency, and zone-level waste statistics to support environmental planning.

### 1.2 Team Roles & Ownership

| Role | Responsibility |
| :--- | :--- |
| **ERD & Data Dictionary Lead** | R#2 A3 ERD and R#3 Data Dictionary |
| **SQL Server DBA & Security Lead** | R#3 DDL, Seed Data, Views, Synonyms, DB User Control |
| **Queries & Optimization Lead** | R#4 Reports, Relational Algebra, Elmasri Ch. 18–19 Plans |
| **Frontend Web GUI Lead** | `#Bonus` React + Vite CRUD & Reporting Interface |
| **Backend & Team Lead** | FastAPI + `pyodbc` API, Repo Organization, Standards |

### 1.3 Explicit Out-of-Scope Boundaries & MVP API Split

To deliver a complete, well-tested system by December 22, the following items are intentionally excluded:

- **Physical IoT hardware and firmware:** Sensor readings are ingested through API endpoints and seed scripts rather than live LoRaWAN or cellular gateways.
- **External SMS or email gateways:** One-Time Passwords (OTP) are hashed and validated in the database, but displayed in a development demo banner or backend log instead of calling paid third-party messaging providers.
- **Billing and payment processing:** Citizens do not pay invoices or earn financial reward points in this scope.
- **Always-on background worker daemons:** Periodic checks (such as flagging offline sensors or escalating overdue tickets) are implemented as SQL Server stored procedures triggered on demand from the Admin or Dispatcher interface.
- **MVP API/GUI Deferred Endpoints:** While all 28 tables exist and are seeded in SQL Server, write CRUD for `fuel_log`, `vehicle_maintenance_order`, `employee`/`driver`/`facility_inspector` onboarding, and `collection_schedule` is deferred past the Dec 22 MVP. Read-only staff dropdowns, `dbo.vw_public_zone_schedules`, and truck `IN_PROGRESS` status guards remain in MVP. True SQL `DELETE` is exposed on `truck_stream_compatibility`, `route_bin_stop`, and unreferenced `SCHEDULED` `collection_trip` rows (`409 Conflict` when dependent rows exist), while master tables use soft deletes (`deleted_at`). See [docs/design/BACKEND_DECISIONS.md](./docs/design/BACKEND_DECISIONS.md).

---

## 2. System Modules

The 28 entities are organized into six cohesive modules:

1. **M1: Geography & Smart Bins (5 entities):** Regulatory waste codes, zones, waste streams, smart bins, and sensor readings.
2. **M2: Fleet & Workforce (7 entities):** Trucks, truck-to-stream compatibility, employees, drivers, facility inspectors, fuel logs, and vehicle maintenance orders.
3. **M3: Scheduling, Routes & Collection (5 entities):** Collection routes, ordered route stops, recurring schedules, executed trips, and bin-level pickup logs.
4. **M4: Recycling Center Operations (4 entities):** Recycling centers, scale-house intake loads, processing batches, and sorted material outputs.
5. **M5: Citizen Reports & Service Requests (3 entities):** Citizens, service requests (complaints and pickup requests), and request status history.
6. **M6: Accounts, OTP, Audit & Security (4 entities):** Application roles, user accounts, OTP verification challenges, and the audit log.

---

## 3. Stakeholders & Dual-Layer Access Control

The system separates **Application Roles** (used by the web interface) from **SQL Server Database Roles** (used to satisfy `#Bonus` database user control). Base tables in `dbo` are locked down for non-admin database roles; reporting and restricted operational access goes through governed **Views** and **Synonyms**.

### 3.1 Role Mapping Matrix

| Stakeholder | Application Role | SQL Server Login / User / DB Role | Permitted Operations & Objects |
| :--- | :--- | :--- | :--- |
| **System Admin** | `APP_ADMIN` | `login_wm_admin` / `usr_wm_admin` / `db_role_sys_admin` | Full CRUD on master and system tables; `SELECT` only on `audit_log` (inserts happen through triggers or service procedures). |
| **Operations Dispatcher** | `APP_DISPATCHER` | `login_wm_dispatch` / `usr_wm_dispatch` / `db_role_dispatcher` | CRUD on routes, schedules, trips, and service requests; `SELECT` on `dbo.vw_active_smart_bins`, `dbo.vw_active_fleet`, and `ops.syn_live_bin_status`. |
| **Collection Driver** | `APP_DRIVER` | `login_wm_driver` / `usr_wm_driver` / `db_role_field_driver` | `SELECT` on `dbo.vw_driver_assigned_stops`; `INSERT` and `UPDATE` restricted to `collection_trip` status and `trip_bin_pickup` records. |
| **Facility Inspector** | `APP_INSPECTOR` | `login_wm_inspector` / `usr_wm_inspector` / `db_role_facility_inspector` | CRUD on `intake_load`, `processing_batch`, and `processed_material_output`; `SELECT` on `dbo.vw_incoming_recycling_trips`. |
| **Environmental Analyst** | `APP_ANALYST` | `login_wm_analyst` / `usr_wm_analyst` / `db_role_env_analyst` | Read-only `SELECT` strictly through `dbo.vw_zone_waste_kpis`, `dbo.vw_recycling_efficiency_kpis`, and synonyms in `rpt`. Zero direct base-table access. |
| **Citizen** | `APP_CITIZEN` | `login_wm_citizen_app` / `usr_wm_citizen_app` / `db_role_citizen_portal` | `SELECT` on `dbo.vw_public_zone_schedules`; scoped `INSERT` and `SELECT` on `service_request` and `otp_verification`. |

### 3.2 Standardized Views & Synonyms

All 8 views live in `dbo` with ownership chaining (`dbo` owns both tables and views). Synonyms live in `rpt` and `ops` schemas.

| Object Name | Type | Underlying Source | Purpose |
| :--- | :--- | :--- | :--- |
| `dbo.vw_active_smart_bins` | View | `smart_bin`, `zone`, `waste_stream` | Active bins (`deleted_at IS NULL`) with latest fill level and status. |
| `dbo.vw_active_fleet` | View | `truck`, `truck_stream_compatibility` | Active trucks (`deleted_at IS NULL`) and supported waste streams. |
| `dbo.vw_public_zone_schedules` | View | `collection_schedule`, `collection_route`, `zone`, `waste_stream` | Public-facing pickup days and shifts per zone (no staff PII). |
| `dbo.vw_driver_assigned_stops` | View | `collection_trip`, `collection_route`, `route_bin_stop`, `smart_bin` | Ordered bin stops for assigned driver trips. |
| `dbo.vw_incoming_recycling_trips` | View | `collection_trip`, `collection_route`, `truck`, `waste_stream` | Completed or arriving divertible trips awaiting scale-house intake. |
| `dbo.vw_zone_waste_kpis` | View | `zone`, `collection_route`, `collection_trip`, `intake_load` | Aggregated tonnage and per-capita waste metrics by zone. |
| `dbo.vw_recycling_efficiency_kpis` | View | `recycling_center`, `intake_load`, `processing_batch`, `processed_material_output` | Facility-level recovery, rejection, and residue metrics (pre-aggregated to prevent join fan-out). |
| `dbo.vw_audit_trail_expanded` | View | `audit_log`, `user_account`, `role` | Human-readable audit log with actor email and role code. |
| `rpt.syn_zone_waste_kpis` | Synonym | `dbo.vw_zone_waste_kpis` | Clean reporting alias for Environmental Analysts. |
| `rpt.syn_recycling_efficiency` | Synonym | `dbo.vw_recycling_efficiency_kpis` | Clean reporting alias for recycling KPIs. |
| `ops.syn_live_bin_status` | Synonym | `dbo.vw_active_smart_bins` | Operational alias for dispatchers monitoring bin fill levels. |
| `ops.syn_active_fleet` | Synonym | `dbo.vw_active_fleet` | Operational alias for fleet dispatch. |

---

## 4. Functional Requirements

### M1: Geography & Smart Bins

- **FR-01:** Manage regulatory `waste_code` entries (List-of-Waste code, description, `is_hazardous`), geographic `zone` records (code, name, area in km², population), and `waste_stream` categories (`GEN`, `REC`, `ORG`, `BULKY`, `HAZ`) linked to `waste_code` with `is_divertible` and `is_hazmat_required` flags. Note that `waste_code.is_hazardous` captures regulatory classification, while `waste_stream.is_hazmat_required` governs whether hauling that stream requires a hazmat-certified driver.
- **FR-02:** Register and update `smart_bin` assets linked to one zone and one waste stream, including calibration depths (`empty_depth_cm > full_depth_cm >= 3.0`) and an alert threshold (default 80%).
- **FR-03:** Ingest `bin_sensor_reading` records, compute clamped fill percentage rounded to 2 decimal places (`DECIMAL(5,2)`) using `round(clamp(((empty_depth_cm - measured_distance_cm) / (empty_depth_cm - full_depth_cm)) * 100, 0, 100), 2)`, update `smart_bin.current_fill_pct` and `last_reading_at`, and automatically set bin status to `ALERT_FULL` (>= threshold) or `OVERFLOWING` (>= 95.00%).
- **FR-04:** Flag bins as `MAINTENANCE` when temperature >= 60 °C, battery < 15%, or tilt is detected, and flag `SENSOR_OFFLINE` via a health-check stored procedure when no reading arrives for more than 24 hours. On reading ingestion, enforce status precedence `MAINTENANCE > OVERFLOWING > ALERT_FULL > ACTIVE`; a valid reading clears `SENSOR_OFFLINE`, and `RETIRED` bins are never auto-reactivated.

### M2: Fleet & Workforce

- **FR-05:** Register `truck` records (plate number, truck type, payload capacity, tare weight, compaction ratio) and map allowed waste streams in `truck_stream_compatibility`.
- **FR-06:** Record `fuel_log` refueling transactions (odometer, liters dispensed, unit price, persisted `total_cost_egp`) and `vehicle_maintenance_order` work orders (`PM`, `CORRECTIVE`, `INSPECTION`) to support collection-efficiency reporting and workshop tracking. Block transitioning a truck to `MAINTENANCE` or `RETIRED` while it is assigned to an `IN_PROGRESS` collection trip.
- **FR-07:** Onboard `employee` records with partial, disjoint EER specialization into `driver` (license number, class, expiry date, `is_hazmat_certified`) or `facility_inspector` (assigned recycling center, certification code). Staff without subtype-specific attributes (such as mechanics, dispatchers, and admins) remain base `employee` rows identified by `role_discriminator`.
- **FR-08:** Prevent assigning a driver to a trip if their license is expired, their account is inactive, or the route's waste stream requires hazardous certification (`is_hazmat_required = 1`) that the driver lacks.

### M3: Scheduling, Routes & Collection

- **FR-09:** Create `collection_route` templates scoped to one zone and one waste stream, with ordered `route_bin_stop` entries. All stops on a route must belong to that route's zone and waste stream.
- **FR-10:** Define recurring `collection_schedule` entries (day of week, shift start/end, effective date range) for each route.
- **FR-11:** Dispatch a `collection_trip` after verifying truck availability, truck-to-stream compatibility, driver eligibility, and no overlapping active trips for that truck or driver.
- **FR-12:** Allow drivers to log `trip_bin_pickup` outcomes (`COLLECTED`, `SKIPPED_LOW_FILL`, `BLOCKED`, `NOT_OUT`, `MISSED`). Logging `COLLECTED` resets `smart_bin.current_fill_pct` to `0.00` and transitions `ALERT_FULL`/`OVERFLOWING` back to `ACTIVE` (preserving `MAINTENANCE`, `SENSOR_OFFLINE`, and `RETIRED`); logging `BLOCKED`, `NOT_OUT`, or `MISSED` requires both an `exception_reason` and `proof_photo_url`.
- **FR-13:** Support ad-hoc recovery trips (`schedule_id IS NULL`) to clear missed pickups or overflowing bins outside the regular timetable.

### M4: Recycling Center Operations

- **FR-14:** Manage `recycling_center` facilities (clean sorting facility, single-stream facility, composting plant, transfer station) with daily capacity and `max_contamination_pct`.
- **FR-15:** Record scale-house `intake_load` tickets (`gross_weight_kg > tare_weight_kg >= 0`) for arriving trips. If `has_prohibitive_item = 1` or `contamination_pct > max_contamination_pct`, automatically set `inspection_decision = 'FULL_REJECT'`, `rejected_weight_kg = net_weight_kg`, and `batch_id = NULL`.
- **FR-16:** Group accepted intake loads from the same facility into a `processing_batch` (`OPEN -> SORTING -> COMPLETED`).
- **FR-17:** Record `processed_material_output` lines (material grade, disposition type: `RECYCLED_SALE`, `COMPOSTING`, or `LANDFILL_RESIDUE`, weight, purity). Before completing a batch, total output weight must not exceed total accepted intake weight (`SUM(output_weight_kg) <= SUM(accepted_weight_kg)`).

### M5: Citizen Reports & Service Requests

- **FR-18:** Allow citizens to submit `service_request` tickets (missed pickup, overflowing bin, damaged bin, illegal dumping, bulky pickup). Automatically assign default priority by category (`OVERFLOW` -> `P1_URGENT` = 4h, `MISSED_PICKUP` / `DAMAGED_BIN` -> `P2_HIGH` = 24h, `ILLEGAL_DUMP` -> `P3_STANDARD` = 48h, `BULKY_PICKUP` / `OTHER` -> `P4_LOW` = 120h), allow dispatcher priority override, and compute persisted `sla_due_at`.
- **FR-19:** Support linking duplicate reports to an existing parent ticket via `duplicate_of_request_id` so field work is not duplicated.
- **FR-20:** Allow dispatchers to assign tickets to employees, update status (`OPEN`, `ASSIGNED`, `IN_PROGRESS`, `ON_HOLD`, `RESOLVED`, `CLOSED`, `CANCELLED`), and require non-empty `resolution_notes` upon resolution or closure. SLA clock pausing is intentionally omitted so `sla_due_at` and `is_sla_met` remain deterministic `PERSISTED` computed columns (see `BR-05`).
- **FR-21:** Append every status change to `request_status_history` and flag overdue open tickets (`is_escalated = 1`) via an on-demand SLA check stored procedure.

### M6: Accounts, OTP, Audit & Security

- **FR-22:** Support atomic citizen self-registration (`POST /auth/register`, creating `user_account` + `citizen` with `APP_CITIZEN`; staff accounts remain admin-managed) and login using PBKDF2-HMAC-SHA256 salted password hashes (minimum 8 characters, lockout for 15 minutes after 10 consecutive failed login attempts) issuing HS256 JWT tokens.
- **FR-23:** Generate single-use, 6-digit salted SHA-256 hashed `otp_verification` challenges with a 5-minute expiry and a maximum of 5 verification attempts via standalone `/auth/otp/request` and `/auth/otp/verify` endpoints (`demo_otp` returned and logged when `APP_ENV=development`). Creating a new OTP invalidates prior unused OTPs for the same user and purpose.
- **FR-24:** Record `audit_log` entries for privileged mutations (`INSERT`, `UPDATE`, `DELETE`) across core domain and account tables, capturing actor ID, table name, record key, timestamp, and before/after JSON payloads.

---

## 5. Business Rules & Normalization Notes

To keep the schema strictly in Third Normal Form (3NF) and avoid artificial filler tables, the design enforces these rules. *(Citation note: `docs/business-requirements.md` §4 uses `BR-01..BR-06` for business requirements, while this section uses `BR-01..BR-08` for database business rules. Always cite the file and section when referencing `BR-xx`.)*

- **BR-01 (No 1:1 Attribute Splitting):** Never split attributes of one entity into a second 1:1 table unless modeling a true Supertype/Subtype hierarchy (`employee` into `driver` and `facility_inspector`).
- **BR-02 (No Trivial Status Lookup Tables):** Simple enumerations (such as bin status, trip status, or ticket priority) use SQL Server `CHECK` constraints instead of extra lookup tables.
- **BR-03 (Single Stream per Route and Trip):** Because `FR-09` locks each `collection_route` (and therefore `collection_trip`) to a single `waste_stream`, `intake_load` does **not** store a duplicate `waste_stream_id` column (which would create a transitive dependency). The load's waste stream is derived through `collection_trip -> collection_route -> waste_stream`. Even if a truck has `truck_type = 'SPLIT_BODY'`, each dispatched trip handles one stream under this rule.
- **BR-04 (Clean Soft Deletes & Filtered Uniqueness):** Master tables (`waste_code`, `zone`, `waste_stream`, `smart_bin`, `truck`, `employee`, `collection_route`, `collection_schedule`, `recycling_center`, `citizen`, `user_account`) use a single nullable `deleted_at DATETIME2(0)` column rather than pairing `is_deleted` and `deleted_at`. Uniqueness is enforced via filtered unique indexes (`WHERE deleted_at IS NULL`). Both `employee.user_account_id` and `citizen.user_account_id` are nullable 1:1 links enforced with `WHERE user_account_id IS NOT NULL AND deleted_at IS NULL` (because SQL Server treats two `NULL`s as equal in a plain `UNIQUE` constraint). On `smart_bin`, uniqueness relies on `bin_code` rather than GPS coordinates (no unique index on `(location_lat, location_lng)` so co-located bins of different streams can share a station); a plain non-unique index on `(location_lat, location_lng)` supports map queries.
- **BR-05 (Persisted Computed Columns):** Five in-row derived columns are stored as SQL Server `PERSISTED` computed columns (each referencing base columns directly, never another computed column, as SQL Server requires):
  - `intake_load.net_weight_kg` (`gross_weight_kg - tare_weight_kg`) and `accepted_weight_kg` (`gross_weight_kg - tare_weight_kg - rejected_weight_kg`).
  - `fuel_log.total_cost_egp` (`CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2))`).
  - `service_request.sla_due_at` (`DATEADD(hour, CASE priority ..., submitted_at)`) and `is_sla_met` (inlining the same expression, returning `NULL` while `resolved_at IS NULL` so open tickets are not counted as missed).
- **BR-06 (Documented Operational Snapshot Caches):** Three fields (`smart_bin.current_fill_pct`, `smart_bin.last_reading_at`, and `collection_trip.total_collected_kg`) are intentional read-performance caches updated alongside their detail logs (`bin_sensor_reading` and `intake_load`).
- **BR-07 (Immutable Operational History & Delete Rules):** `bin_sensor_reading`, `processed_material_output`, `trip_bin_pickup`, `intake_load`, `request_status_history`, and `audit_log` are append-only/historical records and must not be hard-deleted. Their foreign keys use **`ON DELETE NO ACTION`** (master tables use soft deletes, logs are immutable, and `NO ACTION` prevents accidental history wipeout and SQL Server multiple-cascade-path errors). `otp_verification` keeps **`ON DELETE CASCADE`** because OTP rows are ephemeral 5-minute security challenges rather than long-term audit history.
- **BR-08 (Data Governance & PII Protection):**
  - *Data minimization:* `national_id` is intentionally omitted from `employee` and `citizen` because no functional requirement or analytical report depends on it. Splitting it into a 1:1 PII table inside the same database would violate `BR-01` without creating a real credential or network boundary. If required in a future production phase, it should live in an isolated identity vault or use SQL Server **Always Encrypted** / salted hashing.
  - *Citizen identification:* `citizen.phone` remains nullable and non-unique because phone numbers are frequently shared, reassigned, and recycled across different individuals over time. `citizen` uses surrogate `citizen_id` as its sole candidate key. To keep `service_request.citizen_id` `NOT NULL` (total participation) for dispatched or anonymous phone reports, a reserved sentinel row (`citizen_id = 0`, seeded via `SET IDENTITY_INSERT dbo.citizen ON` in `05_seed/`) represents anonymous citizen reports (excluded from per-citizen rankings/counts where appropriate).
  - *Dynamic Data Masking:* Remaining contact and payroll PII uses SQL Server Dynamic Data Masking (`MASKED WITH (FUNCTION = 'email()')` on `email`, `MASKED WITH (FUNCTION = 'partial(2,"XXXXXX",2)')` on `phone`, and `MASKED WITH (FUNCTION = 'default()')` on `salary_egp`) in `01_ddl/`. `UNMASK` is restricted to `db_role_sys_admin` and the FastAPI service user (and `db_role_dispatcher` where contact lookup is needed). *(Portability note: DDM is natively supported on both local SQL Server 2016+ and Azure SQL Database; column-level `GRANT UNMASK ON dbo.citizen(phone)` requires SQL Server 2022 or Azure SQL, while SQL Server 2019 supports database-wide `GRANT UNMASK`.)*

---

## 6. Standardized KPIs & Analytical Reports (R#4)

All KPI formulas follow **sum-before-divide** aggregation and guard against division by zero with `NULLIF(..., 0)`.

### 6.1 Core KPI Definitions

- **Net Recycling Rate (%):** `(Total RECYCLED_SALE Output kg / Total Collected Waste kg) * 100`
- **Waste Diversion Rate (%):** `((Total RECYCLED_SALE Output kg + Total COMPOSTING Output kg) / Total Collected Waste kg) * 100`
- **Facility Processing Recovery Rate (%):** `((Total RECYCLED_SALE Output kg + Total COMPOSTING Output kg) / Total Accepted Intake kg) * 100`
- **Inbound Rejection Rate (%):** `(Total Rejected Weight kg / Total Inbound Net Weight kg) * 100`
- **Route Completion Rate (%):** `(Collected Stops / (Total Planned Stops - SKIPPED_LOW_FILL Stops)) * 100`
- **Truck Payload Utilization (%):** `(Total Net Collected Weight kg / Truck Max Payload kg) * 100`
- **Per-Capita Daily Waste (kg/person/day):** `Total Zone Collected kg / (Zone Population * Days in Period)`
- **On-Time SLA Compliance Rate (%):** `(Resolved Requests with is_sla_met = 1 / Total Resolved Requests) * 100`

### 6.2 Analytical Report Catalog (Pre-SQL Relational Algebra & Elmasri Ch. 18–19 Ready)

Each report below is designed to be expressed first in Relational Algebra, optimized using Elmasri & Navathe Chapter 19 heuristics, and verified with SQL Server Chapter 18 indexes and execution plans.

| Report ID | Report Title | Key SQL Constructs Exercised | Join-Safety Note |
| :--- | :--- | :--- | :--- |
| **RPT-01** | Zone-Wise Waste Generation & Per-Capita Statistics | 4-table equi-join, `GROUP BY`, `HAVING` | Standard many-to-one aggregation along `zone -> route -> trip`. |
| **RPT-02** | Facility Net Recycling, Diversion & Residue Scorecard | 5-table join, `GROUP BY`, `HAVING`, scalar subquery | **Pre-aggregate `intake_load` and `processed_material_output` by `batch_id` before joining** to avoid `N x M` row multiplication. |
| **RPT-03** | Route Collection Efficiency & Payload Utilization | 5-table join + `LEFT OUTER JOIN`, `GROUP BY`, `HAVING` | Excludes `SKIPPED_LOW_FILL` from denominator. |
| **RPT-04** | Planned vs. Actual Bin Pickup Gap Audit | 5-table join, **`EXCEPT`** set difference | Compares planned `route_bin_stop` bins against logged `trip_bin_pickup` bins on completed trips. |
| **RPT-05** | Hotspot Zones: High Contamination & High Complaints | 5-table join, **`INTERSECT`**, `GROUP BY`, `HAVING` | Intersects zones exceeding 20% contamination with zones having >= 25 open/recent requests. |
| **RPT-06** | Unified Critical Exception Feed | 4-table join, **`UNION`**, correlated `MAX` subquery | Combines overflowing/tilted bins with `P1_URGENT` or escalated service requests. |
| **RPT-07** | Underperforming Trucks & Drivers vs. Fleet Average | 5-table join (including `driver` subtype), nested aggregate subquery | Identifies trucks/drivers whose missed-pickup rate exceeds the fleet average. |
| **RPT-08** | Eligible Hazardous-Certified Fleet with Zero Rejections | 6-table join, **`EXISTS`** and **`NOT EXISTS`** | Verifies valid hazardous certification and zero full rejections in the last 90 days. |
| **RPT-09** | Citizen 311 SLA Compliance & Escalation Bottlenecks | 5-table join + `LEFT OUTER JOIN`, `GROUP BY`, `HAVING` | **Pre-aggregate `request_status_history` by `request_id`** before joining `service_request` so request counts are never inflated. |
| **RPT-10** | Security, OTP Anomaly & Privileged Audit Summary | 4-table join + **`LEFT OUTER JOIN`**, `GROUP BY`, `HAVING` | **Pre-aggregate `otp_verification` and `audit_log` separately by `user_account_id`** so zero-audit OTP abusers are preserved without `N x M` fan-out. |

---

## 7. Non-Functional Requirements

- **NFR-01 (Data Integrity):** All relationships enforce foreign keys, domain checks use `CHECK` constraints, and multi-step workflows (such as batch completion or trip pickup logging) execute inside explicit ACID transactions.
- **NFR-02 (Auditability & History):** Master records use soft deletes (`deleted_at`), and operational/security logs are append-only.
- **NFR-03 (Security & Privacy):** Passwords are stored as salted hashes, OTPs are stored as salted hashes with 5-minute TTL and attempt limits, statutory `national_id` PII is omitted, remaining PII (`email`, `phone`, `salary_egp`) is protected by SQL Server Dynamic Data Masking (`MASKED WITH`), and SQL Server database roles enforce least-privilege access.
- **NFR-04 (Query Performance):** Composite B+-tree indexes with `INCLUDE` covering columns support all 10 analytical reports without full table scans on large transactional tables.
- **NFR-05 (Usability):** The React + Vite web interface provides clear CRUD forms, validation feedback, and role-based navigation covering every core entity.

---

## 8. Audited 28-Entity Catalog (R#2 & R#3 Baseline)

This table summarizes the frozen 28-entity baseline (the original 25 plus 3 operational additions: `waste_code`, `fuel_log`, and `vehicle_maintenance_order`, keeping the design under the 30-entity ceiling; `fee_payment` and `notification` were intentionally excluded per Section 1.3). For full column types, nullability, and `CHECK` constraints, see [docs/design/12_entity_catalog_28.md](./docs/design/12_entity_catalog_28.md).

| # | Entity Name | Module | Entity Type | Primary Key & Key Foreign Keys | Core Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `waste_code` | M1 | Strong | PK: `waste_code_id` | Regulatory List-of-Waste classification code and hazard flag (`is_hazardous`). |
| 2 | `zone` | M1 | Strong | PK: `zone_id` | Municipal geographic district with area and population for per-capita reporting. |
| 3 | `waste_stream` | M1 | Strong | PK: `waste_stream_id`; FK: `waste_code_id` | Waste category (General, Recyclable, Organic, Bulky, Hazardous) with diversion and transport hazard flags. |
| 4 | `smart_bin` | M1 | Strong | PK: `bin_id`; FK: `zone_id`, `waste_stream_id` | Physical waste container with calibration depths, fill threshold, and cached latest fill status. |
| 5 | `bin_sensor_reading` | M1 | Weak | PK: `(bin_id, reading_at)`; FK: `bin_id` | Append-only time-series sensor telemetry dependent on `smart_bin`. |
| 6 | `truck` | M2 | Strong | PK: `truck_id` | Collection vehicle asset with plate number, body type, payload capacity, and tare weight. |
| 7 | `truck_stream_compatibility` | M2 | Associative | PK: `(truck_id, waste_stream_id)` | Resolves many-to-many compatibility between trucks and waste streams. |
| 8 | `employee` | M2 | Strong | PK: `employee_id`; FK: `user_account_id` (nullable, filtered unique) | Supertype for municipal staff. |
| 9 | `driver` | M2 | Subtype | PK/FK: `employee_id` | Disjoint subtype of `employee` holding driver license class, expiry, and hazardous certification. |
| 10 | `facility_inspector` | M2 | Subtype | PK/FK: `employee_id`; FK: `center_id` | Disjoint subtype of `employee` certified for scale-house and batch inspection at a center. |
| 11 | `fuel_log` | M2 | Strong | PK: `fuel_log_id`; FK: `truck_id`, `driver_id` | Refueling transaction log supporting fleet efficiency reporting. |
| 12 | `vehicle_maintenance_order` | M2 | Strong | PK: `maintenance_order_id`; FK: `truck_id`, `mechanic_id` (nullable) | Workshop preventive maintenance and repair work order for a truck. |
| 13 | `collection_route` | M3 | Strong | PK: `route_id`; FK: `zone_id`, `waste_stream_id` | Planned route template scoped to one zone and one waste stream. |
| 14 | `route_bin_stop` | M3 | Associative | PK: `(route_id, bin_id)` | Ordered planned stop sequence linking smart bins to a collection route. |
| 15 | `collection_schedule` | M3 | Strong | PK: `schedule_id`; FK: `route_id` | Recurring weekly/shift timetable for a collection route. |
| 16 | `collection_trip` | M3 | Strong | PK: `trip_id`; FK: `route_id`, `schedule_id` (nullable), `truck_id`, `driver_id` | Actual executed collection run (routine or ad-hoc recovery). |
| 17 | `trip_bin_pickup` | M3 | Associative | PK: `(trip_id, bin_id)` | Actual bin-level pickup outcome, pre-fill percentage, and exception evidence per trip. |
| 18 | `recycling_center` | M4 | Strong | PK: `center_id`; FK: `zone_id` | Material recovery, composting, or transfer facility with daily capacity and contamination limit. |
| 19 | `intake_load` | M4 | Strong | PK: `intake_load_id`; FK: `trip_id`, `center_id`, `inspector_id`, `batch_id` (nullable) | Scale-house weighing ticket with gross/tare/net weights and contamination decision. |
| 20 | `processing_batch` | M4 | Strong | PK: `batch_id`; FK: `center_id`, `inspector_id` | Sorting production run grouping accepted intake loads at one facility. |
| 21 | `processed_material_output` | M4 | Weak | PK: `(batch_id, output_line_no)`; FK: `batch_id` | Mass-balanced sorted commodity, compost, or landfill residue output dependent on `processing_batch`. |
| 22 | `citizen` | M5 | Strong | PK: `citizen_id`; FK: `user_account_id` (nullable, filtered unique), `zone_id` | Registered resident profile for submitting complaints and pickup requests. |
| 23 | `service_request` | M5 | Strong | PK: `request_id`; FK: `citizen_id`, `zone_id`, `bin_id` (nullable), `assigned_employee_id` (nullable), `duplicate_of_request_id` (nullable) | Citizen complaint or service request with priority lane, persisted SLA deadline, escalation flag, and duplicate linking. |
| 24 | `request_status_history` | M5 | Weak | PK: `(request_id, history_seq_no)`; FK: `request_id`, `actor_user_id` | Immutable audit trail of status transitions on a service request. |
| 25 | `role` | M6 | Strong | PK: `role_id` | Application RBAC role catalog (`APP_ADMIN`, `APP_DISPATCHER`, etc.). |
| 26 | `user_account` | M6 | Strong | PK: `user_account_id`; FK: `role_id` | Authentication identity with password hash, status, failed login counter, and lockout timestamp. |
| 27 | `otp_verification` | M6 | Weak | PK: `(user_account_id, otp_seq_no)`; FK: `user_account_id` | Single-use hashed OTP verification challenge dependent on `user_account`. |
| 28 | `audit_log` | M6 | Strong | PK: `audit_log_id`; FK: `user_account_id` (nullable) | Append-only audit log of data mutations and privileged actions. |

**Structural Totals:** 19 Strong, 4 Weak, 3 Associative, 2 Subtype = **28 Entities** (25 entity boxes + 3 M:N relationship diamonds in the Chen ERD).
