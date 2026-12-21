"""pyodbc connection management with native ODBC pooling and Driver 18->17 fallback."""

from __future__ import annotations

from collections.abc import Generator, Iterator
from contextlib import contextmanager

import pyodbc

from app.core.config import Settings, get_settings

# Enable native ODBC Driver Manager connection pooling for sync FastAPI threads.
pyodbc.pooling = True

PREFERRED_DRIVERS = (
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
)


def resolve_odbc_driver(settings: Settings) -> str:
    if settings.db_driver.strip():
        return settings.db_driver.strip()
    available = set(pyodbc.drivers())
    for candidate in PREFERRED_DRIVERS:
        if candidate in available:
            return candidate
    raise RuntimeError(
        "No supported Microsoft SQL Server ODBC driver found (expected ODBC Driver 18 or 17). "
        "See backend/README.md for installation instructions."
    )


def build_connection_string(settings: Settings) -> str:
    driver = resolve_odbc_driver(settings)
    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={settings.db_server}",
        f"DATABASE={settings.db_name}",
        f"Encrypt={'yes' if settings.db_encrypt else 'no'}",
        f"TrustServerCertificate={'yes' if settings.db_trust_server_cert else 'no'}",
    ]
    if settings.db_trusted_connection:
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={settings.db_user}")
        parts.append(f"PWD={settings.db_password}")
    return ";".join(parts) + ";"


class DatabaseSession:
    """Thin wrapper over a pooled pyodbc connection with autocommit disabled."""

    def __init__(self, conn: pyodbc.Connection) -> None:
        self._conn = conn
        self._tx_depth = 0

    def cursor(self) -> pyodbc.Cursor:
        return self._conn.cursor()

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        try:
            self._conn.rollback()
        except pyodbc.Error:
            pass
        self._conn.close()

    @contextmanager
    def transaction(self) -> Iterator[pyodbc.Cursor]:
        """Execute one or more statements atomically, committing on outermost exit."""
        cursor = self._conn.cursor()
        self._tx_depth += 1
        try:
            yield cursor
            if self._tx_depth == 1:
                self._conn.commit()
        except Exception:
            if self._tx_depth == 1:
                self._conn.rollback()
            raise
        finally:
            self._tx_depth -= 1
            cursor.close()


def open_connection(settings: Settings | None = None) -> pyodbc.Connection:
    cfg = settings or get_settings()
    conn_str = build_connection_string(cfg)
    return pyodbc.connect(conn_str, autocommit=False, timeout=15)


def get_db() -> Generator[DatabaseSession, None, None]:
    """FastAPI dependency returning a pooled SQL Server session per request."""
    session = DatabaseSession(open_connection())
    try:
        yield session
    finally:
        session.close()
