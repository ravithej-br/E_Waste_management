"""
backend/organizations/schemas.py
────────────────────────────────
Pydantic schemas for recycling organization registration, discovery, and profile management.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class OrganizationRegisterRequest(BaseModel):
    email: EmailStr
    username: Optional[str] = Field(None, min_length=3, max_length=64)
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2, max_length=128)
    phone: Optional[str] = Field(None, max_length=32)
    company_name: str = Field(..., min_length=2, max_length=255)
    auth_number: str = Field(..., min_length=3, max_length=128)
    issuing_authority: str = Field("KSPCB", max_length=64)
    address: Optional[str] = Field(None, max_length=500)
    city: str = Field("Bengaluru", max_length=100)
    service_area_pin: str = Field(..., min_length=6, max_length=6)
    service_radius_km: float = Field(15.0, ge=1.0, le=100.0)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    website: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    accepted_categories: List[str] = Field(..., min_length=1)


class OrganizationUpdateRequest(BaseModel):
    company_name: Optional[str] = Field(None, min_length=2, max_length=255)
    auth_number: Optional[str] = Field(None, min_length=3, max_length=128)
    issuing_authority: Optional[str] = Field(None, max_length=64)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    service_area_pin: Optional[str] = Field(None, min_length=6, max_length=6)
    service_radius_km: Optional[float] = Field(None, ge=1.0, le=100.0)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    contact_phone: Optional[str] = Field(None, max_length=32)
    contact_email: Optional[EmailStr] = None
    website: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    accepted_categories: Optional[List[str]] = None


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    company_name: str
    auth_number: str
    issuing_authority: str
    address: Optional[str] = None
    city: str = "Bengaluru"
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
    verification_status: str
    is_verified: bool
    is_demo_sample: bool = False
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    distance_km: Optional[float] = None
    google_maps_url: Optional[str] = None
    created_at: Optional[datetime] = None
