"""
Database initialization and explicit demo-data maintenance helpers.

Automatic initialization creates only the waste-category catalog. It never
creates demo accounts or removes existing user records.
"""

from sqlalchemy import or_

from backend.db.base import engine, SessionLocal
from backend.db.init_db import init_database
from backend.db.models import (
    User,
    VendorProfile,
    WasteCategory,
    WasteItem,
    PickupRequest,
    RequestEvent,
    Notification,
    UserRole,
)
from backend.photo_store import delete_staged_photo
from src.guidance.engine import load_knowledge_base
from src.utils.class_loader import get_class_names

CATEGORY_ESTIMATE_FACTORS = {
    "battery": (
        0.30,
        2.40,
        "Portable / laptop batteries (~0.3 kg avg); lithium/cobalt recovery "
        "avoids virgin mining.",
    ),
    "cfl_bulb": (
        0.12,
        1.10,
        "Compact fluorescent lamp (~0.12 kg avg); glass/phosphor/mercury safe "
        "retort recovery.",
    ),
    "keyboard": (
        0.85,
        1.80,
        "Desktop keyboard peripheral (~0.85 kg avg); ABS plastics and copper "
        "cabling recovery.",
    ),
    "mobile_phone": (
        0.18,
        12.50,
        "Smartphone handset (~0.18 kg avg); high embodied carbon from PCB "
        "gold/palladium/cobalt.",
    ),
    "monitor_crt": (
        14.50,
        1.90,
        "Legacy CRT monitor/TV (~14.5 kg avg); leaded funnel glass and copper "
        "yoke recovery.",
    ),
    "pcb": (
        0.45,
        8.20,
        "Printed circuit board (~0.45 kg avg); precious metal & copper "
        "hydrometallurgical recovery.",
    ),
    "other": (
        1.00,
        1.50,
        "General unclassified electronic waste (~1.0 kg benchmark).",
    ),
}


def seed_waste_categories(db) -> int:
    """Seed missing categories from the shared model and guidance labels."""
    kb_classes = load_knowledge_base().get("classes", {})
    model_classes = set(get_class_names())
    created = 0

    for slug, info in kb_classes.items():
        existing = (
            db.query(WasteCategory)
            .filter(WasteCategory.slug == slug)
            .first()
        )
        if existing:
            continue
        avg_wt, co2_factor, description = CATEGORY_ESTIMATE_FACTORS.get(
            slug, (0.5, 1.5, "Electronic waste category.")
        )
        category = WasteCategory(
            slug=slug,
            display_name=info.get(
                "display_name", slug.replace("_", " ").title()
            ),
            hazard_level=info.get("hazard_level", "MODERATE"),
            description=description,
            disposal_method=info.get("disposal_method", ""),
            extra_care_notes=info.get("extra_care_notes", ""),
            source_reference=info.get("source_reference", ""),
            avg_weight_kg=avg_wt,
            co2_saved_per_kg=co2_factor,
            is_model_supported=slug in model_classes,
            is_active=True,
        )
        category.toxic_compounds = info.get("toxic_compounds", [])
        category.safe_handling = info.get("safe_handling", [])
        category.storage_tips = info.get("storage_tips", [])
        db.add(category)
        created += 1

    db.flush()
    return created


def cleanup_demo_data(db) -> dict:
    """Remove identified demo records only when explicitly called."""
    all_users = (
        db.query(User)
        .filter(User.role != UserRole.ADMIN.value)
        .all()
    )
    demo_users = [
        user
        for user in all_users
        if "demo" in (user.email or "").lower()
        or "demo" in (user.username or "").lower()
        or "(demo" in (user.full_name or "").lower()
    ]

    demo_profiles = (
        db.query(VendorProfile)
        .filter(VendorProfile.is_demo_sample.is_(True))
        .all()
    )
    for profile in db.query(VendorProfile).all():
        markers = (
            (profile.company_name or "").lower(),
            (profile.auth_number or "").lower(),
            (profile.contact_email or "").lower(),
        )
        if (
            any("demo" in marker for marker in markers)
            and profile not in demo_profiles
        ):
            demo_profiles.append(profile)

    demo_profile_ids = {
        profile.id
        for profile in demo_profiles
        if profile.id is not None
    }
    demo_user_ids = {user.id for user in demo_users if user.id is not None}
    demo_user_ids.update(profile.user_id for profile in demo_profiles)

    scan_filters = [WasteItem.notes.ilike("demo %")]
    if demo_user_ids:
        scan_filters.append(WasteItem.user_id.in_(demo_user_ids))
    demo_scans = db.query(WasteItem).filter(or_(*scan_filters)).all()
    demo_scan_ids = {scan.id for scan in demo_scans if scan.id is not None}

    demo_pickups = []
    for pickup in db.query(PickupRequest).all():
        if (
            (pickup.tracking_id or "").upper().startswith("ECO-DEMO-")
            or (pickup.additional_instructions or "").lower().startswith(
                "demo "
            )
            or pickup.user_id in demo_user_ids
            or pickup.vendor_id in demo_user_ids
            or pickup.preferred_organization_id in demo_profile_ids
            or pickup.waste_item_id in demo_scan_ids
        ):
            demo_pickups.append(pickup)

    pickup_ids = {
        pickup.id
        for pickup in demo_pickups
        if pickup.id is not None
    }
    deleted_photos = sum(
        1
        for pickup in demo_pickups
        if pickup.photo_filename and delete_staged_photo(
            pickup.photo_filename
        )
    )

    events_deleted = 0
    if pickup_ids:
        events_deleted = db.query(RequestEvent).filter(
            RequestEvent.request_id.in_(pickup_ids)
        ).delete(synchronize_session=False)
    if demo_user_ids:
        events_deleted += db.query(RequestEvent).filter(
            RequestEvent.actor_id.in_(demo_user_ids)
        ).delete(synchronize_session=False)

    pickups_deleted = 0
    if pickup_ids:
        pickups_deleted = db.query(PickupRequest).filter(
            PickupRequest.id.in_(pickup_ids)
        ).delete(synchronize_session=False)

    scans_deleted = 0
    if demo_scan_ids:
        scans_deleted = db.query(WasteItem).filter(
            WasteItem.id.in_(demo_scan_ids)
        ).delete(synchronize_session=False)

    notification_filters = [
        Notification.title.ilike("%demo%"),
        Notification.message.ilike("%demo%"),
    ]
    if demo_user_ids:
        notification_filters.append(Notification.user_id.in_(demo_user_ids))
    notifications_deleted = db.query(Notification).filter(
        or_(*notification_filters)
    ).delete(synchronize_session=False)

    profiles_deleted = 0
    if demo_profile_ids:
        profiles_deleted = db.query(VendorProfile).filter(
            VendorProfile.id.in_(demo_profile_ids)
        ).delete(synchronize_session=False)

    users_deleted = 0
    if demo_user_ids:
        users_deleted = db.query(User).filter(
            User.id.in_(demo_user_ids),
            User.role != UserRole.ADMIN.value,
        ).delete(synchronize_session=False)

    db.commit()
    db.expire_all()
    return {
        "users_deleted": users_deleted,
        "organizations_deleted": profiles_deleted,
        "scans_deleted": scans_deleted,
        "pickups_deleted": pickups_deleted,
        "events_deleted": events_deleted,
        "notifications_deleted": notifications_deleted,
        "photos_deleted": deleted_photos,
        "administrators_preserved": db.query(User).filter(
            User.role == UserRole.ADMIN.value
        ).count(),
    }


def seed_database():
    """Initialize the schema/catalog without creating or deleting user data."""
    init_database(engine)
    db = SessionLocal()
    try:
        category_count = seed_waste_categories(db)
        db.commit()
        print(
            "Database initialized without changing existing user or demo "
            "records."
        )
        print(f"Waste categories seeded: {category_count}")
    except Exception as exc:
        db.rollback()
        print(f"Database initialization failed: {exc}")
        raise
    finally:
        db.close()


def seed_demo_database():
    """Backward-compatible entry point for category-only initialization."""
    return seed_database()


if __name__ == "__main__":
    seed_database()
