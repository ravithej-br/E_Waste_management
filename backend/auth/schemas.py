"""
backend/auth/schemas.py
───────────────────────
Pydantic v2 schemas for User & Vendor authentication, profile responses,
and token exchanges.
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


class VendorSignup(BaseModel):
    """Payload for registering an accredited e-waste vendor or collection partner."""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, description="Unique username")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")
    full_name: str = Field(..., min_length=2, max_length=128, description="Contact person full name")
    phone: Optional[str] = Field(None, max_length=32, description="Official contact phone number")
    company_name: str = Field(..., min_length=2, max_length=128, description="Registered enterprise name")
    auth_number: str = Field(..., min_length=3, max_length=64, description="Statutory license / authorization number")
    issuing_authority: str = Field("KSPCB", max_length=64, description="Regulatory body (e.g. KSPCB, CPCB)")
    service_area_pin: str = Field(..., min_length=6, max_length=6, description="Base 6-digit postal PIN code in Bengaluru")
    service_radius_km: float = Field(15.0, ge=1.0, le=100.0, description="Operating service radius in kilometers")
    accepted_categories: List[str] = Field(..., min_length=1, description="List of e-waste categories vendor is licensed to collect")


class LoginRequest(BaseModel):
    """Payload for standard JSON login."""
    email_or_username: str = Field(..., description="Email address or username")
    password: str = Field(..., description="Account password")


class TokenResponse(BaseModel):
    """Response returned upon successful authentication."""
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int
    username: str
    full_name: str
    vendor_status: Optional[str] = None


class VendorProfileOut(BaseModel):
    """Public/administrative view of a vendor's accreditation profile."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    auth_number: str
    issuing_authority: str
    service_area_pin: str
    service_radius_km: float
    accepted_categories: List[str]
    approval_status: str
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
    is_active: bool
    created_at: Optional[datetime] = None
    vendor_profile: Optional[VendorProfileOut] = None
