"""
backend/auth/schemas.py
───────────────────────
Pydantic v2 schemas for User & Organization/Vendor authentication,
profile updates, and token exchanges.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserSignup(BaseModel):
    """Payload for registering a citizen/individual user."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, description="Unique username")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")
    full_name: str = Field(..., min_length=2, max_length=128, description="Citizen's full name")
    phone: Optional[str] = Field(None, max_length=32, description="Contact phone number")
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field("Bengaluru", max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)


class VendorSignup(BaseModel):
    """Payload for registering an e-waste recycling organization / vendor."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, description="Unique username")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")
    full_name: str = Field(..., min_length=2, max_length=128, description="Contact person full name")
    phone: Optional[str] = Field(None, max_length=32, description="Official contact phone number")
    company_name: str = Field(..., min_length=2, max_length=128, description="Registered enterprise name")
    auth_number: str = Field(..., min_length=3, max_length=64, description="Statutory license / authorization number")
    issuing_authority: str = Field("KSPCB", max_length=64, description="Regulatory body (e.g. KSPCB, CPCB)")
    address: Optional[str] = Field(None, max_length=500, description="Facility street address")
    city: str = Field("Bengaluru", max_length=100)
    service_area_pin: str = Field(..., min_length=6, max_length=6, description="Base 6-digit postal PIN code")
    service_radius_km: float = Field(15.0, ge=1.0, le=100.0, description="Operating service radius in kilometers")
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    website: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    accepted_categories: List[str] = Field(..., min_length=1, description="List of e-waste categories accepted")


class UnifiedRegisterRequest(BaseModel):
    """Unified /api/auth/register payload supporting both user and organization signup."""
    role: str = Field("user", description="'user' or 'organization' ('vendor')")
    email: EmailStr
    username: Optional[str] = Field(None, min_length=3, max_length=64)
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2, max_length=128)
    phone: Optional[str] = Field(None, max_length=32)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field("Bengaluru", max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    # Organization fields (required when role is organization/vendor)
    company_name: Optional[str] = Field(None, min_length=2, max_length=128)
    auth_number: Optional[str] = Field(None, min_length=3, max_length=64)
    issuing_authority: str = Field("KSPCB", max_length=64)
    service_area_pin: Optional[str] = Field(None, min_length=6, max_length=6)
    service_radius_km: float = Field(15.0, ge=1.0, le=100.0)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    website: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    accepted_categories: Optional[List[str]] = None


class UserProfileUpdate(BaseModel):
    """Editable user profile fields."""
    full_name: Optional[str] = Field(None, min_length=2, max_length=128)
    phone: Optional[str] = Field(None, max_length=32)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    pin_code: Optional[str] = Field(None, max_length=10)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)


class LoginRequest(BaseModel):
    """Payload for standard JSON login (supports email_or_username or email)."""
    email_or_username: Optional[str] = Field(None, description="Email address or username")
    email: Optional[str] = Field(None, description="Email alias")
    password: str = Field(..., description="Account password")


class TokenResponse(BaseModel):
    """Response returned upon successful authentication."""
    access_token: str
    token_type: str = "bearer"
    role: str
    role_display: str = "user"
    user_id: int
    username: str
    full_name: str
    email: Optional[str] = None
    vendor_status: Optional[str] = None
    organization_id: Optional[int] = None


class VendorProfileOut(BaseModel):
    """Public/administrative view of an organization's accreditation profile."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    auth_number: str
    issuing_authority: str
    address: Optional[str] = None
    city: Optional[str] = "Bengaluru"
    service_area_pin: str
    service_radius_km: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None
    accepted_categories: List[str]
    approval_status: str
    verification_status: Optional[str] = None
    is_demo_sample: bool = False
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None


class UserOut(BaseModel):
    """Public profile view of an authenticated user."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    phone: Optional[str] = None
    role: str
    role_display: str = "user"
    address: Optional[str] = None
    city: Optional[str] = None
    pin_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_active: bool
    created_at: Optional[datetime] = None
    vendor_profile: Optional[VendorProfileOut] = None
    organization: Optional[VendorProfileOut] = None
