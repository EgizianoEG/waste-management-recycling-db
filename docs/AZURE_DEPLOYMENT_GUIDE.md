# Azure Cloud Deployment & Remote Database Client Guide

**Project:** Waste Management & Recycling System (`CNC314`, Fall 2026)
**Target Cloud Stack:** Azure SQL Database (`Basic` 5 DTU) + Azure App Service Linux (`B1`)
**Monthly Cost Ceiling:** **~\$18.04 / month** (fixed-rate SKUs — cannot spike above \$20/month)

> [!IMPORTANT]
> **Security:** Never commit real SQL passwords, JWT secrets, or `.env` files to Git. Replace all `<PLACEHOLDER>` values below with generated secrets stored locally (for example, in `%LOCALAPPDATA%\WasteManagementDB-azure-logins.env`) or in Azure App Service Application Settings.

---

## 1. Architecture & Budget Breakdown

Both the FastAPI backend and the React + Vite frontend share a single Linux `B1` App Service Plan so adding the GUI costs **\$0 extra/month**:

| Resource | Azure Service | Region | SKU / Tier | Fixed Monthly Ceiling |
| :--- | :--- | :--- | :--- | :--- |
| `rg-wastemanagement-prod` | Resource Group | `polandcentral` | — | \$0.00 |
| `sql-wm-cnc314-spa` | Azure SQL Logical Server | `spaincentral` | Public access, TLS 1.2 | \$0.00 |
| `WasteManagementDB` | Azure SQL Database | `spaincentral` | **Basic** (5 DTU, 2 GB, Local backup) | **~\$4.90 / mo** |
| `asp-wm-cnc314` | App Service Plan (Linux) | `austriaeast` | **B1** (1.75 GB RAM, Always On) | **~\$13.14 / mo** |
| `app-wm-cnc314-api` | App Service Web App (Python 3.12) | `austriaeast` | Shared `asp-wm-cnc314` | \$0.00 extra |
| `app-wm-cnc314-gui` | App Service Web App (Python 3.12 SPA) | `austriaeast` | Shared `asp-wm-cnc314` | \$0.00 extra |
| **Total Fixed Ceiling** | | | | **~\$18.04 / mo** |

**Live Demo Endpoints:**
- **Live Web GUI:** <https://app-wm-cnc314-gui.azurewebsites.net>
- **Live API Swagger UI:** <https://app-wm-cnc314-api.azurewebsites.net/docs>
- **Live API Health Check:** <https://app-wm-cnc314-api.azurewebsites.net/health>

*(Note: Azure for Students subscriptions enforce an allowed-regions policy and per-region SKU quotas; if a region reports capacity/quota limits, pick another allowed European region such as `spaincentral`, `austriaeast`, `polandcentral`, `germanywestcentral`, or `switzerlandnorth`.)*

---

## 2. Provisioning Azure Resources (Azure CLI)

Sign in with `az login` and verify the active subscription (`az account show`):

```powershell
# 1. Create Resource Group
az group create --name rg-wastemanagement-prod --location polandcentral

# 2. Create Azure SQL Logical Server (public access enabled for remote clients like DataGrip)
az sql server create `
  --name sql-wm-cnc314-spa `
  --resource-group rg-wastemanagement-prod `
  --location spaincentral `
  --admin-user wm_sqladmin `
  --admin-password "<STRONG_ADMIN_PASSWORD>" `
  --enable-public-network true `
  --minimal-tls-version 1.2

# 3. Create WasteManagementDB (Basic 5 DTU, 2 GB, Local backup redundancy)
az sql db create `
  --resource-group rg-wastemanagement-prod `
  --server sql-wm-cnc314-spa `
  --name WasteManagementDB `
  --service-objective Basic `
  --max-size 2GB `
  --backup-storage-redundancy Local

# 4. Configure SQL Firewall Rules (Azure services + your current public IP)
az sql server firewall-rule create `
  -g rg-wastemanagement-prod -s sql-wm-cnc314-spa `
  -n AllowAzureServices --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0

$myIp = (Invoke-RestMethod -Uri "https://api.ipify.org")
az sql server firewall-rule create `
  -g rg-wastemanagement-prod -s sql-wm-cnc314-spa `
  -n AllowMyDevIP --start-ip-address $myIp --end-ip-address $myIp

# 5. Create Linux B1 App Service Plan + Backend & GUI Web Apps
az appservice plan create `
  --name asp-wm-cnc314 --resource-group rg-wastemanagement-prod `
  --location austriaeast --is-linux --sku B1

az webapp create `
  --name app-wm-cnc314-api --resource-group rg-wastemanagement-prod `
  --plan asp-wm-cnc314 --runtime "PYTHON:3.12"

az webapp create `
  --name app-wm-cnc314-gui --resource-group rg-wastemanagement-prod `
  --plan asp-wm-cnc314 --runtime "PYTHON:3.12"
```

---

## 3. Initializing `WasteManagementDB` on Azure SQL

Every T-SQL script in `database/` omits `USE <database_name>;` for Azure SQL portability. Run the scripts in the order defined in [database/README.md](../database/README.md) with `sqlcmd` (`-N` enforces TLS encryption, `-f 65001` preserves UTF-8 Arabic/Unicode literals):

1. **DDL (`WasteManagementDB`):** `01_ddl/01_create_schemas.sql`, `01_ddl/02_create_tables.sql`
2. **Constraints & Indexes (`WasteManagementDB`):** `02_constraints_indexes/01_primary_and_unique_keys.sql` through `04_indexes.sql`
3. **Seed Data (`WasteManagementDB`, before triggers):** `05_seed/01_seed_sample_data.sql`, `05_seed/02_seed_extended_demo.sql`
4. **Views, Synonyms, Procedures & Triggers (`WasteManagementDB`):** `03_views_synonyms/01_views.sql` through `04_triggers.sql`
5. **Security & RBAC:**
   - Run `04_security_roles/01_create_logins.sql` and Part A of `03_create_app_service_login.sql` (`CREATE LOGIN login_wm_api`) against **`-d master`** after replacing the placeholder passwords with strong generated secrets.
   - Run `04_security_roles/02_create_users_and_roles.sql` and Part B of `03_create_app_service_login.sql` against **`-d WasteManagementDB`**.
   - Run `04_security_roles/verify_rbac.sql` against **`-d WasteManagementDB`** and confirm **8 `PASS`** checks, **0 `FAIL`**, and masked DDM output (`01XXXXXX99`, `yXXX@XXXX.com`, `0.00`).

---

## 4. Deploying the Backend API & React GUI

### 4.1 FastAPI Backend (`app-wm-cnc314-api`)

Configure App Settings (using the least-privilege `login_wm_api` service login) and startup command:

```powershell
az webapp config appsettings set `
  --name app-wm-cnc314-api --resource-group rg-wastemanagement-prod `
  --settings `
    SCM_DO_BUILD_DURING_DEPLOYMENT=true `
    APP_ENV=development `
    APP_LOG_LEVEL=INFO `
    DB_SERVER="sql-wm-cnc314-spa.database.windows.net,1433" `
    DB_NAME=WasteManagementDB `
    DB_TRUSTED_CONNECTION=no `
    DB_USER=login_wm_api `
    DB_PASSWORD="<API_SERVICE_PASSWORD>" `
    DB_ENCRYPT=yes `
    DB_TRUST_SERVER_CERT=no `
    JWT_SECRET_KEY="<STRONG_32BYTE_JWT_SECRET>" `
    JWT_EXPIRE_MINUTES=480 `
    REPORTS_SQL_DIR="database/06_reports_dql" `
    CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,https://app-wm-cnc314-gui.azurewebsites.net,https://app-wm-cnc314-api.azurewebsites.net"

az webapp config set `
  --name app-wm-cnc314-api --resource-group rg-wastemanagement-prod `
  --always-on true `
  --startup-file "python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
```

> [!WARNING]
> **Windows Zip Packaging Pitfall:** PowerShell 5.1's `Compress-Archive` writes backslash (`\`) entry paths that Linux extracts as literal flat filenames (causing `ModuleNotFoundError: No module named 'app'`). Always package Linux zip deployments using Python's `zipfile` module with POSIX `/` separators, including `backend/requirements.txt`, `backend/app/`, and `database/06_reports_dql/*.sql`.

Deploy the POSIX zip:

```powershell
az webapp deploy `
  --resource-group rg-wastemanagement-prod --name app-wm-cnc314-api `
  --src-path wm-api-deploy-posix.zip --type zip --clean true --track-status true
```

### 4.2 React + Vite Web GUI (`app-wm-cnc314-gui`)

1. Build the production bundle pointing to the live API:

   ```powershell
   Push-Location frontend
   $env:VITE_API_BASE_URL = "https://app-wm-cnc314-api.azurewebsites.net"
   npm.cmd run build
   Pop-Location
   ```

2. Package `frontend/dist/` together with a lightweight Python SPA server (`server.py` listening on `PORT=8000` that falls back unknown paths to `/index.html` so React Router routes like `/bins` and `/reports` refresh cleanly without `404`), configure `--startup-file "python server.py"` and `--always-on true`, and deploy via `az webapp deploy`.

---

## 5. Connecting Remotely via Database Clients (DataGrip, SSMS, `sqlcmd`)

### 5.1 Allow Your IP Address in the Azure SQL Firewall

Azure SQL blocks all external IPs by default. Before connecting from a new Wi-Fi network or teammate's machine, whitelist your current public IP:

```powershell
$ip = (Invoke-RestMethod -Uri "https://api.ipify.org")
az sql server firewall-rule create `
  --resource-group rg-wastemanagement-prod `
  --server sql-wm-cnc314-spa `
  --name "Allow-$env:USERNAME" `
  --start-ip-address $ip `
  --end-ip-address $ip
```

*(You can also add your IP in the **Azure Portal** → `sql-wm-cnc314-spa` → **Security → Networking** → **Add your client IPv4 address** → **Save**.)*

### 5.2 JetBrains DataGrip Setup

1. Open **DataGrip** → **File → New → Data Source → Azure SQL Database** *(or **Microsoft SQL Server**)*.
2. Fill in the **General** tab:
   - **Host:** `sql-wm-cnc314-spa.database.windows.net`
   - **Port:** `1433`
   - **Authentication:** `User & Password` (SQL Server Authentication)
   - **User:** `wm_sqladmin` *(for full DBA/admin access, or any of the 6 `login_wm_*` stakeholder logins to test RBAC & Dynamic Data Masking)*
   - **Password:** `<PASSWORD_FROM_CREDENTIAL_FILE>`
   - **Database:** `WasteManagementDB`
3. Verify the **URL** (DataGrip auto-builds this, or paste directly):

   ```text
   jdbc:sqlserver://sql-wm-cnc314-spa.database.windows.net:1433;database=WasteManagementDB;encrypt=true;trustServerCertificate=false;hostNameInCertificate=*.database.windows.net;loginTimeout=30;
   ```

4. Click **Download missing driver files** (Microsoft JDBC Driver for SQL Server) if prompted, then click **Test Connection**.
5. In the **Schemas** tab, check `dbo`, `rpt`, and `ops` under `WasteManagementDB` so all 28 tables, 8 views, 4 synonyms, 2 stored procedures, and 3 triggers appear in the Database Explorer.

### 5.3 SQL Server Management Studio (SSMS)

- **Server name:** `tcp:sql-wm-cnc314-spa.database.windows.net,1433`
- **Authentication:** `SQL Server Authentication`
- **Login / Password:** `wm_sqladmin` / `<PASSWORD>`
- **Encryption:** `Mandatory` (`Trust server certificate` unchecked)
- Under **Options → Connection Properties → Connect to database**, type `WasteManagementDB`.

### 5.4 Command Line (`sqlcmd`)

```powershell
sqlcmd -S "tcp:sql-wm-cnc314-spa.database.windows.net,1433" `
  -d WasteManagementDB `
  -U wm_sqladmin -P "<PASSWORD>" -N `
  -Q "SELECT DB_NAME() AS current_db, COUNT(*) AS smart_bins FROM dbo.smart_bin;"
```

---

## 6. Stopping Billing After Grading / Demo

Because Azure SQL `Basic` and App Service `B1` are billed hourly while provisioned, delete the resource group once the course demonstration window is over to return monthly billing to **\$0.00**:

```powershell
az group delete --name rg-wastemanagement-prod --yes --no-wait
```
