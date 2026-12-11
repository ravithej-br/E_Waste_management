"""
backend/auth/dependencies.py
────────────────────────────
FastAPI authentication & role-based access control dependencies.
Enforces RBAC across User, Organization/Vendor, and Admin roles.
"""

from typing import Callable, Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.db.base import get_db
from backend.db.models import User, UserRole, VendorStatus
from backend.auth.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


def _resolve_user_from_token(token: Optional[str], db: Session, raise_on_missing: bool = True) -> Optional[User]:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        if raise_on_missing:
            raise credentials_exception
        return None

    try:
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (jwt.PyJWTError, ValueError):
        if raise_on_missing:
            raise credentials_exception
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        if raise_on_missing:
            raise credentials_exception
        return None
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive or disabled",
        )
    return user


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Extracts and verifies JWT token from Authorization header.
    Returns authenticated User instance from database.
    """
    return _resolve_user_from_token(token, db, raise_on_missing=True)


def get_current_user_optional(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Returns authenticated User if Bearer token is valid, else None."""
    if not token:
        return None
    try:
        return _resolve_user_from_token(token, db, raise_on_missing=False)
    except HTTPException:
        return None


def is_organization_role(role: Optional[str]) -> bool:
    return (role or "").lower() in (UserRole.VENDOR.value, "organization")


def require_role(*allowed_roles: UserRole | str) -> Callable:
    """
    Factory dependency checking if the authenticated user has one of the required roles.
    Accepts 'organization' and 'vendor' interchangeably for organization accounts.
    Raises 403 Forbidden if user's role does not match.
    """
    expanded_roles = set()
    for r in allowed_roles:
        val = (r.value if hasattr(r, "value") else str(r)).lower()
        expanded_roles.add(val)
        if val in ("vendor", "organization"):
            expanded_roles.update({"vendor", "organization"})

    def role_dependency(current_user: User = Depends(get_current_user)) -> User:
        if (current_user.role or "").lower() not in expanded_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: role '{current_user.role}' lacks permission. Required: {sorted(expanded_roles)}",
            )
        return current_user

    return role_dependency


def get_current_organization_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Returns authenticated organization/vendor user (even if verification is pending)."""
    if not is_organization_role(current_user.role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: caller is not a registered organization",
        )
    if not current_user.vendor_profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization profile not found for this account",
        )
    if current_user.vendor_profile.is_demo_sample:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo sample organization accounts cannot access operational features.",
        )
    return current_user


def get_current_approved_vendor(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Validates that the authenticated caller has the VENDOR/ORGANIZATION role AND has been
    verified and approved by an Administrator (VendorStatus.APPROVED).
    Unapproved/pending organizations receive 403 Forbidden.
    """
    if not is_organization_role(current_user.role):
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
    if profile.is_demo_sample:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo sample organization accounts cannot access operational features.",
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
