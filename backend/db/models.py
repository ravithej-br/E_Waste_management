"""
backend/db/models.py
────────────────────
SQLAlchemy 2.0 ORM data models for the Role-Based E-Waste Platform:
  1. User: Authentication credentials and role-based access control.
  2. VendorProfile: Accreditation, KSPCB/CPCB license, service area, and approval status.
  3. PickupRequest: E-waste collection requests, status machine, and privacy-masked address.
  4. RequestEvent: Immutable audit trail recording state transitions and actor timestamps.
  5. Notification: In-app alerts dispatched across request lifecycle events.
"""

from datetime import datetime, timezone
import enum
import json
from typing import Optional, List
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Float,
    DateTime,
    ForeignKey,
    Text,
    Index,
)
from sqlalchemy.orm import relationship

from backend.db.base import Base


# ─────────────────────────────────────────────
# ENUM CONSTANTS
# ─────────────────────────────────────────────
class UserRole(str, enum.Enum):
    USER = "user"
    VENDOR = "vendor"
    ADMIN = "admin"


class VendorStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class PickupStatus(str, enum.Enum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    SCHEDULED = "scheduled"
    PICKED_UP = "picked_up"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DECLINED = "declined"
    EXPIRED = "expired"


def utcnow():
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────────
# 1. USER MODEL
# ─────────────────────────────────────────────
class User(Base):
    """
    Stores user accounts with authentication credentials, role designation (user/vendor/admin),
    active status, and registration timestamp.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(128), nullable=False)
    phone = Column(String(32), nullable=True)  # Masked until vendor accepts request
    role = Column(String(20), nullable=False, default=UserRole.USER.value, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    vendor_profile = relationship("VendorProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", foreign_keys="VendorProfile.user_id")
    created_requests = relationship("PickupRequest", back_populates="requester", foreign_keys="PickupRequest.user_id")
    assigned_pickups = relationship("PickupRequest", back_populates="assigned_vendor", foreign_keys="PickupRequest.vendor_id")
    notifications = relationship("Notification", back_populates="recipient", cascade="all, delete-orphan")
    action_events = relationship("RequestEvent", back_populates="actor")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "phone": self.phone,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────────
# 2. VENDOR PROFILE MODEL
# ─────────────────────────────────────────────
class VendorProfile(Base):
    """
    Stores regulatory accreditation details, authorization numbers, service area,
    and admin approval status for e-waste recyclers/collectors.
    """
    __tablename__ = "vendor_profiles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    company_name = Column(String(255), nullable=False)
    auth_number = Column(String(128), nullable=False)  # KSPCB or CPCB license registration number
    issuing_authority = Column(String(64), nullable=False, default="KSPCB")  # KSPCB or CPCB
    service_area_pin = Column(String(10), nullable=False, index=True)  # Primary base PIN code (e.g. 560058)
    service_radius_km = Column(Float, nullable=False, default=15.0)  # Service operational radius in km
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    accepted_categories_json = Column(Text, nullable=False, default="[]")  # JSON list of accepted e-waste classes
    approval_status = Column(String(20), nullable=False, default=VendorStatus.PENDING.value, index=True)
    approved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="vendor_profile", foreign_keys=[user_id])
    approver = relationship("User", foreign_keys=[approved_by_id])

    @property
    def accepted_categories(self) -> List[str]:
        try:
            return json.loads(self.accepted_categories_json)
        except Exception:
            return []

    @accepted_categories.setter
    def accepted_categories(self, categories: List[str]):
        self.accepted_categories_json = json.dumps(categories)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "company_name": self.company_name,
            "auth_number": self.auth_number,
            "issuing_authority": self.issuing_authority,
            "service_area_pin": self.service_area_pin,
            "service_radius_km": self.service_radius_km,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "accepted_categories": self.accepted_categories,
            "approval_status": self.approval_status,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ─────────────────────────────────────────────
# 3. PICKUP REQUEST MODEL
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

    # Item details
    item_category = Column(String(64), nullable=False, index=True)  # class from classes.json
    estimated_quantity = Column(String(64), nullable=False)  # e.g., "1 unit", "5 kg"
    hazard_level = Column(String(32), nullable=False)  # HIGH, CRITICAL, MEDIUM, LOW

    # Lifecycle state machine
    status = Column(String(32), nullable=False, default=PickupStatus.REQUESTED.value, index=True)

    # Privacy Partition: Public Locality vs Masked Private Address
    locality = Column(String(128), nullable=False)  # Public: visible to all eligible vendors (e.g. "Peenya")
    pin_code = Column(String(10), nullable=False, index=True)  # Public: for distance matching (e.g. "560058")
    address_line = Column(Text, nullable=False)  # PRIVATE: masked until accepted by vendor
    contact_phone = Column(String(32), nullable=False)  # PRIVATE: masked until accepted by vendor
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Photo consent & lifecycle
    photo_consent = Column(Boolean, default=False, nullable=False)
    photo_filename = Column(String(255), nullable=True)  # Erased upon request completion/cancellation

    # Scheduling & completion
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    requester = relationship("User", foreign_keys=[user_id], back_populates="created_requests")
    assigned_vendor = relationship("User", foreign_keys=[vendor_id], back_populates="assigned_pickups")
    events = relationship("RequestEvent", back_populates="request", order_by="RequestEvent.timestamp.asc()", cascade="all, delete-orphan")

    def to_dict(self, mask_private_details: bool = True) -> dict:
        """
        Enforces privacy data minimization:
        If mask_private_details is True, sensitive street address and direct phone are hidden.
        """
        data = {
            "id": self.id,
            "tracking_id": self.tracking_id,
            "user_id": self.user_id,
            "vendor_id": self.vendor_id,
            "item_category": self.item_category,
            "estimated_quantity": self.estimated_quantity,
            "hazard_level": self.hazard_level,
            "status": self.status,
            "locality": self.locality,
            "pin_code": self.pin_code,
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
# 4. REQUEST EVENT AUDIT TRAIL MODEL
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
            "notes": self.notes,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


# ─────────────────────────────────────────────
# 5. NOTIFICATION MODEL
# ─────────────────────────────────────────────
class Notification(Base):
    """
    Stores in-app alerts and status change notifications dispatched to users and vendors.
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
