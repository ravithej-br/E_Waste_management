"""
backend/db/init_db.py
─────────────────────
Idempotent database schema initialization and lightweight column migration helper.
Safely creates all tables, foreign keys, indexes, and adds newly added columns
on existing SQLite/PostgreSQL tables without dropping existing data.
"""

import sys
from pathlib import Path
from sqlalchemy import inspect, text

# Configure UTF-8 output encoding for Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.base import Base, engine
from backend.db.models import (
    User,
    VendorProfile,
    WasteCategory,
    WasteItem,
    PickupRequest,
    RequestEvent,
    Notification,
)

# Additive column definitions for backward-compatible upgrades of existing local DBs
_COLUMN_MIGRATIONS = {
    "users": [
        ("address", "TEXT"),
        ("city", "VARCHAR(100) DEFAULT 'Bengaluru'"),
        ("pin_code", "VARCHAR(10)"),
        ("latitude", "FLOAT"),
        ("longitude", "FLOAT"),
    ],
    "vendor_profiles": [
        ("address", "TEXT"),
        ("city", "VARCHAR(100) DEFAULT 'Bengaluru'"),
        ("contact_phone", "VARCHAR(32)"),
        ("contact_email", "VARCHAR(255)"),
        ("website", "VARCHAR(255)"),
        ("description", "TEXT"),
        ("is_demo_sample", "BOOLEAN NOT NULL DEFAULT 0"),
        ("updated_at", "DATETIME"),
    ],
    "pickup_requests": [
        ("preferred_organization_id", "INTEGER"),
        ("dispatch_order_json", "TEXT"),
        ("dispatch_index", "INTEGER NOT NULL DEFAULT 0"),
        ("dispatch_expires_at", "DATETIME"),
        ("waste_item_id", "INTEGER"),
        ("quantity_count", "INTEGER NOT NULL DEFAULT 1"),
        ("approx_weight_kg", "FLOAT"),
        ("preferred_date", "VARCHAR(32)"),
        ("preferred_time", "VARCHAR(64)"),
        ("additional_instructions", "TEXT"),
        ("rejection_reason", "TEXT"),
    ],
}


def ensure_schema_columns(target_engine=engine) -> None:
    """Adds missing additive columns to existing tables idempotently."""
    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())
    with target_engine.begin() as conn:
        for table_name, columns in _COLUMN_MIGRATIONS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {c["name"] for c in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))


def init_database(target_engine=engine):
    """
    Creates all tables in the configured database (SQLite or PostgreSQL)
    and ensures any newly introduced columns exist.
    """
    print(f"Connecting to database via engine: {target_engine.url.render_as_string(hide_password=True)}")
    Base.metadata.create_all(bind=target_engine)
    ensure_schema_columns(target_engine)
    print("✅ All 7 tables initialized successfully:")
    for table_name in Base.metadata.tables.keys():
        print(f"   - {table_name}")


if __name__ == "__main__":
    init_database()
