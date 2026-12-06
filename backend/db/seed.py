"""
backend/db/seed.py
──────────────────
Database seeding script populating initial roles, demo users, and pickup workflow data.
All company and vendor names are strictly FICTITIOUS demo placeholders for academic evaluation.
"""

import sys
import uuid
import hashlib
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Configure UTF-8 output encoding for Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.base import Base, engine, SessionLocal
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


def hash_password(password: str) -> str:
    """PBKDF2 SHA-256 secure password hashing with static demo salt."""
    salt = "ecoscan_demo_salt_2026".encode("utf-8")
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return key.hex()


def seed_database():
    """Initializes schema and seeds realistic, compliant demo accounts."""
    print("--- Starting Database Seeding ---")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        existing_admin = db.query(User).filter_by(username="admin").first()
        if existing_admin:
            print("ℹ️ Database already contains demo users. Skipping re-seed.")
            return

        now = datetime.now(timezone.utc)

        # ─────────────────────────────────────────────────────────────
        # 1. ADMIN USER
        # ─────────────────────────────────────────────────────────────
        admin = User(
            email="admin@ecoscan.org",
            username="admin",
            password_hash=hash_password("AdminPassword@123"),
            full_name="EcoScan System Administrator",
            phone="+91 80 2234 5678",
            role=UserRole.ADMIN.value,
            is_active=True,
            created_at=now - timedelta(days=30),
        )
        db.add(admin)
        db.flush()

        # ─────────────────────────────────────────────────────────────
        # 2. APPROVED DEMO VENDOR (Fictitious Recycler)
        # ─────────────────────────────────────────────────────────────
        vendor_approved_user = User(
            email="vendor@kspcb-demo.in",
            username="demo_vendor_approved",
            password_hash=hash_password("VendorPassword@123"),
            full_name="Rajesh Kumar (Accredited Recycler)",
            phone="+91 80 2839 0001",
            role=UserRole.VENDOR.value,
            is_active=True,
            created_at=now - timedelta(days=20),
        )
        db.add(vendor_approved_user)
        db.flush()

        vendor_approved_profile = VendorProfile(
            user_id=vendor_approved_user.id,
            company_name="[DEMO FICTITIOUS] Bengaluru Green Recovery Pvt Ltd",
            auth_number="KSPCB/WMC/DEMO/2026/01",
            issuing_authority="KSPCB",
            service_area_pin="560058",  # Peenya Industrial Area
            service_radius_km=25.0,
            latitude=13.0285,
            longitude=77.5197,
            accepted_categories=["battery", "cfl_bulb", "pcb", "keyboard", "mobile_phone"],
            approval_status=VendorStatus.APPROVED.value,
            approved_by_id=admin.id,
            approved_at=now - timedelta(days=19),
            created_at=now - timedelta(days=20),
        )
        db.add(vendor_approved_profile)

        # ─────────────────────────────────────────────────────────────
        # 3. PENDING DEMO VENDOR (Unapproved, to verify permission guards)
        # ─────────────────────────────────────────────────────────────
        vendor_pending_user = User(
            email="pending@peenya-demo.in",
            username="demo_vendor_pending",
            password_hash=hash_password("VendorPassword@123"),
            full_name="Ananya Sharma (New Applicant)",
            phone="+91 80 4112 3344",
            role=UserRole.VENDOR.value,
            is_active=True,
            created_at=now - timedelta(days=2),
        )
        db.add(vendor_pending_user)
        db.flush()

        vendor_pending_profile = VendorProfile(
            user_id=vendor_pending_user.id,
            company_name="[DEMO FICTITIOUS] Karnataka Urban Circular Solutions LLP",
            auth_number="CPCB/EPR/DEMO/PENDING/2026",
            issuing_authority="CPCB",
            service_area_pin="560064",  # Yelahanka
            service_radius_km=15.0,
            latitude=13.1007,
            longitude=77.5963,
            accepted_categories=["mobile_phone", "battery"],
            approval_status=VendorStatus.PENDING.value,
            created_at=now - timedelta(days=2),
        )
        db.add(vendor_pending_profile)

        # ─────────────────────────────────────────────────────────────
        # 4. CITIZEN DEMO USER
        # ─────────────────────────────────────────────────────────────
        citizen_user = User(
            email="user@citizendemo.in",
            username="citizen_priya",
            password_hash=hash_password("UserPassword@123"),
            full_name="Priya Swaminathan (Citizen)",
            phone="+91 98765 43210",
            role=UserRole.USER.value,
            is_active=True,
            created_at=now - timedelta(days=15),
        )
        db.add(citizen_user)
        db.flush()

        # ─────────────────────────────────────────────────────────────
        # 5. DEMO SAMPLE PICKUP REQUESTS & AUDIT LOGS
        # ─────────────────────────────────────────────────────────────
        # Request 1: Open requested pickup (visible to approved vendors, private details masked)
        req1 = PickupRequest(
            tracking_id=f"ECO-REQ-{uuid.uuid4().hex[:8].upper()}",
            user_id=citizen_user.id,
            item_category="battery",
            estimated_quantity="3 units (Laptop Li-ion battery packs)",
            hazard_level="HIGH",
            status=PickupStatus.REQUESTED.value,
            locality="Koramangala 4th Block",
            pin_code="560034",
            address_line="Flat 402, Green Glen Apartments, 80 Feet Road, Koramangala 4th Block",
            contact_phone="+91 98765 43210",
            latitude=12.9352,
            longitude=77.6245,
            photo_consent=True,
            photo_filename="sample_battery_pickup.jpg",
            created_at=now - timedelta(hours=3),
            updated_at=now - timedelta(hours=3),
        )
        db.add(req1)
        db.flush()

        # Audit Event for Request 1
        event1 = RequestEvent(
            request_id=req1.id,
            actor_id=citizen_user.id,
            previous_status=None,
            new_status=PickupStatus.REQUESTED.value,
            notes="Citizen submitted pickup request for 3 damaged laptop battery packs.",
            timestamp=now - timedelta(hours=3),
        )
        db.add(event1)

        # Request 2: Accepted & Scheduled pickup (assigned to approved vendor)
        req2 = PickupRequest(
            tracking_id=f"ECO-REQ-{uuid.uuid4().hex[:8].upper()}",
            user_id=citizen_user.id,
            vendor_id=vendor_approved_user.id,
            item_category="pcb",
            estimated_quantity="5 kg (Mixed desktop computer motherboards)",
            hazard_level="MEDIUM",
            status=PickupStatus.SCHEDULED.value,
            locality="Indiranagar",
            pin_code="560038",
            address_line="No. 45, 12th Main Road, HAL 2nd Stage, Indiranagar",
            contact_phone="+91 98765 43210",
            latitude=12.9784,
            longitude=77.6408,
            photo_consent=True,
            photo_filename="sample_pcb_motherboards.jpg",
            scheduled_date=now + timedelta(days=1),
            created_at=now - timedelta(days=1),
            updated_at=now - timedelta(hours=5),
        )
        db.add(req2)
        db.flush()

        # Audit Events for Request 2
        db.add(RequestEvent(
            request_id=req2.id,
            actor_id=citizen_user.id,
            previous_status=None,
            new_status=PickupStatus.REQUESTED.value,
            notes="Citizen requested pickup for 5 kg printed circuit boards.",
            timestamp=now - timedelta(days=1),
        ))
        db.add(RequestEvent(
            request_id=req2.id,
            actor_id=vendor_approved_user.id,
            previous_status=PickupStatus.REQUESTED.value,
            new_status=PickupStatus.ACCEPTED.value,
            notes="Vendor accepted request. Private street address unmasked.",
            timestamp=now - timedelta(hours=12),
        ))
        db.add(RequestEvent(
            request_id=req2.id,
            actor_id=vendor_approved_user.id,
            previous_status=PickupStatus.ACCEPTED.value,
            new_status=PickupStatus.SCHEDULED.value,
            notes=f"Pickup scheduled for {(now + timedelta(days=1)).strftime('%Y-%m-%d 10:30 AM')}.",
            timestamp=now - timedelta(hours=5),
        ))

        # Notification for citizen
        notif1 = Notification(
            user_id=citizen_user.id,
            title="Pickup Scheduled",
            message=f"Vendor '{vendor_approved_profile.company_name}' scheduled pickup for your PCB batch on {(now + timedelta(days=1)).strftime('%d %b %Y')}.",
            link=f"/requests/{req2.tracking_id}",
            created_at=now - timedelta(hours=5),
        )
        db.add(notif1)

        db.commit()
        print("✅ Database successfully seeded with:")
        print("   1. Admin: admin@ecoscan.org (Password: AdminPassword@123)")
        print("   2. Approved Vendor: vendor@kspcb-demo.in (Password: VendorPassword@123)")
        print("   3. Pending Vendor: pending@peenya-demo.in (Password: VendorPassword@123)")
        print("   4. Citizen User: user@citizendemo.in (Password: UserPassword@123)")
        print(f"   5. Sample Requests: {req1.tracking_id} (Requested), {req2.tracking_id} (Scheduled)")

    except Exception as e:
        db.rollback()
        print(f"❌ Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
