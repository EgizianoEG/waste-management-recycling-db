# Coding, Database & Documentation Standards

This file defines the naming, formatting, and collaboration rules for the **Waste Management & Recycling System**. All files follow `.editorconfig` (UTF-8 encoding, LF line endings, 4-space indentation for SQL and Python, 2-space indentation for JavaScript/JSON/Markdown).

---

## 1. Microsoft SQL Server (T-SQL) Conventions

### 1.1 Tables & Columns

- **Table names:** Singular, `snake_case`, matching the ERD entities 1:1 (for example: `smart_bin`, `collection_trip`, `intake_load`).
- **Primary keys:** Use `<entity>_id` (or the short `<short_entity>_id` listed in Section 8 of `SRS.md`, such as `bin_id` on `smart_bin` and `trip_id` on `collection_trip`) with `INT IDENTITY(1,1)` for surrogate keys, or composite keys for weak and associative tables (for example: `(bin_id, reading_at)`). Keep primary key names identical across the ERD, DDL, and queries.
- **Foreign keys:** Match the referenced primary key name where possible (`zone_id`, `truck_id`), or add a clear role prefix when needed (`driver_id`, `assigned_employee_id`, `duplicate_of_request_id`).
- **Boolean flags:** Prefix with `is_` or `has_` using `BIT NOT NULL` (`is_divertible`, `has_sealed_body`, `is_sla_met`).
- **Dates and timestamps:**
  - `*_date` for `DATE` columns (`hire_date`, `trip_date`).
  - `*_at` for UTC `DATETIME2(0)` timestamps (`reading_at`, `created_at`, `deleted_at`).
- **Physical units:** Always include the unit suffix on measurements (`area_km2`, `capacity_liters`, `gross_weight_kg`, `fill_level_pct`, `temperature_c`).
- **Soft deletes:** Use a single nullable `deleted_at DATETIME2(0) NULL` column on master tables. Active records have `deleted_at IS NULL`.
- **Status & enum values:** All constrained text status, priority, outcome, and decision values use `UPPER_SNAKE_CASE` matching `SRS.md` (for example: `IN_PROGRESS`, `ALERT_FULL`, `RECYCLED_SALE`).

### 1.2 Standard Data Types

| Concept | SQL Server Type |
| :--- | :--- |
| Surrogate ID | `INT IDENTITY(1,1)` |
| Short codes / emails / plates | `NVARCHAR(50)` to `NVARCHAR(255)` |
| Descriptions / notes / JSON | `NVARCHAR(500)` or `NVARCHAR(MAX)` |
| Weights, areas, percentages, ratios | `DECIMAL(10, 2)` or `DECIMAL(5, 2)` (never `FLOAT` for weights or KPIs) |
| Boolean | `BIT` |
| Date / UTC Timestamp | `DATE` / `DATETIME2(0)` |

### 1.3 Explicit Constraint & Object Prefixes

Always name constraints explicitly so error messages and schema diffs stay readable:

- Primary Key: `pk_<table>` (e.g., `pk_smart_bin`)
- Foreign Key: `fk_<child>_<parent>` (e.g., `fk_smart_bin_zone`)
- Unique Constraint / Index: `uq_<table>_<column>` (e.g., `uq_truck_plate_number`)
- Check Constraint: `ck_<table>_<rule>` (e.g., `ck_intake_load_gross_gt_tare`)
- Default Constraint: `df_<table>_<column>`
- Non-Clustered Index: `ix_<table>_<col1>_<col2>`
- View: `dbo.vw_<descriptive_name>`
- Synonym: `rpt.syn_<name>` or `ops.syn_<name>`
- Stored Procedure: `dbo.sp_<verb>_<noun>`
- Trigger: `dbo.trg_<table>_<event>`
- Custom DB Role: `db_role_<name>`

### 1.4 T-SQL Query Formatting

- Write SQL keywords in `UPPERCASE` (`SELECT`, `FROM`, `INNER JOIN`, `WHERE`, `GROUP BY`, `HAVING`).
- Always use explicit `INNER JOIN` or `LEFT OUTER JOIN` syntax (never comma-separated joins in `FROM`).
- Avoid `SELECT *` in API queries, views, and R#4 reports; list columns explicitly.
- Use `NULLIF(denominator, 0)` in every ratio or percentage calculation.
- Do not include `USE <database_name>;` inside schema, view, or seed scripts so every script runs cleanly on both local SQL Server and Azure SQL Database.

---

## 2. Python & FastAPI Backend Conventions

- **Style:** Follow PEP 8 with 4-space indentation, `snake_case` for functions, variables, and modules, and `PascalCase` for Pydantic schemas and classes.
- **Type Hints:** Annotate all router parameters, service functions, and return types using Python type hints and Pydantic v2 models.
- **Layering:**
  - `routers/` handles HTTP status codes, query/body validation, and auth dependencies.
  - `services/` handles business logic (such as OTP generation, mass-balance checks, and audit logging).
  - `repositories/` executes raw parameterized SQL via `pyodbc`.
- **SQL Safety:** Always use `?` parameter placeholders in `cursor.execute(sql, params)`. Never build SQL queries using f-strings or string concatenation with user input.
- **Transactions:** Wrap multi-step writes (such as logging a pickup and resetting bin fill level, or writing an `audit_log` row) in a single commit/rollback transaction block.
- **Triggers & Identity Retrieval:** Use `SELECT CAST(SCOPE_IDENTITY() AS INT)` after `INSERT` instead of `OUTPUT INSERTED` on tables that have `AFTER` triggers.

---

## 3. React + Vite Frontend Conventions

- **Language and formatting:** JavaScript only with 2-space indentation. Use `PascalCase` for React components (`SmartBinList.jsx`) and `camelCase` for hooks, utilities and variables (`useSmartBins.js`). Generate UI components in JSX.
- **Structure:** Organize code by feature under `src/features/` matching the six SRS modules (`bins`, `fleet`, `trips`, `recycling`, `requests`, `auth`, `reports`).
- **API Layer:** Keep all HTTP calls centralized in `src/api/` rather than calling `fetch` directly inside UI components.
- **UX Baseline:** Every form and table view should show clear loading indicators, inline validation errors, and confirmation prompts before destructive or status-changing actions.

---

## 4. Git & Collaboration Workflow

- **Branch Naming:**
  - `feat/<area>-<short-desc>` (e.g., `feat/db-ddl-tables`, `feat/api-recycling`)
  - `fix/<short-desc>`
  - `docs/<short-desc>`
- **Commit Messages:** Use short Conventional Commit prefixes (`feat:`, `fix:`, `db:`, `docs:`, `chore:`), e.g., `db: add intake_load and processing_batch tables`.
- **Main Branch Protection:** Open a pull request or ask the Team Lead to review schema/API changes before merging into `main` so `SRS.md`, SQL scripts, and backend models never drift out of sync.
- **Secrets:** Never commit `.env` files, database passwords, or JWT signing keys. Always update `.env.example` when adding a new environment variable.

---

## 5. Documentation & Report Writing Standards

- Use plain, direct, professional English. Explain domain rules clearly rather than packing sentences with unnecessary buzzwords or obscure abbreviations.
- Spell out non-obvious acronyms on first use. Keep only standard technical terms (`ERD`, `SQL`, `DML`, `DQL`, `RBAC`, `OTP`, `KPI`, `API`, `SLA`).
- Prefer commas, colons, or separate sentences over repeated em-dashes.
- Keep entity and column names identical across the A3 ERD, Data Dictionary, T-SQL DDL, Relational Algebra expressions, and API documentation.
