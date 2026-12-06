"""
backend/auth/__init__.py
────────────────────────
Role-Based Authentication and Authorization Package for EcoScan AI.
"""

from backend.auth.security import hash_password, verify_password, create_access_token, decode_access_token
from backend.auth.dependencies import (
    get_current_user,
    require_role,
    get_current_approved_vendor,
    get_current_admin,
)
from backend.auth.router import auth_router

__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_access_token",
    "get_current_user",
    "require_role",
    "get_current_approved_vendor",
    "get_current_admin",
    "auth_router",
]
