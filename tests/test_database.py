"""
tests/test_database.py
──────────────────────
Comprehensive test suite verifying Phase 6 Database Models, Relationships,
Lifecycle States, and Privacy Masking Rules.
"""

import sys
import uuid
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.base import Base
from backend.db.models import (
    User,
    VendorProfile,
    PickupRequest,
    RequestEvent,
    Notification,
    UserRole,
    VendorStatus,
    PickupStatus,
)
from backend.db.seed import hash_password


@pytest.fixture(scope="function")
def db_session():
    """In-memory SQLite session fixture for isolated database testing."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_table_creation(db_session):
    """Verify all 5 tables are registered in metadata and created."""
    tables = Base.metadata.tables.keys()
    assert "users" in tables
    assert "vendor_profiles" in tables
    assert "pickup_requests" in tables
    assert "request_events" in tables
    assert "notifications" in tables


def test_user_creation_and_roles(db_session):
    """Verify user account creation with roles."""
    user = User(
        email="test_user@example.com",
        username="test_user",
        password_hash=hash_password("Secret123"),
        full_name="Test User",
        role=UserRole.USER.value,
    )
    db_session.add(user)
    db_session.commit()

    queried = db_session.query(User).filter_by(username="test_user").first()
    assert queried is not None
    assert queried.role == "user"
    assert queried.is_active is True
    assert queried.to_dict()["email"] == "test_user@example.com"


def test_vendor_profile_relationship_and_categories(db_session):
    """Verify vendor profile 1-to-1 relationship, categories JSON getter/setter, and approval status."""
    vendor_user = User(
        email="vendor@test.com",
        username="test_vendor",
        password_hash=hash_password("Vendor123"),
        full_name="Test Recycler",
        role=UserRole.VENDOR.value,
    )
    db_session.add(vendor_user)
    db_session.commit()

    profile = VendorProfile(
        user_id=vendor_user.id,
        company_name="[DEMO FICTITIOUS] Eco Clean Tech",
        auth_number="KSPCB/TEST/2026",
        issuing_authority="KSPCB",
        service_area_pin="560001",
        service_radius_km=20.0,
        accepted_categories=["battery", "cfl_bulb"],
        approval_status=VendorStatus.PENDING.value,
    )
    db_session.add(profile)
    db_session.commit()

    queried_vendor = db_session.query(User).filter_by(username="test_vendor").first()
    assert queried_vendor.vendor_profile is not None
    assert queried_vendor.vendor_profile.company_name == "[DEMO FICTITIOUS] Eco Clean Tech"
    assert "battery" in queried_vendor.vendor_profile.accepted_categories
    assert "cfl_bulb" in queried_vendor.vendor_profile.accepted_categories
    assert queried_vendor.vendor_profile.approval_status == "pending"


def test_pickup_request_privacy_masking(db_session):
    """Verify privacy rule: street address & phone are masked until vendor acceptance."""
    user = User(
        email="citizen@test.com",
        username="citizen_test",
        password_hash=hash_password("Pass123"),
        full_name="Citizen Tester",
        phone="+91 99999 88888",
    )
    db_session.add(user)
    db_session.commit()

    req = PickupRequest(
        tracking_id=f"ECO-REQ-{uuid.uuid4().hex[:8].upper()}",
        user_id=user.id,
        item_category="battery",
        estimated_quantity="2 laptop batteries",
        hazard_level="HIGH",
        status=PickupStatus.REQUESTED.value,
        locality="Whitefield",
        pin_code="560066",
        address_line="Tower 3, Flat 12B, Prestige Ozone, Whitefield",
        contact_phone="+91 99999 88888",
    )
    db_session.add(req)
    db_session.commit()

    # 1. Unassigned / Masked View (for open vendor pool)
    masked = req.to_dict(mask_private_details=True)
    assert masked["locality"] == "Whitefield"
    assert masked["pin_code"] == "560066"
    assert "Restricted" in masked["address_line"]
    assert "Protected" in masked["contact_phone"]
    assert "Tower 3" not in masked["address_line"]

    # 2. Accepted / Unmasked View (only after vendor accepts)
    unmasked = req.to_dict(mask_private_details=False)
    assert unmasked["address_line"] == "Tower 3, Flat 12B, Prestige Ozone, Whitefield"
    assert unmasked["contact_phone"] == "+91 99999 88888"


def test_request_events_audit_trail(db_session):
    """Verify request event immutable audit logging."""
    user = User(
        email="audit_user@test.com",
        username="audit_user",
        password_hash=hash_password("Pass123"),
        full_name="Audit Tester",
    )
    db_session.add(user)
    db_session.commit()

    req = PickupRequest(
        tracking_id="ECO-AUDIT-001",
        user_id=user.id,
        item_category="pcb",
        estimated_quantity="1 kg",
        hazard_level="MEDIUM",
        status=PickupStatus.REQUESTED.value,
        locality="Jayanagar",
        pin_code="560041",
        address_line="10th Main, Jayanagar 4th Block",
        contact_phone="+91 98888 77777",
    )
    db_session.add(req)
    db_session.commit()

    event = RequestEvent(
        request_id=req.id,
        actor_id=user.id,
        previous_status=None,
        new_status=PickupStatus.REQUESTED.value,
        notes="Citizen submitted request for pickup.",
    )
    db_session.add(event)
    db_session.commit()

    queried_req = db_session.query(PickupRequest).filter_by(tracking_id="ECO-AUDIT-001").first()
    assert len(queried_req.events) == 1
    assert queried_req.events[0].new_status == "requested"
    assert queried_req.events[0].actor.username == "audit_user"


def test_notification_creation(db_session):
    """Verify notification creation and read-status toggle."""
    user = User(
        email="notif_user@test.com",
        username="notif_user",
        password_hash=hash_password("Pass123"),
        full_name="Notif Tester",
    )
    db_session.add(user)
    db_session.commit()

    notif = Notification(
        user_id=user.id,
        title="Pickup Scheduled",
        message="A certified recycler scheduled pickup for tomorrow.",
    )
    db_session.add(notif)
    db_session.commit()

    queried_notif = db_session.query(Notification).filter_by(user_id=user.id).first()
    assert queried_notif is not None
    assert queried_notif.is_read is False

    queried_notif.is_read = True
    db_session.commit()
    assert db_session.query(Notification).filter_by(user_id=user.id).first().is_read is True
