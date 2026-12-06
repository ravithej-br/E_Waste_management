"""
backend/auth/security.py
────────────────────────
Cryptographic security utilities for EcoScan AI:
  - Password hashing with bcrypt (plus PBKDF2 backward-compatible verification)
  - JWT token generation and decoding using pyjwt
"""

import sys
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Dict, Any
import bcrypt
import jwt

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import JWT_SECRET_KEY, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

STATIC_DEMO_SALT = "ecoscan_demo_salt_2026".encode("utf-8")


def hash_password(plain_password: str) -> str:
    """Hashes a plaintext password using bcrypt with a generated salt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def _hash_pbkdf2(plain_password: str) -> str:
    """Internal helper to compute PBKDF2 hash matching backend/db/seed.py."""
    key = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), STATIC_DEMO_SALT, 100000)
    return key.hex()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies plaintext password against hashed password.
    Supports standard bcrypt hashes ($2b$) and PBKDF2 demo seed hashes.
    """
    if not hashed_password or not plain_password:
        return False

    # Check bcrypt
    if hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
        try:
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            return False

    # Check PBKDF2 demo seed hash
    if len(hashed_password) == 64:  # SHA-256 hex string
        computed = _hash_pbkdf2(plain_password)
        return computed == hashed_password

    return False


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Generates a cryptographically signed JWT access token.
    Includes subject (user_id), username, role, and expiration timestamp.
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "iat": now,
        "exp": expire,
        "iss": "ecoscan-ai-platform",
    })
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decodes and validates a JWT token signature and expiration.
    Raises jwt.PyJWTError on invalid or expired token.
    """
    payload = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        issuer="ecoscan-ai-platform",
    )
    return payload
