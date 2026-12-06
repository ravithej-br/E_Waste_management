"""
backend/admin/router.py
───────────────────────
FastAPI APIRouters for:
  1. Public Waste Categories & Disposal Guidance (/api/categories)
  2. Admin Dashboard & Platform Monitoring (/api/admin/dashboard)
  3. Admin User Management (/api/admin/users)
  4. Admin Organization Verification (/api/admin/organizations, PATCH /verification)
  5. Admin Pickup Monitoring (/api/admin/pickups)
  6. Admin Waste Category CRUD (/api/admin/categories)
  7. Admin Analytics & Environmental Impact Metrics (/api/admin/analytics)
"""

from collections import defaultdict
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth.dependencies import get_current_admin
from backend.db.base import get_db
from backend.db.models import (
    Notification,
    PickupRequest,
    PickupStatus,
    User,
    UserRole,
    VendorProfile,
    VendorStatus,
    WasteCategory,
    WasteItem,
    to_canonical_status,
)
from backend.pickups.service import serialize_pickup

categories_router = APIRouter(prefix="/api/categories", tags=["Waste Categories"])
admin_router = APIRouter(prefix="/api/admin", tags=["Administration & Analytics"])


class UserStatusPatch(BaseModel):
    is_active: bool


class OrganizationVerificationRequest(BaseModel):
    status: str = Field(..., description="approved | rejected | suspended | pending")
    rejection_reason: Optional[str] = Field(None, max_length=500)


class WasteCategoryPayload(BaseModel):
    slug: str = Field(..., min_length=2, max_length=64)
    display_name: str = Field(..., min_length=2, max_length=128)
    hazard_level: str = Field("MODERATE", max_length=32)
    description: Optional[str] = Field(None, max_length=1000)
    toxic_compounds: List[str] = Field(default_factory=list)
    safe_handling: List[str] = Field(default_factory=list)
    storage_tips: List[str] = Field(default_factory=list)
    disposal_method: Optional[str] = Field(None, max_length=1500)
    extra_care_notes: Optional[str] = Field(None, max_length=1500)
    source_reference: Optional[str] = Field(None, max_length=500)
    avg_weight_kg: float = Field(0.5, ge=0.01, le=500.0)
    co2_saved_per_kg: float = Field(1.5, ge=0.0, le=100.0)
    is_active: bool = True


class WasteCategoryUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=2, max_length=128)
    hazard_level: Optional[str] = Field(None, max_length=32)
    description: Optional[str] = Field(None, max_length=1000)
    toxic_compounds: Optional[List[str]] = None
    safe_handling: Optional[List[str]] = None
    storage_tips: Optional[List[str]] = None
    disposal_method: Optional[str] = Field(None, max_length=1500)
    extra_care_notes: Optional[str] = Field(None, max_length=1500)
    source_reference: Optional[str] = Field(None, max_length=500)
    avg_weight_kg: Optional[float] = Field(None, ge=0.01, le=500.0)
    co2_saved_per_kg: Optional[float] = Field(None, ge=0.0, le=100.0)
    is_active: Optional[bool] = None


# ─────────────────────────────────────────────
# PUBLIC CATEGORIES ENDPOINT
# ─────────────────────────────────────────────
@categories_router.get("", summary="List active e-waste categories and safe disposal guidance")
def list_public_categories(db: Session = Depends(get_db)):
    cats = (
        db.query(WasteCategory)
        .filter(WasteCategory.is_active.is_(True))
        .order_by(WasteCategory.id.asc())
        .all()
    )
    return [c.to_dict() for c in cats]


# ─────────────────────────────────────────────
# ADMIN DASHBOARD & ANALYTICS
# ─────────────────────────────────────────────
@admin_router.get("/dashboard", summary="Admin platform overview KPIs")
def admin_dashboard(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(User).filter(User.role == UserRole.USER.value).count()
    total_accounts = db.query(User).count()
    all_orgs = db.query(VendorProfile).all()
    verified_orgs = sum(1 for o in all_orgs if o.approval_status == VendorStatus.APPROVED.value)
    pending_orgs = sum(1 for o in all_orgs if o.approval_status == VendorStatus.PENDING.value)
    rejected_orgs = sum(1 for o in all_orgs if o.approval_status == VendorStatus.REJECTED.value)

    all_pickups = db.query(PickupRequest).all()
    pending_pickups = sum(1 for p in all_pickups if p.status == PickupStatus.REQUESTED.value)
    active_pickups = sum(
        1 for p in all_pickups if p.status in (PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value, PickupStatus.PICKED_UP.value)
    )
    completed_pickups = sum(1 for p in all_pickups if p.status == PickupStatus.COMPLETED.value)

    cat_factors = {c.slug: (c.avg_weight_kg, c.co2_saved_per_kg) for c in db.query(WasteCategory).all()}
    total_collected_weight_kg = 0.0
    total_collected_units = 0
    for p in all_pickups:
        if p.status in (PickupStatus.PICKED_UP.value, PickupStatus.COMPLETED.value):
            qty = p.quantity_count or 1
            avg_wt, _ = cat_factors.get(p.item_category, (0.5, 1.5))
            wt = p.approx_weight_kg if p.approx_weight_kg is not None else qty * avg_wt
            total_collected_weight_kg += wt
            total_collected_units += qty

    total_scans = db.query(WasteItem).count()

    return {
        "total_users": total_users,
        "total_accounts": total_accounts,
        "total_organizations": len(all_orgs),
        "verified_organizations": verified_orgs,
        "pending_organizations": pending_orgs,
        "rejected_organizations": rejected_orgs,
        "total_requests": len(all_pickups),
        "pending_requests": pending_pickups,
        "active_requests": active_pickups,
        "completed_pickups": completed_pickups,
        "total_collected_units": total_collected_units,
        "total_collected_weight_kg": round(total_collected_weight_kg, 2),
        "total_ai_scans": total_scans,
    }


@admin_router.get("/analytics", summary="Real database analytics, trends, org performance, and estimated impact")
def admin_analytics(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    all_pickups = db.query(PickupRequest).all()
    all_orgs = db.query(VendorProfile).all()
    all_scans = db.query(WasteItem).all()
    cat_factors = {c.slug: (c.avg_weight_kg, c.co2_saved_per_kg, c.display_name) for c in db.query(WasteCategory).all()}

    monthly_map = defaultdict(lambda: {"month": "", "total_requests": 0, "completed_pickups": 0, "estimated_weight_kg": 0.0})
    category_map = defaultdict(lambda: {"category": "", "label": "", "requests": 0, "completed": 0, "units": 0, "estimated_weight_kg": 0.0})
    status_counts = defaultdict(int)

    total_est_weight_kg = 0.0
    total_est_co2_kg = 0.0

    for p in all_pickups:
        canon = to_canonical_status(p.status)
        status_counts[canon] += 1

        ref_dt = p.completed_at or p.created_at
        m_key = ref_dt.strftime("%Y-%m") if ref_dt else "Unknown"
        monthly_map[m_key]["month"] = m_key
        monthly_map[m_key]["total_requests"] += 1

        avg_wt, co2_factor, disp = cat_factors.get(p.item_category, (0.5, 1.5, p.item_category.replace("_", " ").title()))
        qty = p.quantity_count or 1
        wt = p.approx_weight_kg if p.approx_weight_kg is not None else qty * avg_wt

        category_map[p.item_category]["category"] = p.item_category
        category_map[p.item_category]["label"] = disp
        category_map[p.item_category]["requests"] += 1
        category_map[p.item_category]["units"] += qty

        if p.status == PickupStatus.COMPLETED.value:
            monthly_map[m_key]["completed_pickups"] += 1
            monthly_map[m_key]["estimated_weight_kg"] = round(monthly_map[m_key]["estimated_weight_kg"] + wt, 2)
            category_map[p.item_category]["completed"] += 1
            category_map[p.item_category]["estimated_weight_kg"] = round(category_map[p.item_category]["estimated_weight_kg"] + wt, 2)
            total_est_weight_kg += wt
            total_est_co2_kg += wt * co2_factor

    # Organization performance from real pickups
    org_perf = []
    for org in all_orgs:
        org_pickups = [p for p in all_pickups if p.vendor_id == org.user_id]
        completed = sum(1 for p in org_pickups if p.status == PickupStatus.COMPLETED.value)
        active = sum(1 for p in org_pickups if p.status in (PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value, PickupStatus.PICKED_UP.value))
        rejected = sum(1 for p in org_pickups if p.status == PickupStatus.DECLINED.value)
        weight_kg = 0.0
        for p in org_pickups:
            if p.status == PickupStatus.COMPLETED.value:
                avg_wt, _, _ = cat_factors.get(p.item_category, (0.5, 1.5, ""))
                weight_kg += p.approx_weight_kg if p.approx_weight_kg is not None else (p.quantity_count or 1) * avg_wt
        denom = completed + active + rejected
        org_perf.append({
            "organization_id": org.id,
            "company_name": org.company_name,
            "approval_status": org.approval_status,
            "city": org.city,
            "is_demo_sample": bool(org.is_demo_sample),
            "total_handled": len(org_pickups),
            "completed_pickups": completed,
            "active_pickups": active,
            "rejected_pickups": rejected,
            "completion_rate_pct": round((completed / denom) * 100, 1) if denom > 0 else 0.0,
            "estimated_weight_kg": round(weight_kg, 2),
        })
    org_perf.sort(key=lambda x: (x["completed_pickups"], x["estimated_weight_kg"]), reverse=True)

    # AI Scan statistics
    corrected_scans = sum(1 for s in all_scans if s.manual_corrected)
    low_conf_scans = sum(1 for s in all_scans if not s.is_confident)

    return {
        "monthly_trends": [monthly_map[k] for k in sorted(monthly_map.keys())],
        "category_stats": sorted(category_map.values(), key=lambda x: x["requests"], reverse=True),
        "status_distribution": [{"status": k, "count": v} for k, v in status_counts.items()],
        "organization_performance": org_perf,
        "ai_scan_metrics": {
            "total_scans": len(all_scans),
            "manual_corrections": corrected_scans,
            "low_confidence_scans": low_conf_scans,
        },
        "environmental_impact_estimates": {
            "is_estimated": True,
            "estimated_waste_diverted_kg": round(total_est_weight_kg, 2),
            "estimated_co2_avoided_kg": round(total_est_co2_kg, 2),
            "methodology": (
                "Estimated Waste Diverted sums user-provided approx_weight_kg on COMPLETED (RECYCLED) pickups, "
                "or falls back to (quantity_count * category.avg_weight_kg). "
                "Estimated CO2 Avoided multiplies diverted kg by category.co2_saved_per_kg benchmark factors."
            ),
        },
    }


# ─────────────────────────────────────────────
# ADMIN USER MANAGEMENT
# ─────────────────────────────────────────────
@admin_router.get("/users", summary="List platform users with activity counts")
def admin_list_users(
    role: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if role and role.lower() != "all":
        query = query.filter(User.role == role.lower())
    users = query.order_by(User.created_at.desc()).all()

    term = search.strip().lower() if search and search.strip() else None
    results = []
    for u in users:
        if term:
            haystack = f"{u.full_name} {u.email} {u.username}".lower()
            if term not in haystack:
                continue
        req_count = db.query(PickupRequest).filter(PickupRequest.user_id == u.id).count()
        scan_count = db.query(WasteItem).filter(WasteItem.user_id == u.id).count()
        d = u.to_dict()
        d["pickup_count"] = req_count
        d["scan_count"] = scan_count
        d["organization_name"] = u.vendor_profile.company_name if u.vendor_profile else None
        d["organization_status"] = u.vendor_profile.approval_status if u.vendor_profile else None
        results.append(d)
    return results


@admin_router.patch("/users/{user_id}", summary="Activate or deactivate a user account")
def admin_update_user_status(
    user_id: int,
    payload: UserStatusPatch,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if user_id == current_admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Administrator cannot deactivate their own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user.to_dict()


# ─────────────────────────────────────────────
# ADMIN ORGANIZATION VERIFICATION
# ─────────────────────────────────────────────
@admin_router.get("/organizations", summary="List all organizations for verification & monitoring")
def admin_list_organizations(
    status_filter: Optional[str] = Query(None, description="pending | approved | rejected | suspended"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(VendorProfile)
    if status_filter and status_filter.lower() != "all":
        query = query.filter(VendorProfile.approval_status == status_filter.lower())
    orgs = query.order_by(VendorProfile.created_at.desc()).all()
    results = []
    for org in orgs:
        d = org.to_dict()
        d["owner_name"] = org.user.full_name if org.user else None
        d["owner_email"] = org.user.email if org.user else None
        d["owner_active"] = org.user.is_active if org.user else False
        results.append(d)
    return results


@admin_router.patch("/organizations/{org_id}/verification", summary="Approve, reject, or suspend an organization")
def admin_verify_organization(
    org_id: int,
    payload: OrganizationVerificationRequest,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    org = db.query(VendorProfile).filter(VendorProfile.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found.")

    target = payload.status.strip().lower()
    valid_statuses = {s.value for s in VendorStatus}
    if target not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid verification status '{payload.status}'.")

    org.approval_status = target
    if target == VendorStatus.APPROVED.value:
        org.approved_by_id = current_admin.id
        org.approved_at = datetime.now(timezone.utc)
        org.rejection_reason = None
        notif_title = "Organization Verified & Approved"
        notif_msg = f"Congratulations! '{org.company_name}' has been verified by Admin and can now accept pickup requests."
    elif target == VendorStatus.REJECTED.value:
        org.rejection_reason = payload.rejection_reason or "Verification documentation did not meet compliance checks."
        notif_title = "Organization Verification Rejected"
        notif_msg = f"Verification for '{org.company_name}' was rejected. Reason: {org.rejection_reason}"
    elif target == VendorStatus.SUSPENDED.value:
        org.rejection_reason = payload.rejection_reason or "Account suspended by administrator."
        notif_title = "Organization Suspended"
        notif_msg = f"'{org.company_name}' has been suspended. Reason: {org.rejection_reason}"
    else:
        notif_title = "Verification Status Updated"
        notif_msg = f"'{org.company_name}' status updated to {target}."

    db.add(
        Notification(
            user_id=org.user_id,
            title=notif_title,
            message=notif_msg,
            link="/organization/dashboard",
        )
    )
    db.commit()
    db.refresh(org)
    return org.to_dict()


# ─────────────────────────────────────────────
# ADMIN PICKUP MONITORING
# ─────────────────────────────────────────────
@admin_router.get("/pickups", summary="Monitor all platform pickup requests")
def admin_list_pickups(
    status_filter: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(PickupRequest)
    if status_filter and status_filter.lower() != "all":
        query = query.filter(PickupRequest.status == status_filter.lower())
    if category and category.lower() != "all":
        query = query.filter(PickupRequest.item_category == category.lower())
    items = query.order_by(PickupRequest.created_at.desc()).all()
    return [serialize_pickup(p, current_admin) for p in items]


# ─────────────────────────────────────────────
# ADMIN WASTE CATEGORY MANAGEMENT
# ─────────────────────────────────────────────
@admin_router.get("/categories", summary="List all waste categories including inactive ones")
def admin_list_categories(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cats = db.query(WasteCategory).order_by(WasteCategory.id.asc()).all()
    return [c.to_dict() for c in cats]


@admin_router.post("/categories", status_code=status.HTTP_201_CREATED, summary="Create a new waste category")
def admin_create_category(
    payload: WasteCategoryPayload,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    slug = payload.slug.strip().lower().replace(" ", "_")
    if db.query(WasteCategory).filter(WasteCategory.slug == slug).first():
        raise HTTPException(status_code=400, detail=f"Category '{slug}' already exists.")
    cat = WasteCategory(
        slug=slug,
        display_name=payload.display_name,
        hazard_level=payload.hazard_level.upper(),
        description=payload.description,
        disposal_method=payload.disposal_method,
        extra_care_notes=payload.extra_care_notes,
        source_reference=payload.source_reference,
        avg_weight_kg=payload.avg_weight_kg,
        co2_saved_per_kg=payload.co2_saved_per_kg,
        is_model_supported=False,
        is_active=payload.is_active,
    )
    cat.toxic_compounds = payload.toxic_compounds
    cat.safe_handling = payload.safe_handling
    cat.storage_tips = payload.storage_tips
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat.to_dict()


@admin_router.put("/categories/{category_id}", summary="Update a waste category and disposal guidance")
def admin_update_category(
    category_id: int,
    payload: WasteCategoryUpdate,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(WasteCategory).filter(WasteCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Waste category not found.")

    for field in (
        "display_name",
        "description",
        "disposal_method",
        "extra_care_notes",
        "source_reference",
        "avg_weight_kg",
        "co2_saved_per_kg",
        "is_active",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(cat, field, val)
    if payload.hazard_level is not None:
        cat.hazard_level = payload.hazard_level.upper()
    if payload.toxic_compounds is not None:
        cat.toxic_compounds = payload.toxic_compounds
    if payload.safe_handling is not None:
        cat.safe_handling = payload.safe_handling
    if payload.storage_tips is not None:
        cat.storage_tips = payload.storage_tips

    db.commit()
    db.refresh(cat)
    return cat.to_dict()


@admin_router.delete("/categories/{category_id}", summary="Deactivate a non-model category")
def admin_delete_category(
    category_id: int,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cat = db.query(WasteCategory).filter(WasteCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Waste category not found.")
    if cat.is_model_supported:
        cat.is_active = False
        db.commit()
        return {"status": "deactivated", "message": "Core AI-model category deactivated rather than permanently deleted."}
    db.delete(cat)
    db.commit()
    return {"status": "deleted"}
