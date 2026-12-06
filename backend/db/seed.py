"""
backend/db/seed.py
──────────────────
Idempotent database seeding script populating:
  1. WasteCategories (synced from classes.json & knowledge_base.json)
  2. Demo User, Organization/Vendor, and Admin accounts
  3. Clearly labelled [DEMO SAMPLE] verified & pending recycling organizations across Bengaluru
  4. Sample WasteItem AI scans and PickupRequests across lifecycle states & months
"""

import argparse
import sys
import uuid
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.base import engine, SessionLocal
from backend.db.init_db import init_database
from backend.db.models import (
    User,
    VendorProfile,
    WasteCategory,
    WasteItem,
    PickupRequest,
    RequestEvent,
    UserRole,
    VendorStatus,
    PickupStatus,
)
from backend.auth.security import hash_password
from config import ENVIRONMENT
from src.guidance.engine import load_knowledge_base
from src.utils.class_loader import get_class_names

# Documented average weights (kg/unit) & lifecycle CO2 savings factors (kg CO2e/kg recycled)
# Used ONLY for clearly labelled estimated environmental impact metrics.
CATEGORY_ESTIMATE_FACTORS = {
    "battery": (0.30, 2.40, "Portable / laptop battery packs (~0.3 kg avg); lithium/cobalt recovery avoids virgin mining."),
    "cfl_bulb": (0.12, 1.10, "Compact fluorescent lamp (~0.12 kg avg); glass/phosphor/mercury safe retort recovery."),
    "keyboard": (0.85, 1.80, "Desktop keyboard peripheral (~0.85 kg avg); ABS plastics and copper cabling recovery."),
    "mobile_phone": (0.18, 12.50, "Smartphone handset (~0.18 kg avg); high embodied carbon from PCB gold/palladium/cobalt."),
    "monitor_crt": (14.50, 1.90, "Legacy CRT monitor/TV (~14.5 kg avg); leaded funnel glass and copper yoke recovery."),
    "pcb": (0.45, 8.20, "Printed circuit board (~0.45 kg avg); precious metal & copper hydrometallurgical recovery."),
    "other": (1.00, 1.50, "General unclassified electronic waste (~1.0 kg default benchmark)."),
}


def seed_waste_categories(db) -> int:
    """Seeds WasteCategory records from classes.json and knowledge_base.json if missing."""
    kb = load_knowledge_base()
    kb_classes = kb.get("classes", {})
    model_classes = set(get_class_names())
    created = 0

    for slug, info in kb_classes.items():
        existing = db.query(WasteCategory).filter(WasteCategory.slug == slug).first()
        avg_wt, co2_factor, desc = CATEGORY_ESTIMATE_FACTORS.get(
            slug, (0.5, 1.5, "Electronic waste category.")
        )
        if not existing:
            cat = WasteCategory(
                slug=slug,
                display_name=info.get("display_name", slug.replace("_", " ").title()),
                hazard_level=info.get("hazard_level", "MODERATE"),
                description=desc,
                disposal_method=info.get("disposal_method", ""),
                extra_care_notes=info.get("extra_care_notes", ""),
                source_reference=info.get("source_reference", ""),
                avg_weight_kg=avg_wt,
                co2_saved_per_kg=co2_factor,
                is_model_supported=(slug in model_classes),
                is_active=True,
            )
            cat.toxic_compounds = info.get("toxic_compounds", [])
            cat.safe_handling = info.get("safe_handling", [])
            cat.storage_tips = info.get("storage_tips", [])
            db.add(cat)
            created += 1

    db.flush()
    return created


def _upsert_demo_user(db, email, username, password, role, reset_demo_passwords=False, **defaults):
    """Create a demo account or repair its role/active state without changing its password."""
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        user = User(
            email=email,
            username=username,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
            **defaults,
        )
        db.add(user)
        db.flush()
        return user

    username_owner = (
        db.query(User)
        .filter(User.username == username, User.id != user.id)
        .first()
    )
    if not username_owner:
        user.username = username
    user.role = role
    user.is_active = True
    if reset_demo_passwords:
        user.password_hash = hash_password(password)

    for field, value in defaults.items():
        if getattr(user, field, None) is None and value is not None:
            setattr(user, field, value)

    db.flush()
    return user


def seed_database(reset_demo_passwords=False):
    """Initializes schema/columns and seeds realistic, clearly labelled demo records."""
    if reset_demo_passwords and ENVIRONMENT != "development":
        raise RuntimeError("Demo password reset is available only in development.")

    print("--- Starting Database Initialization & Seeding ---")
    init_database(engine)
    db = SessionLocal()

    try:
        cat_count = seed_waste_categories(db)
        print(f"   • Seeded {cat_count} new waste categories.")

        now = datetime.now(timezone.utc)

        # ─────────────────────────────────────────────────────────────
        # 1. ADMIN USER
        # ─────────────────────────────────────────────────────────────
        admin = _upsert_demo_user(
            db,
            email="admin@ecoscan.org",
            username="admin",
            password="AdminPassword@123",
            role=UserRole.ADMIN.value,
            reset_demo_passwords=reset_demo_passwords,
            full_name="EcoScan System Administrator",
            phone="+91 80 2234 5678",
            city="Bengaluru",
            pin_code="560001",
            latitude=12.9716,
            longitude=77.5946,
            created_at=now - timedelta(days=90),
        )

        # ─────────────────────────────────────────────────────────────
        # 2. CITIZEN DEMO USER
        # ─────────────────────────────────────────────────────────────
        citizen_user = _upsert_demo_user(
            db,
            email="user@citizendemo.in",
            username="citizen_priya",
            password="UserPassword@123",
            role=UserRole.USER.value,
            reset_demo_passwords=reset_demo_passwords,
            full_name="Priya Swaminathan (Demo Citizen)",
            phone="+91 98765 43210",
            address="Flat 402, Green Glen Apartments, Koramangala 4th Block",
            city="Bengaluru",
            pin_code="560034",
            latitude=12.9352,
            longitude=77.6245,
            created_at=now - timedelta(days=60),
        )

        # ─────────────────────────────────────────────────────────────
        # 3. DEMO ORGANIZATIONS (VERIFIED & PENDING SAMPLES)
        # Clearly marked [DEMO SAMPLE] for academic demonstration.
        # ─────────────────────────────────────────────────────────────
        sample_orgs = [
            {
                "email": "vendor@kspcb-demo.in",
                "username": "demo_vendor_approved",
                "full_name": "Rajesh Kumar (Demo Coordinator)",
                "phone": "+91 80 2839 0001",
                "company_name": "[DEMO SAMPLE] Bengaluru Green Recovery Pvt Ltd",
                "auth_number": "KSPCB/WMC/DEMO/2026/01",
                "issuing_authority": "KSPCB",
                "address": "Plot C-14, Peenya 2nd Stage Industrial Area, Bengaluru 560058",
                "service_area_pin": "560058",
                "service_radius_km": 25.0,
                "latitude": 13.0285,
                "longitude": 77.5197,
                "website": "https://example.org/demo-peenya-recycler",
                "description": "Demo sample KSPCB-style dismantling hub in Peenya Industrial Area handling batteries, PCBs, lamps, and IT hardware.",
                "accepted_categories": ["battery", "cfl_bulb", "pcb", "keyboard", "mobile_phone", "monitor_crt"],
                "approval_status": VendorStatus.APPROVED.value,
                "days_ago": 75,
            },
            {
                "email": "koramangala.hub@ecoscan-demo.in",
                "username": "demo_org_btm",
                "full_name": "Meera Nair (Demo Hub Lead)",
                "phone": "+91 80 4168 9002",
                "company_name": "[DEMO SAMPLE] South Bengaluru Eco Drop Hub",
                "auth_number": "KSPCB/WMC/DEMO/2026/02",
                "issuing_authority": "KSPCB",
                "address": "No. 21, 16th Main, BTM Layout 2nd Stage, Bengaluru 560076",
                "service_area_pin": "560076",
                "service_radius_km": 18.0,
                "latitude": 12.9165,
                "longitude": 77.6101,
                "website": "https://example.org/demo-btm-hub",
                "description": "Demo sample urban collection center serving BTM Layout, Koramangala, and Jayanagar households.",
                "accepted_categories": ["battery", "mobile_phone", "cfl_bulb", "keyboard", "pcb"],
                "approval_status": VendorStatus.APPROVED.value,
                "days_ago": 65,
            },
            {
                "email": "whitefield.circular@ecoscan-demo.in",
                "username": "demo_org_whitefield",
                "full_name": "Karthik Rao (Demo Operations)",
                "phone": "+91 80 2658 9703",
                "company_name": "[DEMO SAMPLE] Whitefield Circular IT Recovery",
                "auth_number": "CPCB/EPR/DEMO/2026/03",
                "issuing_authority": "CPCB",
                "address": "ITPL Main Road, Mahadevapura / Whitefield, Bengaluru 560048",
                "service_area_pin": "560066",
                "service_radius_km": 22.0,
                "latitude": 12.9862,
                "longitude": 77.7011,
                "website": "https://example.org/demo-whitefield-it",
                "description": "Demo sample corporate IT asset and electronics recovery unit in East Bengaluru IT corridor.",
                "accepted_categories": ["keyboard", "mobile_phone", "pcb", "monitor_crt", "other"],
                "approval_status": VendorStatus.APPROVED.value,
                "days_ago": 55,
            },
            {
                "email": "indiranagar.depot@ecoscan-demo.in",
                "username": "demo_org_indiranagar",
                "full_name": "Deepa Shetty (Demo Manager)",
                "phone": "+91 80 4125 6604",
                "company_name": "[DEMO SAMPLE] Indiranagar Urban E-Waste Depot",
                "auth_number": "KSPCB/WMC/DEMO/2026/04",
                "issuing_authority": "KSPCB",
                "address": "No. 88, 100 Feet Road, HAL 2nd Stage, Indiranagar, Bengaluru 560038",
                "service_area_pin": "560038",
                "service_radius_km": 15.0,
                "latitude": 12.9719,
                "longitude": 77.6412,
                "website": "https://example.org/demo-indiranagar",
                "description": "Demo sample neighborhood collection point for consumer phones, batteries, keyboards, and PCBs.",
                "accepted_categories": ["mobile_phone", "battery", "keyboard", "pcb"],
                "approval_status": VendorStatus.APPROVED.value,
                "days_ago": 45,
            },
            {
                "email": "pending@peenya-demo.in",
                "username": "demo_vendor_pending",
                "full_name": "Ananya Sharma (Demo Applicant)",
                "phone": "+91 80 4112 3344",
                "company_name": "[DEMO SAMPLE] Karnataka Urban Circular Solutions LLP",
                "auth_number": "CPCB/EPR/DEMO/PENDING/2026",
                "issuing_authority": "CPCB",
                "address": "Survey 19, Yelahanka New Town, Bengaluru 560064",
                "service_area_pin": "560064",
                "service_radius_km": 15.0,
                "latitude": 13.1007,
                "longitude": 77.5963,
                "website": "https://example.org/demo-pending",
                "description": "Demo sample pending organization awaiting administrator verification before receiving pickups.",
                "accepted_categories": ["mobile_phone", "battery"],
                "approval_status": VendorStatus.PENDING.value,
                "days_ago": 2,
            },
        ]

        primary_org_user = None
        secondary_org_user = None
        for org_data in sample_orgs:
            u = _upsert_demo_user(
                db,
                email=org_data["email"],
                username=org_data["username"],
                password="VendorPassword@123",
                role=UserRole.VENDOR.value,
                reset_demo_passwords=reset_demo_passwords,
                full_name=org_data["full_name"],
                phone=org_data["phone"],
                address=org_data["address"],
                city="Bengaluru",
                pin_code=org_data["service_area_pin"],
                latitude=org_data["latitude"],
                longitude=org_data["longitude"],
                created_at=now - timedelta(days=org_data["days_ago"]),
            )

            vp = db.query(VendorProfile).filter(VendorProfile.user_id == u.id).first()
            if not vp:
                vp = VendorProfile(
                    user_id=u.id,
                    company_name=org_data["company_name"],
                    auth_number=org_data["auth_number"],
                    issuing_authority=org_data["issuing_authority"],
                    address=org_data["address"],
                    city="Bengaluru",
                    service_area_pin=org_data["service_area_pin"],
                    service_radius_km=org_data["service_radius_km"],
                    latitude=org_data["latitude"],
                    longitude=org_data["longitude"],
                    contact_phone=org_data["phone"],
                    contact_email=org_data["email"],
                    website=org_data["website"],
                    description=org_data["description"],
                    approval_status=org_data["approval_status"],
                    approved_by_id=admin.id if org_data["approval_status"] == VendorStatus.APPROVED.value else None,
                    approved_at=(now - timedelta(days=org_data["days_ago"] - 1))
                    if org_data["approval_status"] == VendorStatus.APPROVED.value
                    else None,
                    is_demo_sample=True,
                    created_at=now - timedelta(days=org_data["days_ago"]),
                )
                vp.accepted_categories = org_data["accepted_categories"]
                db.add(vp)
                db.flush()
            else:
                # Enrich existing demo profiles missing newly added metadata
                if not vp.address:
                    vp.address = org_data["address"]
                if not vp.contact_phone:
                    vp.contact_phone = org_data["phone"]
                if not vp.contact_email:
                    vp.contact_email = org_data["email"]
                if not vp.description:
                    vp.description = org_data["description"]
                vp.is_demo_sample = True
                vp.approval_status = org_data["approval_status"]
                vp.approved_by_id = (
                    admin.id
                    if org_data["approval_status"] == VendorStatus.APPROVED.value
                    else None
                )
                if org_data["approval_status"] == VendorStatus.APPROVED.value:
                    if not vp.approved_at:
                        vp.approved_at = now - timedelta(
                            days=max(org_data["days_ago"] - 1, 0)
                        )
                else:
                    vp.approved_at = None
                if not vp.accepted_categories:
                    vp.accepted_categories = org_data["accepted_categories"]

            if org_data["email"] == "vendor@kspcb-demo.in":
                primary_org_user = u
            elif org_data["email"] == "koramangala.hub@ecoscan-demo.in":
                secondary_org_user = u

        db.flush()

        # ─────────────────────────────────────────────────────────────
        # 4. SAMPLE AI SCANS (WasteItems)
        # ─────────────────────────────────────────────────────────────
        if db.query(WasteItem).count() == 0:
            sample_scans = [
                WasteItem(
                    scan_uuid=str(uuid.uuid4()),
                    user_id=citizen_user.id,
                    predicted_category="battery",
                    final_category="battery",
                    manual_corrected=False,
                    confidence=0.942,
                    threshold_used=0.65,
                    is_confident=True,
                    top_3_json=json.dumps([
                        {"label": "battery", "confidence": 0.942},
                        {"label": "mobile_phone", "confidence": 0.038},
                        {"label": "other", "confidence": 0.020},
                    ]),
                    notes="Demo scan: Swollen laptop lithium-ion battery pack",
                    created_at=now - timedelta(days=10),
                ),
                WasteItem(
                    scan_uuid=str(uuid.uuid4()),
                    user_id=citizen_user.id,
                    predicted_category="pcb",
                    final_category="pcb",
                    manual_corrected=False,
                    confidence=0.915,
                    threshold_used=0.65,
                    is_confident=True,
                    top_3_json=json.dumps([
                        {"label": "pcb", "confidence": 0.915},
                        {"label": "keyboard", "confidence": 0.055},
                        {"label": "other", "confidence": 0.030},
                    ]),
                    notes="Demo scan: Old desktop motherboard",
                    created_at=now - timedelta(days=25),
                ),
            ]
            db.add_all(sample_scans)
            db.flush()

        # ─────────────────────────────────────────────────────────────
        # 5. SAMPLE PICKUP REQUESTS (FOR END-TO-END WORKFLOW & CHARTS)
        # ─────────────────────────────────────────────────────────────
        has_demo_pickups = (
            db.query(PickupRequest)
            .filter(PickupRequest.tracking_id.like("ECO-DEMO-%"))
            .first()
        )
        if not has_demo_pickups:
            # Create historical completed pickups + active pickup for analytics & workflow
            historical_specs = [
                {
                    "days_ago": 52,
                    "category": "mobile_phone",
                    "qty_str": "4 old smartphones",
                    "qty_count": 4,
                    "weight": 0.72,
                    "hazard": "MODERATE",
                    "status": PickupStatus.COMPLETED.value,
                    "vendor_user": primary_org_user,
                    "locality": "Koramangala 4th Block",
                    "pin": "560034",
                    "address": "Flat 402, Green Glen Apartments, Koramangala 4th Block",
                    "lat": 12.9352,
                    "lon": 77.6245,
                },
                {
                    "days_ago": 28,
                    "category": "keyboard",
                    "qty_str": "6 office keyboards",
                    "qty_count": 6,
                    "weight": 5.1,
                    "hazard": "LOW",
                    "status": PickupStatus.COMPLETED.value,
                    "vendor_user": secondary_org_user or primary_org_user,
                    "locality": "BTM Layout 2nd Stage",
                    "pin": "560076",
                    "address": "18th Main Road, BTM Layout 2nd Stage",
                    "lat": 12.9165,
                    "lon": 77.6101,
                },
                {
                    "days_ago": 14,
                    "category": "cfl_bulb",
                    "qty_str": "8 intact CFL bulbs",
                    "qty_count": 8,
                    "weight": 0.96,
                    "hazard": "HIGH",
                    "status": PickupStatus.COMPLETED.value,
                    "vendor_user": primary_org_user,
                    "locality": "Malleshwaram",
                    "pin": "560003",
                    "address": "8th Cross, Sampige Road, Malleshwaram",
                    "lat": 13.0031,
                    "lon": 77.5643,
                },
            ]

            for spec in historical_specs:
                created_dt = now - timedelta(days=spec["days_ago"])
                completed_dt = created_dt + timedelta(days=2)
                v_user = spec["vendor_user"]
                pref_org_id = v_user.vendor_profile.id if (v_user and v_user.vendor_profile) else None
                pr = PickupRequest(
                    tracking_id=f"ECO-DEMO-{uuid.uuid4().hex[:6].upper()}",
                    user_id=citizen_user.id,
                    vendor_id=v_user.id if v_user else None,
                    preferred_organization_id=pref_org_id,
                    item_category=spec["category"],
                    estimated_quantity=spec["qty_str"],
                    quantity_count=spec["qty_count"],
                    approx_weight_kg=spec["weight"],
                    hazard_level=spec["hazard"],
                    status=spec["status"],
                    locality=spec["locality"],
                    pin_code=spec["pin"],
                    address_line=spec["address"],
                    contact_phone="+91 98765 43210",
                    latitude=spec["lat"],
                    longitude=spec["lon"],
                    preferred_date=(created_dt + timedelta(days=1)).strftime("%Y-%m-%d"),
                    preferred_time="10:00 AM - 01:00 PM",
                    additional_instructions="Demo historical collection record.",
                    scheduled_date=created_dt + timedelta(days=1),
                    completed_at=completed_dt,
                    created_at=created_dt,
                    updated_at=completed_dt,
                )
                db.add(pr)
                db.flush()

                db.add_all([
                    RequestEvent(
                        request_id=pr.id,
                        actor_id=citizen_user.id,
                        previous_status=None,
                        new_status=PickupStatus.REQUESTED.value,
                        notes="Citizen submitted pickup request.",
                        timestamp=created_dt,
                    ),
                    RequestEvent(
                        request_id=pr.id,
                        actor_id=v_user.id,
                        previous_status=PickupStatus.REQUESTED.value,
                        new_status=PickupStatus.ACCEPTED.value,
                        notes="Organization accepted pickup request.",
                        timestamp=created_dt + timedelta(hours=3),
                    ),
                    RequestEvent(
                        request_id=pr.id,
                        actor_id=v_user.id,
                        previous_status=PickupStatus.ACCEPTED.value,
                        new_status=PickupStatus.SCHEDULED.value,
                        notes="Collection slot scheduled.",
                        timestamp=created_dt + timedelta(hours=5),
                    ),
                    RequestEvent(
                        request_id=pr.id,
                        actor_id=v_user.id,
                        previous_status=PickupStatus.SCHEDULED.value,
                        new_status=PickupStatus.PICKED_UP.value,
                        notes="E-waste collected from citizen doorstep.",
                        timestamp=created_dt + timedelta(days=1),
                    ),
                    RequestEvent(
                        request_id=pr.id,
                        actor_id=v_user.id,
                        previous_status=PickupStatus.PICKED_UP.value,
                        new_status=PickupStatus.COMPLETED.value,
                        notes="Processed and recycled safely under E-Waste Rules 2022.",
                        timestamp=completed_dt,
                    ),
                ])

        db.commit()
        print("✅ Database successfully initialized and seeded!")
        print("   Demo accounts are ready; local credentials are documented in README.md.")
        if reset_demo_passwords:
            print("   Demo passwords were reset as explicitly requested.")

    except Exception as e:
        db.rollback()
        print(f"❌ Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize the EcoScan development database.")
    parser.add_argument(
        "--reset-demo-passwords",
        action="store_true",
        help="Reset demo account passwords (development environment only).",
    )
    args = parser.parse_args()
    seed_database(reset_demo_passwords=args.reset_demo_passwords)
