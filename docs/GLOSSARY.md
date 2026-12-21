# Project Glossary, Shorthands & Abbreviations

Reference for domain terms, SQL aliases, constraint prefixes, and backend code shorthands used across the **Waste Management & Recycling System** (`CNC314`, Fall 2026).

---

## 1. Domain & Course Terms

| Term / Code | Full Name | Meaning in This Project |
| :--- | :--- | :--- |
| **CNC314** | Database Systems (Course Code) | Fall 2026 university course for this project. |
| **SRS** | Software Requirements Specification | Requirements baseline in `SRS.md` (`FR-01..24`, `BR-01..08`, `NFR-01..05`). |
| **ERD / EER** | Entity-Relationship / Enhanced ER Diagram | Conceptual schema (`docs/erd/`), 28 entities (25 boxes + 3 M:N diamonds). |
| **3NF** | Third Normal Form | Target normalization level enforced across all 28 tables. |
| **DDL / DML / DQL** | Data Definition / Manipulation / Query Language | `CREATE`/`ALTER`, `INSERT`/`UPDATE`/`DELETE`, and `SELECT` SQL statements. |
| **RA** | Relational Algebra | Formal query expressions for `RPT-01..10` (`R#4`). |
| **KPI** | Key Performance Indicator | Standardized metrics (recycling rate, diversion rate, SLA compliance, etc.). |
| **SLA** | Service-Level Agreement | Target resolution window for citizen `service_request` tickets (`P1=4h`, `P2=24h`, `P3=48h`, `P4=120h`). |
| **CSAT** | Customer Satisfaction Score | Citizen 1–5 rating on a resolved `service_request`. |
| **MRF** | Materials Recovery Facility | Recycling center that sorts dry recyclables (`MRF_CLEAN`, `MRF_SINGLE_STREAM`). |
| **PM** | Preventive Maintenance | Scheduled workshop servicing (`vehicle_maintenance_order.maintenance_type`). |
| **EGP** | Egyptian Pound | Currency unit for `salary_egp`, `unit_price_egp`, `total_cost_egp`, `sale_price_egp`. |
| **RSSI (dBm)** | Received Signal Strength Indicator | Wireless signal strength reported by smart bin sensors (`rssi_dbm`). |
| **RBAC** | Role-Based Access Control | Dual-layer permissions: 6 app roles (`APP_*`) and 6 SQL Server DB roles (`db_role_*`). |
| **DDM** | Dynamic Data Masking | SQL Server `MASKED WITH` obfuscation on `phone`, `email`, and `salary_egp`. |
| **OTP** | One-Time Password | 6-digit single-use salted SHA-256 verification code (5-min TTL, 5-attempt cap). |
| **JWT** | JSON Web Token | Signed HS256 bearer token issued on login/registration (`PyJWT`). |
| **PBKDF2** | Password-Based Key Derivation Function 2 | Salted password hashing (`PBKDF2-HMAC-SHA256`, 200,000 iterations). |
| **TTL** | Time To Live | Validity duration before expiration (e.g., 5 minutes for OTPs). |
| **PII** | Personally Identifiable Information | Sensitive contact/payroll fields (`phone`, `email`, `salary_egp`). |
| **SARGable** | Search ARGument-able | SQL predicate that allows B+-tree Index Seek instead of forcing a full scan. |
| **CTE** | Common Table Expression | Named `WITH ... AS (...)` subquery used to pre-aggregate and avoid N x M join fan-out. |
| **UPDLOCK / HOLDLOCK** | Update Lock / Serializable Range Lock | SQL Server table hints used inside transactions to prevent race conditions. |

---

## 2. Waste Streams, Priorities & Status Codes

| Code | Full Name / Meaning |
| :--- | :--- |
| `GEN` | General Municipal Waste |
| `REC` | Dry Recyclables (divertible) |
| `ORG` | Organic Biowaste (divertible) |
| `BULKY` | Bulky Waste (furniture / large items) |
| `HAZ` | Household Hazardous Waste (requires hazmat-certified driver) |
| `P1_URGENT` .. `P4_LOW` | Service request priority tiers (4h, 24h, 48h, 120h SLA deadlines) |
| `PROF_1` .. `PROF_3` | Egyptian commercial driver license classes (Class 1–3) |
| `arm_side` (`L` / `R`) | Left or Right curb pickup side for side-loader collection trucks |

---

## 3. SQL Server Schemas, Prefixes & Table Aliases

### Schemas & Object Prefixes

| Prefix / Schema | Full Name | Purpose |
| :--- | :--- | :--- |
| `dbo` | Database Owner | Default schema holding all 28 base tables, 8 views, 2 SPs, and 3 triggers. |
| `rpt` | Reporting | Schema for read-only analytical synonyms (`rpt.syn_*`). |
| `ops` | Operations | Schema for live operational synonyms (`ops.syn_*`). |
| `pk_` / `fk_` / `uq_` / `df_` | Primary Key / Foreign Key / Unique / Default | Explicit constraint naming prefixes. |
| `ck_` | Check Constraint | Domain check prefix (`ck_wo_` = `vehicle_maintenance_order`, `ck_sched_` = `collection_schedule`, `ck_pmo_` = `processed_material_output`, `ck_sr_` = `service_request`). |
| `ix_` | Non-Clustered Index | B+-tree index prefix (often with `INCLUDE` covering columns). |
| `vw_` / `syn_` / `sp_` / `trg_` | View / Synonym / Stored Procedure / Trigger | Programmable SQL Server object prefixes. |
| `login_wm_` / `usr_wm_` / `db_role_` | Waste Management Login / DB User / DB Role | SQL Server security principal prefixes. |

### Common SQL Table Aliases Used in Views & Reports

| Alias | Table Name | Alias | Table Name |
| :--- | :--- | :--- | :--- |
| `wc` | `dbo.waste_code` | `ct` | `dbo.collection_trip` |
| `z` | `dbo.zone` | `tbp` | `dbo.trip_bin_pickup` |
| `ws` | `dbo.waste_stream` | `rc` | `dbo.recycling_center` |
| `sb` | `dbo.smart_bin` | `il` | `dbo.intake_load` |
| `bsr` | `dbo.bin_sensor_reading` | `pb` | `dbo.processing_batch` |
| `t` | `dbo.truck` | `pmo` | `dbo.processed_material_output` |
| `tsc` | `dbo.truck_stream_compatibility` | `c` | `dbo.citizen` |
| `e` | `dbo.employee` | `sr` | `dbo.service_request` |
| `d` | `dbo.driver` | `rsh` | `dbo.request_status_history` |
| `fi` | `dbo.facility_inspector` | `r` | `dbo.role` |
| `cr` | `dbo.collection_route` | `ua` | `dbo.user_account` |
| `rbs` | `dbo.route_bin_stop` | `ov` | `dbo.otp_verification` |
| `cs` | `dbo.collection_schedule` | `al` | `dbo.audit_log` |

---

## 4. Python Backend Shorthands

| Shorthand | Full Name / Meaning | Where Used |
| :--- | :--- | :--- |
| `db` | `DatabaseSession` (pooled `pyodbc` session) | FastAPI dependency (`Depends(get_db)`) across routers/services/repos. |
| `cfg` | `Settings` configuration instance | `core/database.py`. |
| `tx` / `_tx_depth` | Transaction / nested transaction depth counter | `core/database.py`. |
| `dk` | Derived Key (PBKDF2 output bytes) | `core/security.py`. |
| `seq_no` | Sequence number (`otp_seq_no`, `history_seq_no`) | `auth_service.py`, `requests_service.py`. |
| `rid` | Report identifier (`rpt-01` .. `rpt-10`) | `routers/reports.py`, `repositories/reports_repo.py`. |
| `req_status` / `bin_status` / `truck_status` | Query-param alias for `status` | Routers (avoids shadowing `fastapi.status`). |
| `dt_field` | Datetime field name (`started_at`, `completed_at`) | `services/fleet_trips_service.py`. |
| `contam` / `max_contam` | Contamination percentage (`max_contamination_pct`) | `services/recycling_service.py`. |
| `CWD` | Current Working Directory | `core/config.py`, `repositories/reports_repo.py`. |
