# Backend API (FastAPI + `pyodbc` + Microsoft SQL Server)

Lean unversioned REST API for the **Waste Management & Recycling System** (`CNC314`, Fall 2026).
Design & decisions: [docs/design/BACKEND_DECISIONS.md](../docs/design/BACKEND_DECISIONS.md) | [ARCHITECTURE.md](../ARCHITECTURE.md) | [docs/plans/backend-plan.md](../docs/plans/backend-plan.md).

---

## 1. Prerequisites

- **Python 3.11–3.13** (Windows: use `py -3.13`, avoiding MSYS2 `mingw64` Python which lacks prebuilt `win_amd64` wheels for `pyodbc` and `pydantic-core`).
- **Microsoft SQL Server** (`WasteManagementDB` initialized via `database/` scripts) and **ODBC Driver 17 or 18 for SQL Server**.
- **macOS / Linux native `pyodbc` prerequisites** (install before `pip install -r requirements.txt`):
  - macOS (Homebrew): `brew install unixodbc && brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release && HOMEBREW_ACCEPT_EULA=Y brew install msodbcsql18`
  - Ubuntu/Debian: install `unixodbc-dev` and Microsoft's `msodbcsql18` package from `packages.microsoft.com`.

---

## 2. Local Setup

### Windows (Git Bash)

```bash
cd backend
py -3.13 -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

### macOS / Linux

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env`:
- Set a random `JWT_SECRET_KEY` (`python -c "import secrets; print(secrets.token_urlsafe(32))"`).
- Local SQL Server Developer uses `DB_SERVER=localhost`; Express uses `DB_SERVER=localhost\SQLEXPRESS`.
- Keep `DB_TRUSTED_CONNECTION=yes` for Windows Authentication, or switch to `no` with `DB_USER` / `DB_PASSWORD` for SQL Auth or Azure SQL.

---

## 3. Seeded Demo Passwords (Temporary Fix for Old Local Databases)

New setups initialized from the updated `database/05_seed/01_seed_sample_data.sql` already have valid PBKDF2-HMAC-SHA256 hashes. If your local `WasteManagementDB` was already populated with the old placeholder hashes, run this temporary fix script once from `backend/` in Git Bash:

```bash
python scripts/update_seed_passwords.py
```

All 10 seeded accounts then share the development password **`DemoPass#2026`** (roles: `admin_kareem`, `disp_salma`, `drv_hassan`, `drv_tarek`, `drv_mahmoud`, `insp_nadia`, `insp_omar`, `anly_dina`, `cit_youssef`, `cit_mona`).

---

## 4. Run Locally

From `backend/` in Git Bash (with `.venv` activated):

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Or without activating `.venv`, invoke the venv Python directly using **forward slashes**:

```bash
./.venv/Scripts/python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health probe: `http://127.0.0.1:8000/health`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI 3.1 contract (for React + Vite): `http://127.0.0.1:8000/openapi.json`
