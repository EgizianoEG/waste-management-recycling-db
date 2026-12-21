"""Structured stdlib logging setup with secret-safe key-value output."""

from __future__ import annotations

import logging
import sys


class KeyValueFormatter(logging.Formatter):
    """Formats log records as readable key=value lines."""

    def format(self, record: logging.LogRecord) -> str:
        ts = self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S%z")
        base = f"ts={ts} level={record.levelname} logger={record.name} msg={record.getMessage()!r}"
        extras: list[str] = []
        for key in ("request_id", "method", "path", "status", "duration_ms", "error_code"):
            val = getattr(record, key, None)
            if val is not None:
                extras.append(f"{key}={val}")
        if record.exc_info:
            extras.append(f"exc={self.formatException(record.exc_info)!r}")
        return " ".join([base, *extras])


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(KeyValueFormatter())
    root.handlers.clear()
    root.addHandler(handler)
    # Keep uvicorn access logs from double-printing alongside our middleware
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
