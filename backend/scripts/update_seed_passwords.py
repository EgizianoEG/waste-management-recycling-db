"""Temporary fix: replace old placeholder hashes with PBKDF2-HMAC-SHA256.

Only needed if your local WasteManagementDB was already populated before
database/05_seed/01_seed_sample_data.sql was updated. Remove once the seed
data is finalized.

Usage (from backend/ in Git Bash):
    python scripts/update_seed_passwords.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import open_connection  # noqa: E402
from app.core.security import hash_password  # noqa: E402

DEMO_PASSWORD = "DemoPass#2026"

SEEDED_SALTS: tuple[tuple[str, str], ...] = (
    ("admin_kareem", "salt_adm_01"),
    ("disp_salma", "salt_dsp_01"),
    ("drv_hassan", "salt_drv_01"),
    ("drv_tarek", "salt_drv_02"),
    ("drv_mahmoud", "salt_drv_03"),
    ("insp_nadia", "salt_ins_01"),
    ("insp_omar", "salt_ins_02"),
    ("anly_dina", "salt_anl_01"),
    ("cit_youssef", "salt_cit_01"),
    ("cit_mona", "salt_cit_02"),
)


def main() -> None:
    conn = open_connection()
    try:
        cursor = conn.cursor()
        updated = 0
        for username, salt in SEEDED_SALTS:
            digest = hash_password(DEMO_PASSWORD, salt)
            cursor.execute(
                """
                UPDATE dbo.user_account
                SET password_hash = ?, password_salt = ?, failed_login_count = 0, locked_until = NULL
                WHERE username = ? AND deleted_at IS NULL
                """,
                (digest, salt, username),
            )
            updated += cursor.rowcount
        conn.commit()
        print(f"Updated {updated} seeded user_account rows to PBKDF2-HMAC-SHA256 ({DEMO_PASSWORD}).")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main()
