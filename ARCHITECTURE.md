# System & Database Architecture

**Project:** Waste Management & Recycling System (`CNC314`, Fall 2026)  
**Target Stack:** React + Vite | Python FastAPI (`pyodbc`) | Microsoft SQL Server  
**Deadline:** Tuesday, December 22, 2026 (Week 14 Lab Discussion)

---

## 1. High-Level System Architecture

The application uses a clean three-tier architecture centered around Microsoft SQL Server. The backend is a **lean FastAPI** service (`routers/` → `services/` for rules and multi-step transactions → `repositories/`) executing **raw parameterized T-SQL** via `pyodbc` rather than hiding database behavior behind an ORM. Every query, view, synonym, and optimization plan matches our documented SQL and Relational Algebra deliverables directly. For the full decision log and rationale, see [docs/design/BACKEND_DECISIONS.md](./docs/design/BACKEND_DECISIONS.md).

```mermaid
flowchart LR
    subgraph M1["M1: Geography & Smart Bins"]
        SB["smart_bin\n(ops.syn_live_bin_status)"]
        SRD["bin_sensor_reading\n(Fill % + Fault Precedence)"]
        SP1["dbo.sp_flag_offline_bins\n(>24h -> SENSOR_OFFLINE)"]
        SRD -->|"Updates fill_pct & status"| SB
        SP1 -->|"Flags stale bins"| SB
    end

    subgraph M2M3["M2-M3: Fleet, Routes & Collection"]
        TRK["truck & compatibility\n(ops.syn_active_fleet)"]
        RT["collection_route &\nroute_bin_stop (FR-09 trg)"]
        TRIP["collection_trip\n(Eligibility + UPDLOCK Overlap)"]
        PKP["trip_bin_pickup\n(COLLECTED resets bin fill)"]
        TRK --> TRIP
        RT --> TRIP
        TRIP --> PKP
        PKP -->|"Reset fill=0 & alert->ACTIVE"| SB
    end

    subgraph M4["M4: Recycling Operations"]
        INC["vw_incoming_recycling_trips"]
        LOAD["intake_load\n(Auto FULL_REJECT + Audit/Sync trg)"]
        BATCH["processing_batch\n(Mass-Balance Check on COMPLETED)"]
        OUT["processed_material_output\n(RECYCLED_SALE / COMPOST / RESIDUE)"]
        TRIP --> INC --> LOAD --> BATCH --> OUT
    end

    subgraph M5["M5: Citizen Service Requests"]
        REQ["service_request\n(Auto-Priority + SLA + Audit trg)"]
        HIST["request_status_history"]
        SP2["dbo.sp_escalate_overdue_requests"]
        REQ --> HIST
        SP2 -->|"is_escalated = 1"| REQ
    end

    subgraph M6R["M6 & R#4: Auth, Audit & Analytics"]
        AUTH["user_account / role / otp_verification\n(PBKDF2 + HS256 JWT + Dev OTP)"]
        AUD["audit_log\n(vw_audit_trail_expanded)"]
        RPT["rpt.syn_* & rpt_01..10.sql\n(Environmental Planning KPIs)"]
    end

    LOAD -.->|"total_collected_kg & KPIs"| RPT
    OUT -.-> RPT
    REQ -.-> RPT
    AUTH -.->|"Actor JWT & RBAC"| AUD
```

### 1.1 Backend Component & Request-Lifecycle Architecture

```mermaid
flowchart TB
    UI["React + Vite Frontend\n(Consumes /openapi.json & /docs)"]

    subgraph FastAPI["FastAPI Backend (backend/app/) — Unversioned REST"]
        MW["Middleware\n(CORS_ORIGINS, X-Request-ID, Structured Log)"]
        ERR["Centralized Error Handlers (core/errors.py)\nUnified JSON Envelope + SQL Server Error Translator"]
        RTR["routers/\n(HTTP, Pydantic v2, JWT & require_roles)"]
        SVC["services/\n(Domain Rules, ACID Transactions, Audit, Auth/OTP)"]
        REPO["repositories/\n(Raw Parameterized '?' T-SQL)"]
        CORE["core/\n(pydantic-settings, pyodbc Pool + 18->17 Fallback,\nWindows/SQL Auth, PBKDF2/JWT)"]
    end

    SQLFILES["database/06_reports_dql/\nrpt_01.sql .. rpt_10.sql\n(Resolved via parents[3] / REPORTS_SQL_DIR)"]

    subgraph SQLServer["Microsoft SQL Server (WasteManagementDB)"]
        T["28 Tables (dbo) + 3 AFTER Triggers"]
        VS["8 Views (dbo.vw_*) + 4 Synonyms (rpt/ops.syn_*)"]
        SP["2 Stored Procedures (dbo.sp_*)"]
    end

    UI -->|"JSON / HTTP + Bearer JWT"| MW
    MW --> RTR
    RTR -.->|"Exceptions"| ERR
    RTR -->|"Workflows & Multi-Step Rules"| SVC
    RTR -->|"Simple Reads & Ref-Data"| REPO
    SVC --> REPO
    REPO --> CORE
    REPO -->|"Load & Cache at Startup"| SQLFILES
    CORE -->|"pyodbc (autocommit=False, READ COMMITTED)"| T
    CORE --> VS
    CORE --> SP
```

---

## 2. Database Architecture & Dual-Layer Security

### 2.1 SQL Server Schemas

Objects are separated into three schemas inside one database (`WasteManagementDB`):

- **`dbo`:** All 28 base tables and all 8 governed views (`vw_*`). Sharing the `dbo` owner enables SQL Server ownership chaining so restricted users can read views without direct permissions on base tables.
- **`rpt`:** Reporting synonyms (`rpt.syn_zone_waste_kpis`, `rpt.syn_recycling_efficiency`) used by Environmental Analysts and the reporting dashboard.
- **`ops`:** Operational synonyms (`ops.syn_live_bin_status`, `ops.syn_active_fleet`) used by Dispatchers.

### 2.2 Database Deployment Modes (Local SQL Server & Azure SQL Database)

The database target is Microsoft SQL Server, and the deployment choice between local and cloud hosting remains open:

- **Mode A (Local SQL Server):** Team members run SQL Server Developer or Express locally and initialize the database by running the versioned scripts in `database/01_ddl` through `database/05_seed` in numerical order.
- **Mode B (Azure SQL Database):** The team connects to a shared Azure SQL Database instance in the cloud.

To keep one script set portable across both environments:

1. **No cross-database `USE` statements:** Do not place `USE WasteManagementDB;` inside DDL, view, or seed scripts, because Azure SQL Database does not support `USE` across databases. Execute scripts directly against the selected target database context.
2. **Separate Logins from Database Users:** Keep server-level `CREATE LOGIN` scripts separate from database-level `CREATE USER`, `CREATE ROLE`, `GRANT`, and `DENY` scripts inside `database/04_security_roles/` (on Azure SQL, logins live in `master` while users and roles live in the target database).
3. **Environment-Driven `pyodbc` Connection:** Configured via `pydantic-settings` from `backend/.env` (`DB_SERVER`, `DB_NAME`, `DB_TRUSTED_CONNECTION`, `DB_USER`, `DB_PASSWORD`, optional `DB_DRIVER`, `DB_ENCRYPT`, `DB_TRUST_SERVER_CERT`). If `DB_DRIVER` is omitted, the backend auto-detects `ODBC Driver 18 for SQL Server` and falls back to `ODBC Driver 17 for SQL Server`. Local installs support both Windows Auth (`DB_TRUSTED_CONNECTION=yes` on `localhost` or `localhost\SQLEXPRESS`) and SQL Auth; Azure SQL uses `DB_TRUSTED_CONNECTION=no`, `DB_ENCRYPT=yes`, and `DB_TRUST_SERVER_CERT=no`. Native ODBC pooling (`pyodbc.pooling = True`) runs with sync `def` FastAPI routes.

### 2.3 Pragmatic Dual-Layer Security (App + DB Engine)

To satisfy both real web application security and the `#Bonus` database user-control requirement within our 6-day timeline:

1. **Application Layer (FastAPI + React):**
   - Users sign in via `user_account` + `role` using **PBKDF2-HMAC-SHA256** (200,000 iterations, stdlib) and receive a signed **HS256 JWT** (`PyJWT`). Failed login counts commit before returning `401`/`423`.
   - Citizens self-register atomically via `POST /auth/register` (`user_account` + `citizen` with `APP_CITIZEN`).
   - Standalone OTP verification endpoints (`/auth/otp/request`, `/auth/otp/verify`) use salted SHA-256 hashes, a 5-minute expiry, and a 5-attempt cap. Generated OTP codes are printed to stdout and returned as `demo_otp` when `APP_ENV=development`.
2. **Database Engine Layer (SQL Server):**
   - The SQL Server DBA & Security Lead provisions all 6 SQL Server Logins, Database Users, and Custom Database Roles (`db_role_sys_admin`, `db_role_dispatcher`, `db_role_field_driver`, `db_role_facility_inspector`, `db_role_env_analyst`, `db_role_citizen_portal`) with explicit `GRANT` and `DENY` statements.
   - FastAPI connects through a dedicated application service login for standard CRUD and auth routes, while analytical report endpoints query through the `rpt` synonyms and `dbo` views. Because FastAPI uses a single service login, that login holds `UNMASK` so authenticated endpoints do not receive masked strings, while FastAPI Pydantic response schemas enforce role-scoped field visibility.
   - **Dynamic Data Masking (DDM):** Sensitive contact and payroll columns (`email` → `email()`, `phone` → `partial(2,"XXXXXX",2)`, `salary_egp` → `default()`) use `MASKED WITH (FUNCTION = ...)` in `01_ddl/`. Only `db_role_sys_admin` (and `db_role_dispatcher` where contact lookup is required; note granular column-level `GRANT UNMASK` requires SQL Server 2022 or Azure SQL, whereas SQL Server 2019 supports database-wide `GRANT UNMASK`) receives `UNMASK`. `national_id` is omitted entirely (see `SRS.md` §5 `BR-08`).
   - A standalone T-SQL verification script (`database/04_security_roles/verify_rbac.sql`) using `EXECUTE AS USER = '...'` proves every role's `GRANT`, `DENY`, and DDM masking boundaries live in SSMS during the Week 14 discussion.

### 2.4 Pragmatic Audit Logging & Scheduled Checks

- **Audit Logging & Deduplication:** Non-triggered mutating endpoints in FastAPI write an entry to `audit_log` inside the same database transaction (`autocommit=False`, `READ COMMITTED`, targeted `WITH (UPDLOCK, HOLDLOCK)` on invariant checks). Because `dbo.intake_load` and `dbo.service_request` already have `AFTER INSERT, UPDATE` triggers in `database/03_views_synonyms/04_triggers.sql`, FastAPI skips manual `audit_log` inserts for those two tables on `INSERT`/`UPDATE` to prevent duplicate audit rows. *(Note: On tables with `AFTER` triggers, `pyodbc` inserts use `SELECT CAST(SCOPE_IDENTITY() AS INT)` instead of `OUTPUT INSERTED`.)*
- **Error Handling & Observability:** Centralized FastAPI exception handlers return a unified `{"error": {"code", "message", "details"}}` JSON envelope translating Pydantic `422` and SQL Server error codes (`2627`, `2601`, `547`, `50004`, `50009`, `50020`, `229`). Stdlib structured middleware logs `request_id`, `method`, `path`, `status`, and `duration_ms` without logging secrets/PII, and `GET /health` runs a live `SELECT 1` probe.
- **On-Demand Maintenance Procedures:** Offline sensor detection (`FR-04`) and SLA breach escalation (`FR-21`) are implemented as T-SQL stored procedures (`dbo.sp_flag_offline_bins`, `dbo.sp_escalate_overdue_requests`) and exposed via Admin/Dispatcher buttons in the UI instead of running background cron daemons.
- **Verification Baseline:** Baseline verification uses manual Swagger UI (`/docs`), smoke requests, and SSMS checks on local `WasteManagementDB`; automated `pytest` suites are deferred post-course baseline.

---

## 3. Relational Algebra & Elmasri Ch. 18–19 Query Pipeline (R#4)

Before finalizing the `RPT-01` through `RPT-10` SQL scripts, the Queries & Optimization Lead follows this five-stage pipeline grounded in Elmasri & Navathe Chapters 18 and 19:

1. **Formal Relational Algebra:** Write each report query using selection ($\sigma$), projection ($\pi$), join ($\bowtie$), outer join, grouping/aggregation ($\mathcal{F}$), and set operators ($\cup, \cap, -$). Pre-aggregate detail tables where needed to prevent join fan-out (`RPT-02`, `RPT-09`, `RPT-10`).
2. **Canonical Query Tree:** Translate the Relational Algebra expression directly into its unoptimized tree (joins before selections).
3. **Chapter 19 Heuristic Optimization:** Apply heuristic equivalence rules: cascade selections, push $\sigma$ and $\pi$ as close to leaf relations as possible, replace Cartesian products + selections with joins, and reorder joins into left-deep trees with the smallest intermediate results first.
4. **Chapter 18 Physical Access Paths & Indexes:** Replace full table scans (`S1`) with clustered and composite non-clustered B+-tree indexes (`S3`–`S6` with `INCLUDE` covering columns), and document expected join algorithms (Index Nested-Loop `J2`, Sort-Merge `J3`, Hash Join `J4`).
5. **SQL Server Verification:** Run `SET STATISTICS IO ON` and capture Actual Execution Plans in SSMS before and after adding composite indexes for the Week 14 hard-copy report.

---

## 4. Target Repository Layout

```text
cnc314-waste-management-system/
├── README.md
├── SRS.md
├── ARCHITECTURE.md
├── CODE_STYLE.md
├── docs/
│   ├── Mini- Project Specs 2026.pdf
│   ├── erd/
│   │   ├── README.md               # Paper sizes, orientation and measured type
│   │   ├── pdf/                    # 16 print PDFs (12 A3, 1 A2, 3 A1)
│   │   ├── svg/                    # 16 raw vector SVGs (01..16)
│   │   └── png/                    # 6 complete single-image 150 dpi PNGs + README.md
│   ├── design/                     # 28-entity catalog (R#3), ER->RM mapping, normalization proof, rationale
│   ├── data-dictionary/            # Pointer README to docs/design/12_entity_catalog_28.md
│   └── reports-optimization/       # R#4 Relational Algebra, Query Trees, and optimization report (QUERY_OPTIMIZATION_REPORT.md)
├── tools/
│   └── diagram-build/              # Graphviz generators and 4 automated consistency checks
├── database/
│   ├── 01_ddl/                     # CREATE SCHEMA & 28 CREATE TABLE scripts (SQL Server DBA & Security Lead)
│   ├── 02_constraints_indexes/     # FKs, CHECKs, filtered UQs, Ch. 18 B+-tree indexes
│   ├── 03_views_synonyms/          # 8 Views, 4 Synonyms, Stored Procedures, Triggers
│   ├── 04_security_roles/          # Logins, Users, Roles, GRANT/DENY, verify_rbac.sql
│   ├── 05_seed/                    # Realistic, FK-consistent sample data
│   └── 06_reports_dql/             # RPT-01..RPT-10 DQL queries (Queries & Optimization Lead)
├── backend/                        # Python FastAPI + pyodbc (Backend & Team Lead)
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                   # Config, DB connection pool, JWT/OTP security
│   │   ├── schemas/                # Pydantic v2 request/response models
│   │   ├── services/               # Business logic (OTP, mass balance, audit logging)
│   │   ├── repositories/           # Raw parameterized pyodbc queries
│   │   └── routers/                # Domain routers (bins, fleet, trips, recycling, requests, auth)
│   ├── requirements.txt
│   └── .env.example
└── frontend/                       # React + Vite Web GUI (Frontend Web GUI Lead)
    ├── src/
    │   ├── api/                    # Native fetch client (client.js)
    │   ├── components/             # Shared shell, tables, dialogs, route guards
    │   └── features/               # auth, dashboard, operations, recycling, reports, requests, trips
    └── package.json
```

---

## 5. Six-Day Execution Roadmap & Handoffs (Dec 16 to Dec 22)

Because the deadline is **Tuesday, December 22**, work runs in parallel once the schema contract is frozen:

| Window | Critical Path & Parallel Owners | Deliverable Milestone |
| :--- | :--- | :--- |
| **Day 1 (Dec 16)** | **Backend & Team Lead:** Freeze `SRS.md`, `ARCHITECTURE.md`, `CODE_STYLE.md`.<br>**ERD & Data Dictionary Lead:** Draft ERD from Section 8 of `SRS.md` (expanded from 25 to 28 entities on Dec 17, under the 30-entity ceiling). | Requirements & entity contract locked. |
| **Day 2 (Dec 17)** | **ERD & Data Dictionary Lead:** Finalize ERD + Data Dictionary.<br>**SQL Server DBA & Security Lead:** Write `01_ddl` + `02_constraints_indexes` in SQL Server.<br>**Backend & Team Lead + Frontend Web GUI Lead:** Scaffold FastAPI + React/Vite skeletons using the frozen entity contract. | Working SQL Server schema + app skeletons. |
| **Day 3 (Dec 18)** | **SQL Server DBA & Security Lead:** Finish `03_views_synonyms`, `04_security_roles`, `05_seed`.<br>**Queries & Optimization Lead:** Draft Relational Algebra + Ch. 19 Query Trees for `RPT-01..10`.<br>**Backend & Team Lead:** Build Auth/OTP + M1–M3 FastAPI endpoints. | Seeded DB with Views/Synonyms/RBAC; first API endpoints live. |
| **Day 4 (Dec 19)** | **Backend & Team Lead:** Complete M4–M6 + Reporting FastAPI endpoints.<br>**Frontend Web GUI Lead:** Connect React CRUD screens for M1–M5.<br>**Queries & Optimization Lead:** Implement `06_reports_dql` + capture SSMS `STATISTICS IO` & Execution Plans. | Full backend API + core CRUD UI working. |
| **Day 5 (Dec 20)** | **Frontend Web GUI Lead:** Finish KPI dashboard, OTP login UI, and error/loading states.<br>**Backend & Team Lead:** End-to-end integration testing & bug fixes.<br>**Queries & Optimization Lead + SQL Server DBA & Security Lead:** Finalize RBAC verification & Ch. 18–19 screenshots. | Feature-complete system. |
| **Day 6 (Dec 21)** | **All 5 Members:** Print A3 ERD, compile hard-copy report (Cover page, R#1–R#4, SQL, RA, screenshots), and run a dry-run TA defense covering every table and query. | Submission-ready hard copy & live demo. |
| **Dec 22 (Tue)** | **Lab Discussion Day (Week 14):** Present live GUI, SQL Server objects, and theoretical defense. | Final submission & defense. |
