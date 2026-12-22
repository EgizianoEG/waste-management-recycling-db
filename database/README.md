# Database Scripts Guide (Microsoft SQL Server / T-SQL)

This directory contains all versioned T-SQL scripts for the **Waste Management & Recycling System** (`CNC314`, Fall 2026). Every script omits `USE <database_name>;` so the same script set runs cleanly on both **local SQL Server** and **Azure SQL Database**.

---

## Fresh local setup (Git Bash)

Start SQL Server and open **Git Bash** (or bash on macOS/Linux) in the repository root as a user with SQL Server sysadmin rights. Run this once on a fresh instance:

```bash
./database/initialize.sh
```

For SQL Express, run:

```bash
./database/initialize.sh '.\SQLEXPRESS'
```

For SQL Authentication instead of Windows Authentication, pass `DB_USER` and `DB_PASSWORD`:

```bash
DB_USER=sa DB_PASSWORD='<password>' ./database/initialize.sh localhost
```

The script creates `WasteManagementDB`, runs the files below in order, and prints the role checks from `verify_rbac.sql` (look for eight `PASS` messages and no `FAIL` messages). Connect in SSMS with Windows Authentication and refresh Databases.

The script replaces the six placeholder passwords in a temporary copy and saves the generated passwords to a `chmod 600` file under `$LOCALAPPDATA` (or `~/.local/share` on macOS/Linux) as `WasteManagementDB-logins-<timestamp>.env`. SQL logins require Mixed Mode to sign in. For an optional SQL Auth service login used by the FastAPI backend, see `04_security_roles/03_create_app_service_login.sql`.

Existing project logins or an existing database stop fresh setup without modifying anything. If a later step fails, inspect the last printed script before resuming manually.

## 1. Execution Order

Create or select your target database (for example, `WasteManagementDB`), then execute the scripts in order:

1. **Schemas & Base Tables (`01_ddl/`)**
   - `01_ddl/01_create_schemas.sql`
   - `01_ddl/02_create_tables.sql`
2. **Constraints & Indexes (`02_constraints_indexes/`)**
   - `02_constraints_indexes/01_primary_and_unique_keys.sql`
   - `02_constraints_indexes/02_foreign_keys.sql`
   - `02_constraints_indexes/03_check_constraints.sql`
   - `02_constraints_indexes/04_indexes.sql`
3. **Sample Seed Data (`05_seed/`) — recommended before triggers**
   - `05_seed/01_seed_sample_data.sql`
   - `05_seed/02_seed_extended_demo.sql` *(optional extended demo dataset for richer report outputs)*
   - *Why before `04_triggers.sql`?* Running seed data before creating the `AFTER` triggers keeps section 28's curated `audit_log` rows clean. Running in strict folder order (`03` before `05`) also succeeds without errors, but the triggers will append additional `NULL`-actor `audit_log` rows for the seeded `intake_load` and `service_request` records.
4. **Views, Synonyms, Stored Procedures & Triggers (`03_views_synonyms/`)**
   - `03_views_synonyms/01_views.sql`
   - `03_views_synonyms/02_synonyms.sql`
   - `03_views_synonyms/03_stored_procedures.sql`
   - `03_views_synonyms/04_triggers.sql`
5. **Security & Role-Based Access Control (`04_security_roles/`)**
   - `04_security_roles/01_create_logins.sql` *(run in `master` / server context first)*
   - `04_security_roles/02_create_users_and_roles.sql` *(run in target database)*
   - `04_security_roles/03_create_app_service_login.sql` *(optional dedicated SQL Auth login for the FastAPI backend)*
   - `04_security_roles/verify_rbac.sql` *(optional standalone verification using `EXECUTE AS USER`)*
6. **Analytical Reports (`06_reports_dql/`)**
   - `RPT-01` through `RPT-10` read-only reporting queries.

---

## 2. Schema Shorthands (`dbo`, `rpt`, `ops`)

In MySQL, `CREATE SCHEMA` is an alias for `CREATE DATABASE`. In Microsoft SQL Server, a single database contains multiple **schemas** that act as object namespaces and security boundaries:

| Schema | Meaning | What Lives Here | Why |
| :--- | :--- | :--- | :--- |
| **`dbo`** | **Database Owner** *(default schema)* | All 28 base tables, 8 governed views, 2 stored procedures, and 3 triggers. | Keeping tables and views in `dbo` preserves **ownership chaining**, allowing restricted roles to read views without direct `SELECT` permission on underlying base tables. |
| **`rpt`** | **Reporting** | 2 analytical synonyms (`rpt.syn_zone_waste_kpis`, `rpt.syn_recycling_efficiency`). | Gives Environmental Analysts and BI dashboards a stable reporting namespace decoupled from internal `dbo` view names. |
| **`ops`** | **Operations** | 2 operational synonyms (`ops.syn_live_bin_status`, `ops.syn_active_fleet`). | Gives Dispatchers a clean live-operations namespace for fleet and smart-bin monitoring. |

---

## 3. Naming & Prefix Legend

All objects use explicit names per `CODE_STYLE.md`:

- `pk_<table>`: Clustered Primary Key
- `fk_<child>_<parent>`: Foreign Key
- `uq_<table>_<col>`: Unique constraint or filtered unique index
- `df_<table>_<col>`: Named `DEFAULT` constraint
- `ck_<table>_<rule>`: `CHECK` constraint *(short prefixes used for long table names in `03_check_constraints.sql`: `ck_wo_` = `vehicle_maintenance_order`, `ck_sched_` = `collection_schedule`, `ck_pmo_` = `processed_material_output`, `ck_sr_` = `service_request`)*
- `ix_<table>_<cols>`: Non-clustered B+-tree index (often with `INCLUDE` covering columns)
- `dbo.vw_*`: Governed view
- `rpt.syn_*` / `ops.syn_*`: Synonym
- `dbo.sp_*`: Stored procedure
- `dbo.trg_*`: Trigger
- `login_wm_*` / `usr_wm_*` / `db_role_*`: Server login, database user, and custom database role

---

## 4. Quick Reference: T-SQL vs. MySQL Differences Used Here

| T-SQL Construct | MySQL Equivalent / Key Difference |
| :--- | :--- |
| `GO` | Client batch separator (SSMS / `sqlcmd`), not a SQL statement. |
| `NVARCHAR` + `N'...'` | Unicode text type and literal prefix (MySQL uses `VARCHAR` with `utf8mb4`). |
| `BIT` | Boolean (`0` / `1`; SQL Server has no `BOOLEAN` type). |
| `IDENTITY(1, 1)` + `SET IDENTITY_INSERT` | Equivalent to `AUTO_INCREMENT`, but inserting explicit IDs (such as sentinel `citizen_id = 0`) requires toggling `IDENTITY_INSERT ON`. |
| `DATETIME2(0)` / `SYSUTCDATETIME()` | Equivalent to `DATETIME` / `UTC_TIMESTAMP()`. |
| `AS (...) PERSISTED` | Equivalent to `GENERATED ALWAYS AS (...) STORED`. SQL Server forbids chaining one computed column to another. |
| Filtered `UNIQUE` index (`WHERE ...`) | Unlike MySQL, a plain SQL Server `UNIQUE` constraint treats two `NULL`s as duplicates. Filtered indexes allow multiple `NULL`s and ignore soft-deleted rows (`deleted_at IS NULL`). |
| `ON DELETE NO ACTION` | Equivalent to `RESTRICT`. SQL Server forbids multiple or cyclic `CASCADE` paths. |
| `MASKED WITH (FUNCTION = ...)` + `UNMASK` | Native SQL Server Dynamic Data Masking (no direct MySQL equivalent). |
| `inserted` / `deleted` in triggers | SQL Server triggers fire once per statement (set-based), not `FOR EACH ROW` (`NEW` / `OLD`). |
| `SCOPE_IDENTITY()` vs. `OUTPUT INSERTED` | On tables with `AFTER` triggers (`intake_load`, `service_request`), `pyodbc` must use `SELECT CAST(SCOPE_IDENTITY() AS INT)` instead of `OUTPUT INSERTED`. |
| `CREATE LOGIN` vs. `CREATE USER` | MySQL combines both in `'user'@'host'`; SQL Server separates server authentication (`LOGIN`) from database authorization (`USER` + `ROLE`). |
