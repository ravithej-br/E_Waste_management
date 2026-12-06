"""
backend/auth/dependencies.py
────────────────────────────
FastAPI authentication & role-based access control dependencies.
Enforces RBAC across User, Vendor, and Admin roles.
"""

from typing import List, Callable
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.db.base import get_db
from backend.db.models import User, UserRole, VendorStatus
from backend.auth.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Extracts and verifies JWT token from Authorization header.
    Returns authenticated User instance from database.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive or disabled",
        )
    return user


def require_role(*allowed_roles: UserRole) -> Callable:
    """
    Factory dependency checking if the authenticated user has one of the required roles.
    Raises 403 Forbidden if user's role does not match.
    """
    role_values = [r.value if hasattr(r, "value") else str(r) for r in allowed_roles]

    def role_dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in role_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: role '{current_user.role}' lacks permission. Required: {role_values}",
            )
        return current_user

    return role_dependency


def get_current_approved_vendor(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Validates that the authenticated caller has the VENDOR role AND has been verified
    and approved by an Administrator (VendorStatus.APPROVED).
    Unapproved/pending vendors receive 403 Forbidden.
    """
    if current_user.role != UserRole.VENDOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: caller is not a registered vendor",
        )

    profile = current_user.vendor_profile
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vendor profile not found for this account",
        )

    if profile.approval_status == VendorStatus.PENDING.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vendor account is pending administrative review. Verification required before accepting pickups.",
        )
    elif profile.approval_status == VendorStatus.REJECTED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Vendor account was rejected. Reason: {profile.rejection_reason or 'Documentation insufficient'}",
        )
    elif profile.approval_status == VendorStatus.SUSPENDED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vendor account is currently suspended by administration.",
        )
    elif profile.approval_status != VendorStatus.APPROVED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Vendor status '{profile.approval_status}' does not allow pickup operations.",
        )

    return current_user


def get_current_admin(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
) -> User:
    """Convenience dependency returning authenticated Administrator."""
    return current_user
