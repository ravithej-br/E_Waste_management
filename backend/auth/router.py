"""
backend/auth/router.py
──────────────────────
FastAPI APIRouter handling registration, login, JWT token issuance,
profile inspection, and role-guarded verification endpoints.
"""

import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.db.base import get_db
from backend.db.models import User, VendorProfile, UserRole, VendorStatus
from backend.auth.schemas import (
    UserSignup,
    VendorSignup,
    LoginRequest,
    TokenResponse,
    UserOut,
)
from backend.auth.security import hash_password, verify_password, create_access_token
from backend.auth.dependencies import (
    get_current_user,
    get_current_approved_vendor,
    get_current_admin,
)

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication & Roles"])


@auth_router.post(
    "/signup/user",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen/user account",
)
def signup_user(payload: UserSignup, db: Session = Depends(get_db)):
    """Registers an individual citizen to scan e-waste and submit pickup requests."""
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is already taken")

    new_user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        role=UserRole.USER.value,
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(data={"sub": str(new_user.id), "username": new_user.username, "role": new_user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=new_user.role,
        user_id=new_user.id,
        username=new_user.username,
        full_name=new_user.full_name,
    )


@auth_router.post(
    "/signup/vendor",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new recycling vendor (requires admin approval)",
)
def signup_vendor(payload: VendorSignup, db: Session = Depends(get_db)):
    """Registers a recycler or collection vendor. Account remains pending until admin verification."""
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is already taken")
    if db.query(VendorProfile).filter(VendorProfile.auth_number == payload.auth_number).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Authorization/License number is already registered")

    new_user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    vendor_profile = VendorProfile(
        user_id=new_user.id,
        company_name=payload.company_name,
        auth_number=payload.auth_number,
        issuing_authority=payload.issuing_authority,
        service_area_pin=payload.service_area_pin,
        service_radius_km=payload.service_radius_km,
        accepted_categories=json.dumps(payload.accepted_categories),
        approval_status=VendorStatus.PENDING.value,
    )
    db.add(vendor_profile)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(data={"sub": str(new_user.id), "username": new_user.username, "role": new_user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=new_user.role,
        user_id=new_user.id,
        username=new_user.username,
        full_name=new_user.full_name,
        vendor_status=VendorStatus.PENDING.value,
    )


@auth_router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with email/username and password",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Standard JSON login returning JWT token and identity payload."""
    ident = payload.email_or_username.strip()
    user = db.query(User).filter((User.username == ident) | (User.email == ident)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive or disabled",
        )

    v_status = None
    if user.vendor_profile:
        v_status = user.vendor_profile.approval_status

    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        vendor_status=v_status,
    )


@auth_router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 compatible token endpoint for Swagger UI Authorize button",
)
def login_oauth2(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Provides OAuth2 Password grant specification compatibility."""
    user = db.query(User).filter((User.username == form_data.username) | (User.email == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    v_status = None
    if user.vendor_profile:
        v_status = user.vendor_profile.approval_status

    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        vendor_status=v_status,
    )


@auth_router.get(
    "/me",
    response_model=UserOut,
    summary="Get authenticated caller profile",
)
def get_profile(current_user: User = Depends(get_current_user)):
    """Returns the caller's verified account data and vendor status if applicable."""
    profile_data = None
    if current_user.vendor_profile:
        vp = current_user.vendor_profile
        categories = []
        try:
            categories = json.loads(vp.accepted_categories) if vp.accepted_categories else []
        except Exception:
            categories = [vp.accepted_categories] if vp.accepted_categories else []

        profile_data = {
            "id": vp.id,
            "company_name": vp.company_name,
            "auth_number": vp.auth_number,
            "issuing_authority": vp.issuing_authority,
            "service_area_pin": vp.service_area_pin,
            "service_radius_km": vp.service_radius_km,
            "accepted_categories": categories,
            "approval_status": vp.approval_status,
            "approved_at": vp.approved_at,
            "rejection_reason": vp.rejection_reason,
        }

    return UserOut(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        full_name=current_user.full_name,
        phone=current_user.phone,
        role=current_user.role,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        vendor_profile=profile_data,
    )


# ─────────────────────────────────────────────
# ROLE-GUARDED TEST / VERIFICATION ENDPOINTS
# ─────────────────────────────────────────────
@auth_router.get(
    "/test/vendor-only",
    summary="Test endpoint requiring Approved Vendor role",
)
def test_vendor_only(current_vendor: User = Depends(get_current_approved_vendor)):
    """Only approved vendors can access this endpoint. Pending/rejected vendors get 403."""
    return {
        "status": "success",
        "message": f"Hello authorized vendor '{current_vendor.vendor_profile.company_name}'!",
        "approval_status": current_vendor.vendor_profile.approval_status,
    }


@auth_router.get(
    "/test/admin-only",
    summary="Test endpoint requiring Administrator role",
)
def test_admin_only(current_admin: User = Depends(get_current_admin)):
    """Only system administrators can access this endpoint."""
    return {
        "status": "success",
        "message": f"Welcome Admin {current_admin.full_name}. Full system access granted.",
    }
