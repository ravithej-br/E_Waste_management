"""
backend/db/__init__.py
──────────────────────
SQLAlchemy 2.0 Database Layer for EcoScan AI.
"""

from backend.db.base import Base, engine, SessionLocal, get_db
from backend.db.models import (
    User,
    VendorProfile,
    PickupRequest,
    RequestEvent,
    Notification,
    UserRole,
    VendorStatus,
    PickupStatus,
)

__all__ = [
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "User",
    "VendorProfile",
    "PickupRequest",
    "RequestEvent",
    "Notification",
    "UserRole",
    "VendorStatus",
    "PickupStatus",
]
