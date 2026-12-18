# Scope Comparison: 25-Entity vs. 72-Entity Research Models

> **Project:** Waste Management & Recycling System  
> **Course:** CNC314 Database Systems, Mini-Project (Fall 2026)  
> **Purpose:** Document the scope boundary chosen for the database design, the risks avoided, and the limitations of the 25-entity model compared to the 72-entity model.  
> **Reference Documents:**
> - [Mini- Project Specs 2026.pdf](./Mini-%20Project%20Specs%202026.pdf)
> - [SRS.md](../SRS.md)
> - [ARCHITECTURE.md](../ARCHITECTURE.md)
> - [25-Entity Incoming Research](../_incoming/research-25-entities/Waste%20Management%20SRS%20Architecture-25.md)
> - [72-Entity Incoming Research](../_incoming/research-72-entities/Waste%20Management%20Database%20SRS-72.md)

---

## 1. Summary

Two candidate requirements documents were reviewed during initial analysis: a 25-entity model (21 domain tables and 4 system tables) and a 72-entity model (64 domain tables and 8 system tables, with 11 optional tables marked for removal to form a 61-entity version).

The two documents target different scales:

- **25-Entity Model:** Focuses on the core municipal workflow requested in the course brief. It is sized for a 5-student group working on a 6-day schedule (December 16 to December 22, 2026) and includes more completed verification work in the draft itself, such as all 10 Relational Algebra queries, a worked numerical check for the KPI formulas, and a check confirming there are no circular foreign-key references.
- **72-Entity Model:** Targets a full city-wide enterprise system covering extra areas such as depot yards, fuel logs, repair workshops, material sales to buyers, landfill capacity tracking, greenhouse-gas calculations, and citizen reward points. It covers more real-world waste-management detail, but it is less complete as an immediately buildable database specification (only 1 of 15 Relational Algebra queries is written out, and circular foreign-key links are present) and is too large for the course timeline and deliverable rules.

| Evaluation Context | 25-Entity Model | 72-Entity Model |
| :--- | :---: | :---: |
| **Course Mini-Project** (5 students, 6 days, A3 ERD, all-or-nothing bonus, lab defense) | **8.8 / 10** | **5.8 / 10** |
| **Enterprise Production Blueprint** (long-term city deployment) | **6.9 / 10** | **8.4 / 10** (9.1 before deducting spec defects) |
| **Software Engineering Score** (unweighted average, 7 criteria) | **8.3 / 10** | **7.0 / 10** |
| **Business Analysis Score** (unweighted average, 7 criteria) | **7.2 / 10** | **8.0 / 10** |

The adopted [SRS.md](../SRS.md) started from the 25-entity scope and corrected several errors found in the incoming draft. During ERD finalization (December 17–18, 2026), the team finalized the baseline at **28 entities** (still under the 30-entity ceiling, a poll that was announced in previous week) by adding `waste_code`, `fuel_log`, and `vehicle_maintenance_order`, while keeping `fee_payment` and `notification` excluded per `SRS.md` §1.3. Duplicate ticket linking (`duplicate_of_request_id`) was kept; SLA clock pausing (`is_sla_clock_paused`) was dropped so `sla_due_at` and `is_sla_met` stay deterministic `PERSISTED` computed columns.

---

## 2. Quantitative Comparison

| Parameter | 25-Entity Research | 72-Entity Research | Difference |
| :--- | :--- | :--- | :--- |
| **Total Entities** | 25 (21 domain, 4 system) | 72 (64 domain, 8 system); 61 trimmed | +47 (2.88x) |
| **Target Entity Range** | 17 to 26 | 60 to 72 | N/A |
| **Modules / Clusters** | 6 (`M1` to `M6`) | 8 (`C1` to `C8`) | +2 |
| **Entity Types** | 16 strong, 4 weak, 3 associative, 2 subtype | 52 strong, 7 weak, 4 associative, 9 subtype | +7 subtypes |
| **Inheritance Hierarchies** | 1 (Employee) | 4 (Employee, Facility, CustomerAccount, ServiceTicket) | +3 |
| **User Roles** | 6 | 10 | +4 |
| **SQL Server Schemas** | 3 (`dbo`, `rpt`, `ops`) | 12 (split by domain, reporting, and portal) | +9 |
| **Functional Requirements** | 26 | 31 | +5 |
| **Business Rules** | 18 | 20 | +2 |
| **Non-Functional Requirements** | 8 | 8 | 0 |
| **Analytical Reports** | 10 (`RPT-01` to `RPT-10`) | 15 (`RPT-01` to `RPT-15`) | +5 |
| **Relational Algebra Written** | 10 of 10 (100%) | 1 of 15 (6.7%, `RPT-09` only) | -9 queries |
| **Entities Used in Reports** | 23 of 25 (92.0%) | 60 of 72 (83.3%) | -8.7 percentage points |
| **Worked KPI Number Check** | Yes (5-trip sample dataset) | No (one short text example) | N/A |
| **Circular Foreign-Key Check** | Yes (1 connected graph, 0 cycles) | No (contains circular links) | N/A |
| **Estimated Data Dictionary Rows** | ~200 to 250 attributes | ~575 to 720 attributes | ~2.9x |
| **Draft Length** | ~11,650 words (104 KB) | ~13,680 words (119 KB) | +17% |

---

## 3. Domain-by-Domain Breakdown

| Domain Area | 25-Entity Count | 72-Entity Count | Added Tables / Scope in 72-Entity Model |
| :--- | :---: | :---: | :--- |
| **Geography & Waste Types** | 2 | 4 | Adds top-level `District` and physical curbside pickup points (`CollectionPoint`) with street width and pickup side. |
| **Smart Bins & Sensors** | 2 | 7 | Separates bin catalog specs, detachable IoT sensors (for swaps and repairs), alert threshold rules, saved alert events, and bin repair logs. |
| **Fleet & Depots** | 2 | 7 | Adds depot yards, truck catalog specs, sealed truck compartments, daily pre-trip safety checks, fuel logs, and vehicle repair orders. |
| **Workforce & Shifts** | 3 | 7 | Adds `FieldTechnician` subtype, a many-to-many certifications catalog with training hours, and shift attendance/overtime tracking. |
| **Scheduling, Routes & Trips** | 5 | 8 | Adds an exception-code rules table, mid-route breakdown logs, route reassignment logs, and parent-trip links for recovery runs. |
| **Facilities, Recycling & Disposal** | 4 | 16 | Adds landfill sites (airspace, gas capture), inter-facility transfer manifests, standardized commodity grades, separate rejection/sorting/baling stages, quality-check quarantine, bale warehouse inventory, and buyer sales tables. |
| **Citizens, Customers & 311** | 3 | 12 | Splits residential and commercial accounts, adds a two-tier SLA catalog, splits complaints from service requests, adds field inspections and work orders, and adds recycling reward points. |
| **Environmental Governance** | 0 | 3 | Adds emission factors (EPA WARM v16), zone/district targets, and regulatory compliance audits. |
| **Auth, Audit & Notifications** | 4 | 8 | Adds fine-grained permissions (`AppPermission`, `RolePermission`), server-side user sessions (`UserSession`), and a notification dispatch log. |

---

## 4. Covered and Uncovered Gaps

### 4.1 Included in 72, Omitted from 25 (47-Entity Gap)

1. **Post-sorting recycling and sales:** Baling runs, quality-check grading (ISRI standards), warehouse bale lots, buyer profiles, and outbound sales shipments.
2. **Landfills and transfer manifests:** Tracking remaining landfill airspace and hauling bulk waste or rejected loads between transfer stations, recycling centers, and landfills.
3. **Multi-compartment truck runs:** Logging which sealed compartment of a split-body truck received a bin, and allowing one trip to weigh in multiple times if one compartment fills early.
4. **Mid-route breakdown recovery:** Recording a truck breakdown and splitting its remaining stops across one or more relief trucks.
5. **Fleet and bin maintenance costs:** Depot yards, fuel purchases, vehicle workshop orders, bin repair records, and general field work orders.
6. **Hardware lifecycle and catalogs:** Separate catalog tables for bin models and truck models, plus tracking sensors separately from physical bins when a sensor is replaced.
7. **Safety and staff compliance:** Daily pre-trip vehicle safety inspections, multiple staff certifications with renewal tracking, and shift attendance with overtime limits.
8. **Commercial accounts and citizen incentives:** Business/commercial customers, anonymous reporting, and Pay-As-You-Throw (PAYT) reward point ledgers.
9. **Carbon and compliance reporting:** Greenhouse-gas emission factors, annual environmental targets, and formal facility/depot compliance audits.
10. **Extra security and messaging tables:** Separate permission tables, server-side session timeout tracking, row-level security filters, and a notification delivery log.

### 4.2 Included in 25, Omitted from 72

1. **Complete Relational Algebra:** Writes formal Relational Algebra for all 10 reports; the 72-entity draft only writes 1 (`RPT-09`).
2. **Worked numerical KPI verification:** Tests its formulas against a small synthetic dataset (5 trips, 3 intake loads, 2 batches, and 1 empty zone). This shows how counting raw incoming weight inflates the recycling rate (46.56% vs. the actual 16.03% net rate) and checks that `NULLIF` prevents divide-by-zero errors.
3. **Formal cycle check:** Verifies that all 25 tables form one connected graph with zero circular foreign-key paths, allowing DDL scripts to run in a single top-to-bottom order.
4. **Reusable unique values with soft deletes:** Specifies SQL Server filtered unique indexes (`WHERE DeletedAt IS NULL`) so retired emails, license plates, or bin codes can be reused later. The 72-entity draft bans hard deletes without addressing unique-constraint reuse.
5. **Privacy erasure rule:** Distinguishes keeping operational history from deleting expired OTP codes and anonymizing citizen personal details on request.
6. **Dynamic-skip adjustment in route KPIs:** Excludes bins intentionally skipped for low fill levels (`Skipped_LowFill`) from the route completion denominator so skipped low-fill bins are not counted as missed.
7. **Sensor calibration formula:** Includes empty-depth and full-depth calibration (accounting for a 3 cm sensor blind zone) and a 24-hour offline sensor rule.
8. **Role-by-table CRUD matrix:** Provides a single table listing Create, Read, Update, and Delete access per role and entity group.

### 4.3 Missing from Both Models

1. **Physical SQL DDL:** Neither research document includes exact `CREATE TABLE` scripts, column lengths, or concrete data types for every column.
2. **Concurrency and locking rules:** Neither defines transaction isolation levels (for example, to prevent double-booking a truck or handling two simultaneous OTP submissions).
3. **Collection crew beyond the driver:** Both assign only one driver per trip and do not model extra loader/helper crew members on rear-loading trucks.
4. **Full billing and accounting:** The 25-entity model excludes money completely. The 72-entity model stores isolated fees, quotes, and sale totals, but lacks full invoice, payment, and accounting tables.
5. **Continuous GPS tracking:** Neither stores live, high-frequency vehicle location breadcrumbs.
6. **Waste composition audit table:** Neither provides a dedicated table for periodic composition audits (the 72-entity draft stores them informally inside `ComplianceAudit`).
7. **Routing solver and external API contracts:** Neither specifies the route-optimization algorithm or external interface formats (sensor gateways, weighbridge hardware, or SMS/email providers).
8. **Telemetry archiving and partitioning:** Neither defines a concrete SQL Server partitioning or old-data archiving setup for large sensor-reading tables.
9. **Multi-language support:** Neither specifies localization or right-to-left interface requirements.

---

## 5. Defects Found in the Incoming Drafts

### 5.1 Defects in the 25-Entity Draft (and Status in `SRS.md`)

| Issue | Severity | Status in `SRS.md` |
| :--- | :---: | :--- |
| `IntakeLoad` stores `WasteStreamID` even though a trip's route already fixes one waste stream (redundant foreign key). | Medium | Fixed (`BR-03` removes it) |
| Stores both `IsDeleted` and `DeletedAt` without a check constraint keeping them in sync. | Low | Fixed (`BR-04` uses only `deleted_at`) |
| `AcceptedWeightKg` references the computed column `NetWeightKg`, which SQL Server does not allow directly. | Medium | Fixed (`BR-05` writes the full formula) |
| `RPT-02`, `RPT-09`, and `RPT-10` join multiple one-to-many child tables directly, causing row multiplication (join fan-out) in totals and counts. `RPT-10` also uses an inner join in its algebra instead of an outer join. | High | Fixed (Section 6.2 pre-aggregates child tables first and uses outer joins) |
| Cached fields (`CurrentFillPct`, `LastReadingAt`, `TotalCollectedKg`) are used without explicitly documenting them as denormalized caches. | Low | Fixed (`BR-06` documents them) |
| Missing `DuplicateOfRequestID` and SLA clock-pause flag in the catalog. | Low | Fixed (`FR-19` and `FR-20` add both) |
| Inconsistent view count in Section 3 (text mentions 6 views, while tables reference 9 view names). | Low | Fixed (`SRS.md` standardizes on 8 views) |
| `TruckStreamCompatibility` supports split-body trucks, yet `FR-09` restricts every route and trip to a single waste stream. | Medium | Open (documented below as a scope limit) |
| `RecyclingCenter` does not include a `Landfill` type, leaving general-refuse final weighing outside `IntakeLoad`. | Medium | Open (documented below as a scope limit) |

### 5.2 Defects in the 72-Entity Draft

| Issue | Severity | Impact |
| :--- | :---: | :--- |
| No circular-dependency check. Contains cross-cluster loops (`C1` and `C3`, `C3` and `C4`, `C4` and `C6`) and two-way links such as `BinMaintenanceRecord` and `FieldWorkOrder`. | High | Requires extra `ALTER TABLE` steps and careful `NO ACTION` foreign keys to avoid SQL Server cascade-path errors. |
| Claims removing the 11 optional entities breaks no workflows, KPIs, or reports. In practice, removing them breaks `RPT-05`, `RPT-07`, `RPT-08`, `RPT-13`, `RPT-15`, and the Capture Rate KPI. | High | Creates broken traceability if the trimmed 61-entity version is used. |
| 14 of 15 Relational Algebra expressions are missing. | Medium | Leaves most of the algebra work undone for Deliverable `R#4`. |
| Several repeated/transitive foreign keys (for example, `RouteTemplate` stores both schedule and zone; `CustomerAccount` stores both collection point and zone). | Medium | Requires extra triggers or composite keys to keep parent-child values consistent. |
| No filtered unique index strategy for deactivated records. | Medium | Can block reusing emails, plate numbers, or RFID tags after deactivation. |
| Minor cardinality mismatch (`MRFIntakeBatch` lists `0..1:1` to `WeighbridgeTicket`, while `WeighbridgeTicket` lists `1:N`). | Low | Causes ambiguity during relational mapping. |

---

## 6. Ratings

Scores are on a 1 to 10 scale and evaluate the original incoming research drafts.

### 6.1 Software Engineering and Database Criteria

| Criterion | 25-Entity | 72-Entity | Notes |
| :--- | :---: | :---: | :--- |
| Requirements clarity and traceability | 8.5 | 8.0 | Both follow ISO/IEC/IEEE 29148; 25 is more granular per table and includes a CRUD matrix; 72 loses points for the faulty trim claim. |
| Data modeling depth | 7.5 | 9.0 | 72 models more domain structures (4 inheritance hierarchies, separate sensors, truck compartments, full MRF stages). |
| Structural correctness | 7.5 | 6.5 | 25 includes a cycle check and smaller fixable issues; 72 has unchecked cycles, transitive foreign keys, and trim-list conflicts. |
| SQL Server and query-plan readiness | 8.5 | 7.0 | 25 writes all 10 Relational Algebra queries and filtered unique indexes (minus 3 fan-out bugs); 72 writes 1 of 15 queries. |
| Security and privacy | 8.0 | 8.5 | 72 adds session tracking, fine-grained permissions, and row-level security; 25 covers privacy anonymization and provides a full CRUD matrix. |
| Numerical verification | 9.0 | 6.5 | 25 includes a worked sample dataset checking KPI results; 72 uses one short text example. |
| 6-day implementation feasibility | 9.0 | 3.5 | 25 fits a 5-student team and A3 ERD; 72 is not realistic to build with raw SQL and a full GUI in 6 days. |
| **Unweighted Average (All 7)** | **8.3** | **7.0** | |

### 6.2 Business Analysis Criteria

| Criterion | 25-Entity | 72-Entity | Notes |
| :--- | :---: | :---: | :--- |
| Alignment with course specification | 9.5 | 6.0 | 25 covers all 6 requested areas with minimal extras; 72 adds roughly 40 unrequested tables. |
| Real-world waste domain detail | 7.0 | 9.5 | 72 captures transfer stations, landfills, commodity grades, safety checks, breakdowns, and carbon accounting. |
| Stakeholder and workflow coverage | 7.5 | 9.5 | 6 roles vs. 10 roles; 72 covers mechanics, scale clerks, field technicians, commercial accounts, and buyers. |
| Financial and incentive coverage | 2.5 | 8.0 | 25 intentionally excludes money; 72 covers sales, fees, repair/fuel costs, quotes, and reward points. |
| Regulatory and environmental governance | 6.0 | 9.5 | 25 tracks diversion, residue, and hazardous flags; 72 adds emissions, targets, audits, and external safety standards. |
| KPI quality and reporting usefulness | 8.5 | 9.0 | 25 handles net recycling and skipped bins well; 72 adds cost, fuel, landfill life, and pause-adjusted SLA metrics. |
| Scope control and time-to-value | 9.5 | 4.5 | 25 sets clear exclusions; 72 expands into several separate software products at once. |
| **Unweighted Average (All 7)** | **7.2** | **8.0** | |

### 6.3 Weighted Overall Scores

| Context | Weights Used | 25-Entity | 72-Entity |
| :--- | :--- | :---: | :---: |
| **Course Mini-Project** | Feasibility 25%, Course Alignment 20%, Scope Control 15%, SQL/RA Readiness 15%, Correctness 10%, Security 10%, Domain Detail 5% | **8.8 / 10** | **5.8 / 10** |
| **Enterprise Blueprint** | Domain Detail 20%, Modeling Depth 15%, Stakeholders 15%, Regulatory/ESG 15%, Security 15%, Financial 10%, KPI Quality 10% | **6.9 / 10** | **9.1 / 10** (8.4 after -0.7 deduction for unchecked cycles and missing algebra) |

---

## 7. Chosen Scope Limit and Risks Avoided

### 7.1 The Limit Chosen

The project selected **25 entities** (21 domain, 4 system) instead of the 60 to 72 entity range, reducing the total table count by 47 tables (65.3%).

- **In scope:** The core operational loop requested by the specification: zones, waste streams, smart bins and readings, trucks and stream compatibility, staff (drivers and facility inspectors), planned routes and schedules, executed trips and bin pickups, recycling center intake, sorting batches and outputs, citizen profiles and service requests with status history, and authentication, OTP, roles, and audit logging.
- **Out of scope:** Commercial commodity sales and bale warehouses, landfill engineering, inter-facility transfer manifests, repair workshops and fuel logs, staff shift tracking, commercial customer accounts, reward points, greenhouse-gas calculations, and server-side session or notification tables.

### 7.2 Risks Avoided

1. **Losing the entire bonus mark:** The course brief states that bonus marks require completing *all* bonus items, not just some. Building working `INSERT`, `UPDATE`, and `DELETE` screens plus raw `pyodbc` endpoints across 72 (or 61) tables in 6 days with two developers (one backend, one frontend) carries a high risk of leaving tables unfinished.
2. **Unreadable A3 ERD (`R#2`):** Fitting 72 tables, over 100 relationships, and roughly 600 attributes onto one printed A3 sheet (297 x 420 mm) is impractical. At 25 tables, a full readable ERD fits alongside per-module diagrams.
3. **Data dictionary and seed-data overload (`R#3`):** Writing, checking, and printing descriptions for roughly 600 to 720 columns and maintaining 72 foreign-key-consistent seed scripts increases the chance of errors close to the deadline.
4. **Circular DDL and cascade errors:** Avoiding the circular links in the 72-entity draft removes the need for multi-pass table creation scripts and reduces SQL Server multiple-cascade-path issues.
5. **Relational Algebra bottleneck (`R#4`):** Writing Relational Algebra, canonical trees, optimized trees, and execution plans for 15 large queries (up to 11 tables each) is much heavier than 10 focused queries (4 to 6 tables each), especially since the 72-entity draft left 14 of them unwritten.
6. **Weak coverage in the lab defense:** All 5 members are expected to explain the schema and queries during Week 14. A 25-table schema is far easier for everyone to understand thoroughly than a 72-table schema tied to external industry regulations.
7. **Unrequested scope bloat:** Every table in the 25-entity schema connects directly to the 6 core requirements or the required bonus security and GUI features.

---

## 8. Limitations of the 25-Entity System Compared to the 72-Entity System

| Area | Limitation in the 25-Entity System | How the 72-Entity System Handles It | Practical Effect |
| :--- | :--- | :--- | :--- |
| **Multi-stream trips** | Each route and trip is locked to one waste stream, even for split-body trucks. | `VehicleCompartment` records each sealed chamber and links it to bin pickups; one trip can have multiple weighbridge tickets. | A split-body truck can be registered as compatible with multiple streams across *different* routes, but cannot collect two streams in a single logged trip. |
| **Breakdown recovery** | Ad-hoc recovery trips exist (`schedule_id IS NULL`), but they are not linked to a failed truck or original trip. | `BreakdownEvent`, `RouteReassignmentLog`, and `ParentTripID` track the failure and handover. | Breakdown recovery time and split-route handovers cannot be reported directly. |
| **Fleet upkeep and fuel** | Trucks only store a basic status (such as Available or Maintenance). | Adds `Depot`, `FuelLog`, `VehicleMaintenanceOrder`, and daily `PreTripInspection`. | Cannot calculate fuel per tonne, repair costs, downtime, or enforce daily safety sign-off. |
| **Sensors and catalogs** | Sensor calibration and readings are tied directly to `smart_bin`; no separate bin or truck model catalogs. | Adds detachable `IoTSensor`, `BinModelSpec`, `VehicleModelSpec`, and `BinMaintenanceRecord`. | Replacing a broken sensor overwrites its calibration fields on the bin; shared model attributes are repeated per asset. |
| **Staff credentials and shifts** | Only `driver` and `facility_inspector` subtypes exist, with basic CDL fields on `driver` and no shift table. | Adds `FieldTechnician`, a many-to-many certifications table, and `ShiftAssignment`. | Cannot track multiple training certificates, overtime hours, or separate field technician roles. |
| **After-sorting sales** | Material tracking stops at `processed_material_output` (`RECYCLED_SALE`). | Adds commodity specs, baling runs, quality checks, warehouse lots, buyers, and shipments. | Cannot track stored bales, hold lots until quality inspection passes, or record sales revenue and deductions. |
| **Landfills and transfers** | No separate `Landfill` facility type and no manifest for moving waste between facilities. | Adds `LandfillSite` subtype and `FacilityTransferManifest`. | Cannot forecast remaining landfill years or track bulk hauling from transfer stations to landfills. General-refuse trips enter final weight directly on `collection_trip.total_collected_kg`. |
| **Customers and 311** | Residential citizens only, with a required login (`citizen` linked 1:1 to `user_account`), and no separate work-order table. | Splits residential and commercial accounts, allows optional logins (anonymous tips), and adds `FieldInspection` and `FieldWorkOrder`. | Cannot manage business contracts, accept anonymous reports, or cost separate field work orders. |
| **Money and emissions** | No financial columns, reward points, emission factors, or compliance audits. | Adds reward ledgers, EPA WARM emission factors, environmental targets, and compliance audits. | Cannot run recycling incentives, estimate avoided greenhouse-gas emissions, or track tipping fees and surcharges. |
| **Sessions and notifications** | One role per user; no `UserSession` table and no `Notification` table. | Adds many-to-many permissions, `UserSession` with timeout tracking, and `Notification`. | Cannot assign multiple roles to one user, revoke individual sessions inside the database, or keep a delivery log of sent alerts. |

---

## 9. Possible Future Expansion (Post-Course)

If the 25-entity system were expanded later for a real municipality, it could be extended in three stages:

1. **Stage 1, Operational gaps (+9 tables):** Add `LandfillSite`, `FacilityTransferManifest`, `VehicleCompartment`, `BreakdownEvent`, `RouteReassignmentLog`, `IoTSensor`, `FieldWorkOrder`, `UserSession`, and `Notification`.
2. **Stage 2, Fleet cost, safety, and sales (+12 tables):** Add `Depot`, `FuelLog`, `VehicleMaintenanceOrder`, `PreTripInspection`, `MaterialCommodity`, `QualityCheckSample`, `InventoryLot`, `OfftakeBuyer`, `BuyerShipment`, `BuyerShipmentLine`, `CertificationType`, and `EmployeeCertification`.
3. **Stage 3, Reporting, commercial accounts, and billing (+10 to 15 tables):** Add `EmissionFactor`, `EnvironmentalTarget`, `ComplianceAudit`, `WasteCompositionAudit`, `CommercialAccount`, `TicketCategorySLA`, `IncentiveProgramRule`, `RecyclingRewardLedger`, `AppPermission`, `RolePermission`, `ShiftAssignment`, and standard invoice/payment tables.
