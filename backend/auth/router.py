"""
backend/auth/router.py
──────────────────────
FastAPI APIRouter handling registration, login, JWT token issuance,
profile management, and role-guarded verification endpoints.
"""

import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.db.base import get_db
from backend.db.models import Notification, User, VendorProfile, UserRole, VendorStatus
from backend.auth.schemas import (
    UserSignup,
    VendorSignup,
    UnifiedRegisterRequest,
    UserProfileUpdate,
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
from backend.pickups.geo_lookup import lookup_pin_coordinates

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication & Roles"])


def _role_display(role: str) -> str:
    return "organization" if role in ("vendor", "organization") else role


def _generate_unique_username(db: Session, email: str, preferred: str | None = None) -> str:
    base = preferred.strip().lower() if preferred else email.split("@")[0].lower()
    base = re.sub(r"[^a-z0-9_]", "_", base)[:48] or "user"
    candidate = base
    while db.query(User).filter(User.username == candidate).first():
        candidate = f"{base[:40]}_{uuid.uuid4().hex[:5]}"
    return candidate


def _serialize_user(user: User) -> UserOut:
    profile_data = user.vendor_profile.to_dict() if user.vendor_profile else None
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
        role_display=_role_display(user.role),
        address=user.address,
        city=user.city,
        pin_code=user.pin_code,
        latitude=user.latitude,
        longitude=user.longitude,
        is_active=user.is_active,
        created_at=user.created_at,
        vendor_profile=profile_data,
        organization=profile_data,
    )


def _create_vendor_account(db: Session, payload: VendorSignup) -> TokenResponse:
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is already taken")
    if db.query(VendorProfile).filter(VendorProfile.auth_number == payload.auth_number).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Authorization/License number is already registered")

    lat, lon = payload.latitude, payload.longitude
    if lat is None or lon is None:
        lat, lon, _ = lookup_pin_coordinates(payload.service_area_pin)

    new_user = User(
        email=payload.email.lower(),
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        role=UserRole.VENDOR.value,
        address=payload.address,
        city=payload.city,
        pin_code=payload.service_area_pin,
        latitude=lat,
        longitude=lon,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    vendor_profile = VendorProfile(
        user_id=new_user.id,
        company_name=payload.company_name,
        auth_number=payload.auth_number,
        issuing_authority=payload.issuing_authority,
        address=payload.address or f"PIN {payload.service_area_pin}, {payload.city}",
        city=payload.city,
        service_area_pin=payload.service_area_pin,
        service_radius_km=payload.service_radius_km,
        latitude=lat,
        longitude=lon,
        contact_phone=payload.phone,
        contact_email=payload.email.lower(),
        website=payload.website,
        description=payload.description,
        approval_status=VendorStatus.PENDING.value,
        is_demo_sample=False,
    )
    vendor_profile.accepted_categories = payload.accepted_categories
    db.add(vendor_profile)
    db.flush()

    # Notify admins of pending organization verification
    admins = db.query(User).filter(User.role == UserRole.ADMIN.value, User.is_active.is_(True)).all()
    for admin in admins:
        db.add(
            Notification(
                user_id=admin.id,
                title="New Organization Verification Request",
                message=f"'{payload.company_name}' ({payload.auth_number}) registered and awaits approval.",
                link="/admin/organizations",
            )
        )

    db.commit()
    db.refresh(new_user)

    token = create_access_token(data={"sub": str(new_user.id), "username": new_user.username, "role": new_user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=new_user.role,
        role_display="organization",
        user_id=new_user.id,
        username=new_user.username,
        full_name=new_user.full_name,
        email=new_user.email,
        vendor_status=VendorStatus.PENDING.value,
        organization_id=vendor_profile.id,
    )


@auth_router.post(
    "/signup/user",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new citizen/user account",
)
def signup_user(payload: UserSignup, db: Session = Depends(get_db)):
    """Registers an individual citizen to scan e-waste and submit pickup requests."""
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered")
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is already taken")

    lat, lon = None, None
    if payload.pin_code:
        lat, lon, _ = lookup_pin_coordinates(payload.pin_code)

    new_user = User(
        email=payload.email.lower(),
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        phone=payload.phone,
        address=payload.address,
        city=payload.city or "Bengaluru",
        pin_code=payload.pin_code,
        latitude=lat,
        longitude=lon,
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
        role_display="user",
        user_id=new_user.id,
        username=new_user.username,
        full_name=new_user.full_name,
        email=new_user.email,
    )


@auth_router.post(
    "/signup/vendor",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new recycling vendor (requires admin approval)",
)
def signup_vendor(payload: VendorSignup, db: Session = Depends(get_db)):
    """Registers a recycler or collection vendor. Account remains pending until admin verification."""
    return _create_vendor_account(db, payload)


@auth_router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Unified registration endpoint for users and recycling organizations",
)
def register(payload: UnifiedRegisterRequest, db: Session = Depends(get_db)):
    requested_role = (payload.role or "user").strip().lower()
    if requested_role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration as administrator is not permitted.",
        )

    username = payload.username or _generate_unique_username(db, payload.email)

    if requested_role in ("organization", "vendor", "recycler"):
        if not payload.company_name or not payload.auth_number or not payload.service_area_pin or not payload.accepted_categories:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Organizations must provide company_name, auth_number, service_area_pin, and accepted_categories.",
            )
        vendor_payload = VendorSignup(
            email=payload.email,
            username=username,
            password=payload.password,
            full_name=payload.full_name,
            phone=payload.phone,
            company_name=payload.company_name,
            auth_number=payload.auth_number,
            issuing_authority=payload.issuing_authority,
            address=payload.address,
            city=payload.city or "Bengaluru",
            service_area_pin=payload.service_area_pin,
            service_radius_km=payload.service_radius_km,
            latitude=payload.latitude,
            longitude=payload.longitude,
            website=payload.website,
            description=payload.description,
            accepted_categories=payload.accepted_categories,
        )
        return _create_vendor_account(db, vendor_payload)

    user_payload = UserSignup(
        email=payload.email,
        username=username,
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
        address=payload.address,
        city=payload.city or "Bengaluru",
        pin_code=payload.pin_code,
    )
    return signup_user(user_payload, db)


@auth_router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate with email/username and password",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Standard JSON login returning JWT token and identity payload."""
    ident = (payload.email_or_username or payload.email or "").strip()
    if not ident:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Provide email_or_username or email.")
    user = db.query(User).filter((User.username == ident) | (User.email == ident.lower())).first()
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

    v_status = user.vendor_profile.approval_status if user.vendor_profile else None
    org_id = user.vendor_profile.id if user.vendor_profile else None

    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        role_display=_role_display(user.role),
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        vendor_status=v_status,
        organization_id=org_id,
    )


@auth_router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 compatible token endpoint for Swagger UI Authorize button",
)
def login_oauth2(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Provides OAuth2 Password grant specification compatibility."""
    user = db.query(User).filter((User.username == form_data.username) | (User.email == form_data.username.lower())).first()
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

    v_status = user.vendor_profile.approval_status if user.vendor_profile else None
    org_id = user.vendor_profile.id if user.vendor_profile else None

    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        role=user.role,
        role_display=_role_display(user.role),
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        vendor_status=v_status,
        organization_id=org_id,
    )


@auth_router.get(
    "/me",
    response_model=UserOut,
    summary="Get authenticated caller profile",
)
def get_profile(current_user: User = Depends(get_current_user)):
    """Returns the caller's verified account data and organization status if applicable."""
    return _serialize_user(current_user)


@auth_router.put(
    "/me",
    response_model=UserOut,
    summary="Update authenticated user's profile details",
)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for field in ("full_name", "phone", "address", "city", "pin_code", "latitude", "longitude"):
        val = getattr(payload, field)
        if val is not None:
            setattr(current_user, field, val)
    if payload.pin_code and (payload.latitude is None or payload.longitude is None):
        lat, lon, _ = lookup_pin_coordinates(payload.pin_code)
        current_user.latitude = lat
        current_user.longitude = lon
    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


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
