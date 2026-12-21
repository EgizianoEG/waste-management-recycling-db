#!/usr/bin/env bash
# Fresh local setup for WasteManagementDB using sqlcmd (Git Bash, macOS, Linux).
# Usage:
#   ./database/initialize.sh                 # default server '.' (Windows Auth)
#   ./database/initialize.sh '.\SQLEXPRESS'  # SQL Express named instance
#   DB_USER=sa DB_PASSWORD=... ./database/initialize.sh localhost
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER="${1:-${DB_SERVER:-.}}"
DB_NAME="${DB_NAME:-WasteManagementDB}"

if ! command -v sqlcmd >/dev/null 2>&1; then
    echo "Error: sqlcmd not found on PATH. Install SQL Server Command Line Utilities first." >&2
    exit 1
fi

AUTH_ARGS=(-E)
if [[ -n "${DB_USER:-}" || -n "${DB_PASSWORD:-}" ]]; then
    if [[ -z "${DB_USER:-}" || -z "${DB_PASSWORD:-}" ]]; then
        echo "Error: set both DB_USER and DB_PASSWORD for SQL Authentication." >&2
        exit 1
    fi
    AUTH_ARGS=(-U "$DB_USER" -P "$DB_PASSWORD")
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

run_query() {
    local db="$1"
    local query="$2"
    sqlcmd -S "$SERVER" -d "$db" "${AUTH_ARGS[@]}" -b -I -Q "$query"
}

run_scalar() {
    local db="$1"
    local query="$2"
    sqlcmd -S "$SERVER" -d "$db" "${AUTH_ARGS[@]}" -b -I -h -1 -W -Q "SET NOCOUNT ON; $query" | tr -d '\r' | head -n 1
}

run_file() {
    local db="$1"
    local rel_path="$2"
    local file_path="$SCRIPT_DIR/$rel_path"
    echo "[$db] $rel_path"
    sqlcmd -S "$SERVER" -d "$db" "${AUTH_ARGS[@]}" -b -I -f 65001 -i "$file_path"
}

generate_password() {
    if command -v openssl >/dev/null 2>&1; then
        printf 'Aa1!%s' "$(openssl rand -base64 24 | tr -d '\r\n')"
    else
        python -c 'import secrets, base64; print("Aa1!" + base64.b64encode(secrets.token_bytes(24)).decode())'
    fi
}

existing_logins="$(run_scalar master "SELECT COUNT(*) FROM sys.server_principals WHERE name LIKE 'login[_]wm[_]%';")"
if [[ "$existing_logins" != "0" ]]; then
    echo "Existing project logins found ($existing_logins). Fresh setup stopped without modifying anything." >&2
    exit 1
fi

existing_db="$(run_scalar master "SELECT CASE WHEN DB_ID(N'$DB_NAME') IS NULL THEN 0 ELSE 1 END;")"
if [[ "$existing_db" != "0" ]]; then
    echo "Existing database '$DB_NAME' found. Fresh setup stopped without modifying anything." >&2
    exit 1
fi

echo "[master] CREATE DATABASE [$DB_NAME]"
run_query master "CREATE DATABASE [$DB_NAME];"

for folder in 01_ddl 02_constraints_indexes 05_seed 03_views_synonyms; do
    while IFS= read -r sql_file; do
        rel="${sql_file#"$SCRIPT_DIR"/}"
        run_file "$DB_NAME" "$rel"
    done < <(find "$SCRIPT_DIR/$folder" -maxdepth 1 -type f -name '*.sql' | sort)
done

# Replace the 6 placeholder login passwords in a temporary copy before running against master.
logins_src="$SCRIPT_DIR/04_security_roles/01_create_logins.sql"
logins_tmp="$TMP_DIR/01_create_logins.sql"
cred_dir="${LOCALAPPDATA:-${HOME}/.local/share}"
mkdir -p "$cred_dir"
cred_file="$cred_dir/${DB_NAME}-logins-$(date +%Y%m%d-%H%M%S).env"
umask 077
: > "$cred_file"

count=0
while IFS= read -r line || [[ -n "$line" ]]; do
    if [[ "$line" =~ ^([[:space:]]*CREATE[[:space:]]+LOGIN[[:space:]]+([A-Za-z0-9_]+)[[:space:]]+WITH[[:space:]]+PASSWORD[[:space:]]*=[[:space:]]*N?)\'[^\']*\'(.*)$ ]]; then
        prefix="${BASH_REMATCH[1]}"
        login_name="${BASH_REMATCH[2]}"
        suffix="${BASH_REMATCH[3]}"
        password="$(generate_password)"
        printf '%s=%s\n' "$login_name" "$password" >> "$cred_file"
        printf "%s'%s'%s\n" "$prefix" "$password" "$suffix" >> "$logins_tmp"
        count=$((count + 1))
    else
        printf '%s\n' "$line" >> "$logins_tmp"
    fi
done < "$logins_src"

if [[ "$count" -ne 6 ]]; then
    echo "Error: expected 6 CREATE LOGIN statements in 01_create_logins.sql, found $count." >&2
    exit 1
fi

chmod 600 "$cred_file"
echo "Generated login passwords saved to: $cred_file"

echo "[master] 04_security_roles/01_create_logins.sql"
sqlcmd -S "$SERVER" -d master "${AUTH_ARGS[@]}" -b -I -i "$logins_tmp"

run_file "$DB_NAME" "04_security_roles/02_create_users_and_roles.sql"
run_file "$DB_NAME" "04_security_roles/verify_rbac.sql"
