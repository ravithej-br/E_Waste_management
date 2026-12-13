"""
backend/db/models.py
────────────────────
SQLAlchemy 2.0 ORM data models for the Smart E-Waste Management Platform:
  1. User: Authentication credentials, profile location, and role-based access control.
  2. VendorProfile (Organization): Accreditation, KSPCB/CPCB license, location, and admin verification.
  3. WasteCategory: E-waste categories, hazard profiles, disposal guidance, and impact coefficients.
  4. WasteItem: Persisted AI classification scans and user manual category corrections.
  5. PickupRequest: E-waste collection requests, status machine, scheduling, and privacy-masked address.
  6. RequestEvent (StatusHistory): Immutable audit trail recording state transitions and actor timestamps.
  7. Notification: In-app alerts dispatched across request lifecycle and verification events.
"""

from datetime import datetime, timezone
import enum
import json
from typing import List
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Float,
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import relationship

from backend.db.base import Base


# ─────────────────────────────────────────────
# ENUM CONSTANTS & STATUS MAPPINGS
# ─────────────────────────────────────────────
class UserRole(str, enum.Enum):
    USER = "user"
    VENDOR = "vendor"          # Organization / Recycler account
    ORGANIZATION = "vendor"    # Alias for clarity
    ADMIN = "admin"


class VendorStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class PickupStatus(str, enum.Enum):
    REQUESTED = "requested"    # Canonical display: PENDING
    ACCEPTED = "accepted"      # Canonical display: ACCEPTED
    SCHEDULED = "scheduled"    # Canonical display: SCHEDULED
    PICKED_UP = "picked_up"    # Canonical display: PICKED_UP
    COMPLETED = "completed"    # Canonical display: RECYCLED
    CANCELLED = "cancelled"    # Canonical display: CANCELLED
    DECLINED = "declined"      # Canonical display: REJECTED
    EXPIRED = "expired"        # Canonical display: EXPIRED


CANONICAL_STATUS_MAP = {
    PickupStatus.REQUESTED.value: "PENDING",
    "pending": "PENDING",
    PickupStatus.ACCEPTED.value: "ACCEPTED",
    PickupStatus.SCHEDULED.value: "SCHEDULED",
    PickupStatus.PICKED_UP.value: "PICKED_UP",
    PickupStatus.COMPLETED.value: "RECYCLED",
    "recycled": "RECYCLED",
    PickupStatus.CANCELLED.value: "CANCELLED",
    PickupStatus.DECLINED.value: "REJECTED",
    "rejected": "REJECTED",
    PickupStatus.EXPIRED.value: "EXPIRED",
}

STATUS_INPUT_ALIASES = {
    "PENDING": PickupStatus.REQUESTED.value,
    "REQUESTED": PickupStatus.REQUESTED.value,
    "ACCEPTED": PickupStatus.ACCEPTED.value,
    "REJECTED": PickupStatus.DECLINED.value,
    "DECLINED": PickupStatus.DECLINED.value,
    "SCHEDULED": PickupStatus.SCHEDULED.value,
    "PICKED_UP": PickupStatus.PICKED_UP.value,
    "RECYCLED": PickupStatus.COMPLETED.value,
    "COMPLETED": PickupStatus.COMPLETED.value,
    "CANCELLED": PickupStatus.CANCELLED.value,
    "EXPIRED": PickupStatus.EXPIRED.value,
}


def to_canonical_status(raw_status: str) -> str:
    return CANONICAL_STATUS_MAP.get(str(raw_status).lower(), str(raw_status).upper())


def utcnow():
    return datetime.now(timezone.utc)


def _safe_json_list(raw_val) -> List[str]:
    if isinstance(raw_val, list):
        return raw_val
    if not raw_val:
        return []
    try:
        parsed = json.loads(raw_val)
        if isinstance(parsed, str):
            parsed = json.loads(parsed)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []


# ─────────────────────────────────────────────
# 1. USER MODEL
# ─────────────────────────────────────────────
class User(Base):
    """
    Stores user accounts with authentication credentials, role designation (user/vendor/admin),
    optional saved address/coordinates, active status, and timestamps.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(128), nullable=False)
    phone = Column(String(32), nullable=True)  # Masked until vendor accepts request
    role = Column(String(20), nullable=False, default=UserRole.USER.value, index=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True, default="Bengaluru")
    pin_code = Column(String(10), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    vendor_profile = relationship(
        "VendorProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="VendorProfile.user_id",
    )
    created_requests = relationship(
        "PickupRequest",
        back_populates="requester",
        foreign_keys="PickupRequest.user_id",
    )
    assigned_pickups = relationship(
        "PickupRequest",
        back_populates="assigned_vendor",
        foreign_keys="PickupRequest.vendor_id",
    )
    waste_items = relationship(
        "WasteItem",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    notifications = relationship(
        "Notification",
        back_populates="recipient",
        cascade="all, delete-orphan",
    )
    action_events = relationship("RequestEvent", back_populates="actor")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "phone": self.phone,
            "role": self.role,
            "address": self.address,
            "city": self.city,
            "pin_code": self.pin_code,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ─────────────────────────────────────────────
# 2. ORGANIZATION / VENDOR PROFILE MODEL
# ─────────────────────────────────────────────
class VendorProfile(Base):
    """
    Stores regulatory accreditation details, authorization numbers, address, GPS coordinates,
    accepted categories, and admin verification status for e-waste recycling organizations.
    """
    __tablename__ = "vendor_profiles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    company_name = Column(String(255), nullable=False)
    auth_number = Column(String(128), nullable=False)  # KSPCB or CPCB license registration number
    issuing_authority = Column(String(64), nullable=False, default="KSPCB")  # KSPCB or CPCB
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=False, default="Bengaluru")
    service_area_pin = Column(String(10), nullable=False, index=True)
    service_radius_km = Column(Float, nullable=False, default=15.0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    contact_phone = Column(String(32), nullable=True)
    contact_email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    accepted_categories_json = Column(Text, nullable=False, default="[]")
    approval_status = Column(String(20), nullable=False, default=VendorStatus.PENDING.value, index=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    is_demo_sample = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="vendor_profile", foreign_keys=[user_id])
    approver = relationship("User", foreign_keys=[approved_by_id])

    @property
    def accepted_categories(self) -> List[str]:
        return _safe_json_list(self.accepted_categories_json)

    @accepted_categories.setter
    def accepted_categories(self, categories: List[str] | str):
        if isinstance(categories, str):
            parsed = _safe_json_list(categories)
            self.accepted_categories_json = json.dumps(parsed if parsed else [categories])
        else:
            self.accepted_categories_json = json.dumps(list(categories or []))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "company_name": self.company_name,
            "auth_number": self.auth_number,
            "issuing_authority": self.issuing_authority,
            "address": self.address,
            "city": self.city,
            "service_area_pin": self.service_area_pin,
            "service_radius_km": self.service_radius_km,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "contact_phone": self.contact_phone or (self.user.phone if self.user else None),
            "contact_email": self.contact_email or (self.user.email if self.user else None),
            "website": self.website,
            "description": self.description,
            "accepted_categories": self.accepted_categories,
            "approval_status": self.approval_status,
            "verification_status": self.approval_status.upper(),
            "is_verified": self.approval_status == VendorStatus.APPROVED.value,
            "is_demo_sample": bool(self.is_demo_sample),
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


Organization = VendorProfile


# ─────────────────────────────────────────────
# 3. WASTE CATEGORY MODEL
# ─────────────────────────────────────────────
class WasteCategory(Base):
    """
    Stores supported e-waste categories, hazard classification, safe disposal guidance,
    and documented estimation parameters for environmental impact calculations.
    """
    __tablename__ = "waste_categories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    slug = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(128), nullable=False)
    hazard_level = Column(String(32), nullable=False, default="MODERATE")
    description = Column(Text, nullable=True)
    toxic_compounds_json = Column(Text, nullable=False, default="[]")
    safe_handling_json = Column(Text, nullable=False, default="[]")
    storage_tips_json = Column(Text, nullable=False, default="[]")
    disposal_method = Column(Text, nullable=True)
    extra_care_notes = Column(Text, nullable=True)
    source_reference = Column(Text, nullable=True)
    avg_weight_kg = Column(Float, nullable=False, default=0.5)
    co2_saved_per_kg = Column(Float, nullable=False, default=1.5)
    is_model_supported = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    @property
    def toxic_compounds(self) -> List[str]:
        return _safe_json_list(self.toxic_compounds_json)

    @toxic_compounds.setter
    def toxic_compounds(self, value: List[str]):
        self.toxic_compounds_json = json.dumps(list(value or []))

    @property
    def safe_handling(self) -> List[str]:
        return _safe_json_list(self.safe_handling_json)

    @safe_handling.setter
    def safe_handling(self, value: List[str]):
        self.safe_handling_json = json.dumps(list(value or []))

    @property
    def storage_tips(self) -> List[str]:
        return _safe_json_list(self.storage_tips_json)

    @storage_tips.setter
    def storage_tips(self, value: List[str]):
        self.storage_tips_json = json.dumps(list(value or []))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "slug": self.slug,
            "display_name": self.display_name,
            "hazard_level": self.hazard_level,
            "description": self.description,
            "toxic_compounds": self.toxic_compounds,
            "safe_handling": self.safe_handling,
            "storage_tips": self.storage_tips,
            "disposal_method": self.disposal_method,
            "extra_care_notes": self.extra_care_notes,
            "source_reference": self.source_reference,
            "avg_weight_kg": self.avg_weight_kg,
            "co2_saved_per_kg": self.co2_saved_per_kg,
            "is_model_supported": self.is_model_supported,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ─────────────────────────────────────────────
# 4. WASTE ITEM (AI SCAN RECORD) MODEL
# ─────────────────────────────────────────────
class WasteItem(Base):
    """
    Persists AI classification scans, confidence scores, and manual user corrections.
    """
    __tablename__ = "waste_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    scan_uuid = Column(String(36), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    predicted_category = Column(String(64), nullable=False, index=True)
    final_category = Column(String(64), nullable=False, index=True)
    manual_corrected = Column(Boolean, default=False, nullable=False)
    confidence = Column(Float, nullable=False)
    threshold_used = Column(Float, nullable=False, default=0.65)
    is_confident = Column(Boolean, default=True, nullable=False)
    top_3_json = Column(Text, nullable=False, default="[]")
    image_filename = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="waste_items")

    @property
    def top_3(self) -> list:
        try:
            data = json.loads(self.top_3_json)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "scan_uuid": self.scan_uuid,
            "user_id": self.user_id,
            "predicted_category": self.predicted_category,
            "final_category": self.final_category,
            "manual_corrected": self.manual_corrected,
            "confidence": self.confidence,
            "threshold_used": self.threshold_used,
            "is_confident": self.is_confident,
            "top_3": self.top_3,
            "image_filename": self.image_filename,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ─────────────────────────────────────────────
# 5. PICKUP REQUEST MODEL
# ─────────────────────────────────────────────
class PickupRequest(Base):
    """
    Tracks door-to-door e-waste pickup dispatches through an audited lifecycle state machine
    from request to safe recycling.
    """
    __tablename__ = "pickup_requests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tracking_id = Column(String(36), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vendor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    preferred_organization_id = Column(Integer, ForeignKey("vendor_profiles.id", ondelete="SET NULL"), nullable=True, index=True)
    dispatch_order_json = Column(Text, nullable=True)
    dispatch_index = Column(Integer, nullable=False, default=0)
    dispatch_expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    waste_item_id = Column(Integer, ForeignKey("waste_items.id", ondelete="SET NULL"), nullable=True, index=True)

    # Item details
    item_category = Column(String(64), nullable=False, index=True)
    estimated_quantity = Column(String(64), nullable=False)
    quantity_count = Column(Integer, nullable=False, default=1)
    approx_weight_kg = Column(Float, nullable=True)
    hazard_level = Column(String(32), nullable=False)

    # Lifecycle state machine
    status = Column(String(32), nullable=False, default=PickupStatus.REQUESTED.value, index=True)

    # Privacy Partition: Public Locality vs Masked Private Address
    locality = Column(String(128), nullable=False)
    pin_code = Column(String(10), nullable=False, index=True)
    address_line = Column(Text, nullable=False)
    contact_phone = Column(String(32), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # User preferred window & instructions
    preferred_date = Column(String(32), nullable=True)
    preferred_time = Column(String(64), nullable=True)
    additional_instructions = Column(Text, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # Photo consent & lifecycle
    photo_consent = Column(Boolean, default=False, nullable=False)
    photo_filename = Column(String(255), nullable=True)

    # Scheduling & completion
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    requester = relationship("User", foreign_keys=[user_id], back_populates="created_requests")
    assigned_vendor = relationship("User", foreign_keys=[vendor_id], back_populates="assigned_pickups")
    preferred_organization = relationship("VendorProfile", foreign_keys=[preferred_organization_id])
    waste_item = relationship("WasteItem", foreign_keys=[waste_item_id])
    events = relationship(
        "RequestEvent",
        back_populates="request",
        order_by="RequestEvent.timestamp.asc()",
        cascade="all, delete-orphan",
    )

    def to_dict(self, mask_private_details: bool = True) -> dict:
        data = {
            "id": self.id,
            "tracking_id": self.tracking_id,
            "user_id": self.user_id,
            "vendor_id": self.vendor_id,
            "preferred_organization_id": self.preferred_organization_id,
            "dispatch_expires_at": self.dispatch_expires_at.isoformat() if self.dispatch_expires_at else None,
            "waste_item_id": self.waste_item_id,
            "item_category": self.item_category,
            "estimated_quantity": self.estimated_quantity,
            "quantity_count": self.quantity_count,
            "approx_weight_kg": self.approx_weight_kg,
            "hazard_level": self.hazard_level,
            "status": self.status,
            "canonical_status": to_canonical_status(self.status),
            "locality": self.locality,
            "pin_code": self.pin_code,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "preferred_date": self.preferred_date,
            "preferred_time": self.preferred_time,
            "additional_instructions": self.additional_instructions,
            "rejection_reason": self.rejection_reason,
            "photo_consent": self.photo_consent,
            "photo_filename": self.photo_filename if self.photo_consent else None,
            "scheduled_date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

        if mask_private_details:
            data["address_line"] = f"[Restricted to Accepted Vendor - Locality: {self.locality}]"
            data["contact_phone"] = "[Protected - Released upon Pickup Acceptance]"
        else:
            data["address_line"] = self.address_line
            data["contact_phone"] = self.contact_phone

        return data


# ─────────────────────────────────────────────
# 6. REQUEST EVENT / STATUS HISTORY MODEL
# ─────────────────────────────────────────────
class RequestEvent(Base):
    """
    Immutable audit log recording every state transition, actor ID, and regulatory event
    in a pickup request's lifecycle.
    """
    __tablename__ = "request_events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    request_id = Column(Integer, ForeignKey("pickup_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    previous_status = Column(String(32), nullable=True)
    new_status = Column(String(32), nullable=False)
    notes = Column(Text, nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    # Relationships
    request = relationship("PickupRequest", back_populates="events")
    actor = relationship("User", back_populates="action_events")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "request_id": self.request_id,
            "actor_id": self.actor_id,
            "previous_status": self.previous_status,
            "new_status": self.new_status,
            "canonical_status": to_canonical_status(self.new_status),
            "notes": self.notes,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


StatusHistory = RequestEvent


# ─────────────────────────────────────────────
# 7. NOTIFICATION MODEL
# ─────────────────────────────────────────────
class Notification(Base):
    """
    Stores in-app alerts and status change notifications dispatched to users and organizations.
    """
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(128), nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String(255), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    # Relationships
    recipient = relationship("User", back_populates="notifications")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "link": self.link,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
