"""
backend/pickups/schemas.py
──────────────────────────
Pydantic v2 schemas for E-Waste Pickup Requests, Scheduling, Status Transitions,
Audit Trail Events, and Privacy Masking.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class PickupCreateRequest(BaseModel):
    """Citizen input payload to request a door-to-door pickup."""
    item_category: str = Field(..., description="E-waste category matching classes.json (e.g. 'battery', 'pcb')")
    estimated_quantity: str = Field(..., min_length=1, max_length=64, description="Quantity or weight (e.g. '2 laptops', '5 kg')")
    locality: str = Field(..., min_length=2, max_length=128, description="Public neighbourhood/locality in Bengaluru")
    pin_code: str = Field(..., min_length=6, max_length=6, description="6-digit postal code")
    address_line: str = Field(..., min_length=5, description="Full street/flat address (private, masked until accepted)")
    contact_phone: str = Field(..., min_length=7, max_length=32, description="Contact phone (private, masked until accepted)")
    hazard_level: Optional[str] = Field(None, description="Hazard rating (CRITICAL, HIGH, MODERATE, LOW)")
    photo_consent: bool = Field(False, description="Explicit consent to retain photo for collection verification")
    photo_filename: Optional[str] = Field(None, max_length=255, description="Optional staged photo token from /predict when photo_consent=True")
    notes: Optional[str] = Field(None, description="Optional special handling notes")


class PickupScheduleRequest(BaseModel):
    """Vendor input payload to confirm a collection appointment."""
    scheduled_date: datetime = Field(..., description="Agreed pickup date and time")
    notes: Optional[str] = Field(None, max_length=500, description="Coordination or vehicle arrival notes")


class PickupActionRequest(BaseModel):
    """Generic payload for transition actions (mark picked up, complete, cancel)."""
    notes: Optional[str] = Field(None, max_length=500, description="Notes documenting the transition or completion proof")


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
    notes: Optional[str] = None
    timestamp: datetime


class PickupResponse(BaseModel):
    """Detailed view of a pickup request with role-aware privacy masking."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_id: str
    user_id: int
    requester_name: Optional[str] = None
    vendor_id: Optional[int] = None
    vendor_company: Optional[str] = None
    item_category: str
    estimated_quantity: str
    hazard_level: str
    status: str
    locality: str
    pin_code: str
    address_line: str
    contact_phone: str
    photo_consent: bool
    scheduled_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    distance_km: Optional[float] = None
    events: Optional[List[RequestEventOut]] = None
