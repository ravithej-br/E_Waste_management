"""
backend/pickups/schemas.py
──────────────────────────
Pydantic v2 schemas for E-Waste Pickup Requests, Scheduling, Status Transitions,
Audit Trail Events, and Privacy Masking.
"""

from datetime import date, datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict, field_validator


class PickupCreateRequest(BaseModel):
    """Citizen input payload to request a door-to-door pickup."""
    item_category: str = Field(..., description="E-waste category matching classes.json / waste_categories")
    estimated_quantity: str = Field(..., min_length=1, max_length=64, description="Quantity description (e.g. '2 laptops')")
    quantity_count: int = Field(1, ge=1, le=10000, description="Numeric unit count for analytics")
    approx_weight_kg: Optional[float] = Field(None, ge=0.01, le=5000.0, description="Approximate weight in kg")
    locality: str = Field(..., min_length=2, max_length=128, description="Public neighbourhood/locality")
    pin_code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$", description="6-digit postal code")
    address_line: str = Field(..., min_length=5, description="Full street/flat address (private until accepted)")
    contact_phone: str = Field(..., min_length=7, max_length=32, description="Contact phone (private until accepted)")
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    preferred_date: Optional[str] = Field(None, max_length=32, description="Preferred pickup date YYYY-MM-DD")
    preferred_time: Optional[str] = Field(None, max_length=64, description="Preferred pickup time slot")
    additional_instructions: Optional[str] = Field(None, max_length=1000)
    preferred_organization_id: Optional[int] = Field(None, description="Selected verified organization profile ID")
    organization_id: Optional[int] = Field(None, description="Alias for preferred_organization_id")
    waste_item_id: Optional[int] = Field(None, description="Optional linked WasteItem AI scan ID")
    hazard_level: Optional[str] = Field(None, description="Hazard rating (CRITICAL, HIGH, MODERATE, LOW)")
    photo_consent: bool = Field(False, description="Explicit consent to attach photo for collection verification")
    photo_filename: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = Field(None, description="Optional special handling notes")

    @field_validator("preferred_date")
    @classmethod
    def validate_preferred_date(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        try:
            preferred_date = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("preferred_date must be a valid YYYY-MM-DD date.") from exc
        if preferred_date < datetime.now(timezone.utc).date():
            raise ValueError("preferred_date cannot be in the past.")
        return preferred_date.isoformat()


class PickupScheduleRequest(BaseModel):
    """Organization input payload to confirm a collection appointment."""
    scheduled_date: datetime = Field(..., description="Agreed pickup date and time")
    notes: Optional[str] = Field(None, max_length=500, description="Coordination or vehicle arrival notes")

    @field_validator("scheduled_date")
    @classmethod
    def validate_scheduled_date(cls, value: datetime) -> datetime:
        scheduled_date = value
        if scheduled_date.tzinfo is None:
            scheduled_date = scheduled_date.replace(tzinfo=timezone.utc)
        if scheduled_date <= datetime.now(timezone.utc):
            raise ValueError("scheduled_date must be in the future.")
        return scheduled_date


class PickupActionRequest(BaseModel):
    """Generic payload for transition actions (mark picked up, complete, reject, cancel)."""
    notes: Optional[str] = Field(None, max_length=500, description="Notes documenting the transition or reason")
    rejection_reason: Optional[str] = Field(None, max_length=500, description="Reason when rejecting a request")


class PickupStatusUpdateRequest(BaseModel):
    """Unified status transition payload for PATCH /api/pickups/{id}/status."""
    status: str = Field(..., description="ACCEPTED | REJECTED | SCHEDULED | PICKED_UP | RECYCLED")
    scheduled_date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=500)
    rejection_reason: Optional[str] = Field(None, max_length=500)


class RequestEventOut(BaseModel):
    """Immutable audit trail log entry."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: int
    actor_id: int
    actor_name: Optional[str] = None
    actor_role: Optional[str] = None
    previous_status: Optional[str] = None
    new_status: str
    canonical_status: Optional[str] = None
    notes: Optional[str] = None
    timestamp: datetime


class PickupResponse(BaseModel):
    """Detailed view of a pickup request with role-aware privacy masking."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_id: str
    user_id: Optional[int] = None
    requester_name: Optional[str] = None
    vendor_id: Optional[int] = None
    vendor_company: Optional[str] = None
    preferred_organization_id: Optional[int] = None
    preferred_organization_name: Optional[str] = None
    dispatch_expires_at: Optional[datetime] = None
    waste_item_id: Optional[int] = None
    item_category: str
    estimated_quantity: str
    quantity_count: int = 1
    approx_weight_kg: Optional[float] = None
    hazard_level: str
    status: str
    canonical_status: str = "PENDING"
    locality: str
    pin_code: str
    address_line: str
    contact_phone: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    preferred_date: Optional[str] = None
    preferred_time: Optional[str] = None
    additional_instructions: Optional[str] = None
    rejection_reason: Optional[str] = None
    photo_consent: bool
    photo_filename: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    dispatch_expires_at: Optional[datetime] = None
    distance_km: Optional[float] = None
    events: Optional[List[RequestEventOut]] = None
    status_history: Optional[List[RequestEventOut]] = None
