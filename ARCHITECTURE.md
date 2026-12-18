# System & Database Architecture

**Project:** Waste Management & Recycling System (`CNC314`, Fall 2026)  
**Target Stack:** React + Vite | Python FastAPI (`pyodbc`) | Microsoft SQL Server  
**Deadline:** Tuesday, December 22, 2026 (Week 14 Lab Discussion)

---

## 1. High-Level System Architecture

The application uses a clean three-tier architecture centered around Microsoft SQL Server. The backend executes **raw parameterized SQL** via `pyodbc` rather than hiding database behavior behind a heavy ORM. This ensures that every query, view, synonym, and optimization plan in the codebase matches our documented SQL and Relational Algebra deliverables directly.

```mermaid
flowchart LR
    UI["React + Vite Frontend\n(CRUD Forms, Dashboards, KPI Views)"]
    API["FastAPI Backend\n(Routers, Pydantic Schemas, Auth & OTP, pyodbc)"]
    DB["Microsoft SQL Server\n(28 Tables in dbo, 8 Views, 4 Synonyms, 6 DB Roles)"]

    UI -->|"JSON over HTTP (REST)"| API
    API -->|"Parameterized T-SQL (pyodbc)"| DB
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
3. **Environment-Driven `pyodbc` Connection:** Configure `ODBC Driver 18 for SQL Server` via `.env` (`DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_ENCRYPT`, `DB_TRUST_SERVER_CERT`), using `DB_TRUST_SERVER_CERT=yes` locally and `DB_ENCRYPT=yes` with `DB_TRUST_SERVER_CERT=no` on Azure SQL.

### 2.3 Pragmatic Dual-Layer Security (App + DB Engine)

To satisfy both real web application security and the `#Bonus` database user-control requirement within our 6-day timeline:

1. **Application Layer (FastAPI + React):**
   - Users sign in via `user_account` + `role` and receive a signed JWT token.
   - OTP verification (`otp_verification`) uses salted SHA-256 hashes, a 5-minute expiry, and a 5-attempt cap. Generated OTP codes are printed to the backend console and shown in a development demo banner so the TA can test the full flow live without external email or SMS gateways.
2. **Database Engine Layer (SQL Server):**
   - The SQL Server DBA & Security Lead provisions all 6 SQL Server Logins, Database Users, and Custom Database Roles (`db_role_sys_admin`, `db_role_dispatcher`, `db_role_field_driver`, `db_role_facility_inspector`, `db_role_env_analyst`, `db_role_citizen_portal`) with explicit `GRANT` and `DENY` statements.
   - FastAPI connects through a dedicated application service login for standard CRUD and auth routes, while analytical report endpoints query through the `rpt` synonyms and `dbo` views. Because FastAPI uses a single service login, that login holds `UNMASK` so authenticated endpoints do not receive masked strings, while FastAPI Pydantic response schemas enforce role-scoped field visibility.
   - **Dynamic Data Masking (DDM):** Sensitive contact and payroll columns (`email` → `email()`, `phone` → `partial(2,"XXXXXX",2)`, `salary_egp` → `default()`) use `MASKED WITH (FUNCTION = ...)` in `01_ddl/`. Only `db_role_sys_admin` (and `db_role_dispatcher` where contact lookup is required; note granular column-level `GRANT UNMASK` requires SQL Server 2022 or Azure SQL, whereas SQL Server 2019 supports database-wide `GRANT UNMASK`) receives `UNMASK`. `national_id` is omitted entirely (see `SRS.md` §5 `BR-08`).
   - A standalone T-SQL verification script (`database/04_security_roles/verify_rbac.sql`) using `EXECUTE AS USER = '...'` proves every role's `GRANT`, `DENY`, and DDM masking boundaries live in SSMS during the Week 14 discussion.

### 2.4 Pragmatic Audit Logging & Scheduled Checks

- **Audit Logging:** Every `POST`, `PUT`, `PATCH`, and `DELETE` endpoint in FastAPI writes an entry to `audit_log` inside the same database transaction. In addition, we place 1 to 2 T-SQL `AFTER INSERT, UPDATE` triggers on high-value tables (`intake_load`, `service_request`) to demonstrate database-level auditing. *(Note: Because SQL Server `OUTPUT INSERTED` fails on tables that have `AFTER` triggers, `pyodbc` inserts on those tables should use `SCOPE_IDENTITY()` rather than `OUTPUT`.)*
- **On-Demand Maintenance Procedures:** Offline sensor detection (`FR-04`) and SLA breach escalation (`FR-21`) are implemented as T-SQL stored procedures (`dbo.sp_flag_offline_bins`, `dbo.sp_escalate_overdue_requests`) and exposed via Admin/Dispatcher buttons in the UI instead of running background cron daemons.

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
│   │   ├── README.md               # Print guide & A3 legibility table
│   │   ├── pdf/                    # 16 printable A3/A2 PDFs (01..16)
│   │   ├── svg/                    # 16 raw vector SVGs (01..16)
│   │   └── png/                    # 6 complete single-image 150 dpi PNGs + README.md
│   ├── design/                     # 28-entity catalog (R#3), ER->RM mapping, normalization proof, rationale
│   ├── data-dictionary/            # Pointer README to docs/design/12_entity_catalog_28.md
│   └── reports-optimization/       # R#4 Relational Algebra, Query Trees, SSMS plans (Queries & Optimization Lead)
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
    │   ├── api/                    # Typed fetch/axios client
    │   ├── components/
    │   └── features/               # Screens per module + KPI Dashboard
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
