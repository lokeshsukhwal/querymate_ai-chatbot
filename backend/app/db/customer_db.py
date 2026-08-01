"""
Dynamic per-customer SQLite connection manager.

Each tenant has its own SQLite database file living under
`CUSTOMER_DB_DIR/<customer_id>.db`. This module resolves the file path,
verifies it exists (customers must be initialized from the template first),
and hands out a raw DB-API connection scoped to a single request -- kept
deliberately simple (read-mostly, short-lived connections) since the JD
calls for a lightweight design, not a full ORM per tenant.
"""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import CustomerNotInitializedError


def _db_path(customer_id: str) -> Path:
    settings = get_settings()
    safe_id = "".join(c for c in customer_id if c.isalnum() or c in ("-", "_"))
    return Path(settings.CUSTOMER_DB_DIR) / f"{safe_id}.db"


def customer_db_exists(customer_id: str) -> bool:
    return _db_path(customer_id).exists()


def initialize_customer_db(customer_id: str, template_sql_path: str | None = None) -> Path:
    """Create a new customer database from the host-supplied schema template."""
    settings = get_settings()
    target = _db_path(customer_id)
    if target.exists():
        return target
    template = Path(template_sql_path or settings.CUSTOMER_DB_TEMPLATE_PATH)
    conn = sqlite3.connect(target)
    try:
        if template.exists():
            conn.executescript(template.read_text())
        conn.commit()
    finally:
        conn.close()
    return target


def get_customer_connection(customer_id: str) -> sqlite3.Connection:
    path = _db_path(customer_id)
    if not path.exists():
        raise CustomerNotInitializedError(
            f"No database has been initialized for customer '{customer_id}'. "
            "The host platform must provide a template to initialize this customer first."
        )
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    # Defensive defaults: read-heavy workload, keep connections short-lived.
    conn.execute("PRAGMA query_only = OFF")  # writes still allowed at connection level; enforced at SQL-validation layer
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def backup_customer_db(customer_id: str, destination_dir: str) -> Path:
    src = _db_path(customer_id)
    dest = Path(destination_dir) / src.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest
