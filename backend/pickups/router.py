"""
backend/pickups/router.py
─────────────────────────
FastAPI APIRouter for E-Waste Pickup Requests:
Role-based workflows for Citizens (User), Verified Organizations (Vendor), and Administrators.
"""

from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from config import ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES, MAX_UPLOAD_SIZE_MB
from backend.db.base import get_db
from backend.db.models import (
    User,
    PickupRequest,
    PickupStatus,
    UserRole,
    VendorStatus,
    WasteCategory,
    WasteItem,
)
from backend.auth.dependencies import (
    get_current_user,
    get_current_approved_vendor,
    get_current_admin,
    is_organization_role,
)
from backend.pickups.schemas import (
    PickupCreateRequest,
    PickupScheduleRequest,
    PickupActionRequest,
    PickupStatusUpdateRequest,
    PickupResponse,
    RequestEventOut,
)
from backend.pickups.service import (
    create_pickup_request,
    accept_pickup_request_atomically,
    reject_pickup_request,
    schedule_pickup_request,
    mark_request_picked_up,
    complete_pickup_request,
    cancel_pickup_request,
    update_pickup_status_unified,
    serialize_pickup,
)
from backend.pickups.geo_lookup import lookup_pin_coordinates, calculate_haversine_distance
from backend.photo_store import resolve_pickup_photo_path, save_pickup_upload

pickups_router = APIRouter(prefix="/api/pickups", tags=["Pickup Workflow"])


# ─────────────────────────────────────────────
# 1. CITIZEN (USER) ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.post(
    "",
    response_model=PickupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a door-to-door pickup request (Citizen)",
)
@pickups_router.post(
    "/",
    response_model=PickupResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_pickup(
    payload: PickupCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Citizens submit e-waste for authorized organization collection."""
    req = create_pickup_request(db=db, user=current_user, payload=payload)
    return serialize_pickup(req, current_user)


@pickups_router.post(
    "/upload-photo",
    summary="Upload and stage an e-waste photo for pickup verification",
)
async def upload_pickup_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    filename = file.filename or "pickup.jpg"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file extension '{ext}'.",
        )
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES and content_type != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported MIME type '{content_type}'.",
        )
    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024
    data = await file.read(max_bytes + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded photo is empty.")
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Photo exceeds {MAX_UPLOAD_SIZE_MB} MB limit.")
    try:
        stored_name = save_pickup_upload(data)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupt image file.")

    return {"success": True, "photo_filename": stored_name}


@pickups_router.get(
    "/my",
    response_model=List[PickupResponse],
    summary="List citizen's own pickup requests",
)
def get_my_pickups(
    status_filter: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns all requests initiated by the authenticated citizen."""
    query = db.query(PickupRequest).filter(PickupRequest.user_id == current_user.id)
    if status_filter:
        query = query.filter(PickupRequest.status == status_filter.lower())
    requests = query.order_by(PickupRequest.created_at.desc()).all()
    return [serialize_pickup(r, current_user) for r in requests]


@pickups_router.get(
    "/my/summary",
    summary="User dashboard summary metrics from database",
)
def get_my_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    requests = db.query(PickupRequest).filter(PickupRequest.user_id == current_user.id).all()
    scans_count = db.query(WasteItem).filter(WasteItem.user_id == current_user.id).count()
    cat_factors = {c.slug: (c.avg_weight_kg, c.co2_saved_per_kg) for c in db.query(WasteCategory).all()}

    pending = sum(1 for r in requests if r.status in (PickupStatus.REQUESTED.value, PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value, PickupStatus.PICKED_UP.value))
    completed = sum(1 for r in requests if r.status == PickupStatus.COMPLETED.value)
    cancelled_or_rejected = sum(1 for r in requests if r.status in (PickupStatus.CANCELLED.value, PickupStatus.DECLINED.value))

    total_qty = sum((r.quantity_count or 1) for r in requests if r.status not in (PickupStatus.CANCELLED.value, PickupStatus.DECLINED.value))
    est_weight_kg = 0.0
    est_co2_kg = 0.0
    for r in requests:
        if r.status == PickupStatus.COMPLETED.value:
            avg_wt, co2_factor = cat_factors.get(r.item_category, (0.5, 1.5))
            wt = r.approx_weight_kg if r.approx_weight_kg is not None else (r.quantity_count or 1) * avg_wt
            est_weight_kg += wt
            est_co2_kg += wt * co2_factor

    return {
        "total_requests": len(requests),
        "pending_requests": pending,
        "completed_pickups": completed,
        "cancelled_or_rejected": cancelled_or_rejected,
        "waste_quantity_submitted": total_qty,
        "total_ai_scans": scans_count,
        "estimated_recycled_weight_kg": round(est_weight_kg, 2),
        "estimated_co2_avoided_kg": round(est_co2_kg, 2),
        "estimation_methodology": "Calculated from user-entered approximate weights or category unit weight benchmarks on COMPLETED (RECYCLED) pickups.",
    }


# ─────────────────────────────────────────────
# 2. ORGANIZATION / VENDOR ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.get(
    "/available",
    response_model=List[PickupResponse],
    summary="Browse open pickup requests matching vendor license (Approved Organizations)",
)
def get_available_pickups(
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
    max_distance_km: Optional[float] = Query(None, description="Optional distance filter in km"),
):
    profile = current_vendor.vendor_profile
    accepted_cats = [c.lower() for c in profile.accepted_categories]

    # Targeted to this org OR open unassigned pool
    query = (
        db.query(PickupRequest)
        .filter(
            PickupRequest.status == PickupStatus.REQUESTED.value,
            PickupRequest.vendor_id.is_(None),
            or_(
                PickupRequest.preferred_organization_id == profile.id,
                PickupRequest.preferred_organization_id.is_(None),
            ),
        )
    )

    if accepted_cats:
        query = query.filter(
            or_(
                PickupRequest.preferred_organization_id == profile.id,
                PickupRequest.item_category.in_(accepted_cats),
            )
        )

    all_open = query.order_by(PickupRequest.created_at.desc()).all()

    v_lat, v_lon = profile.latitude, profile.longitude
    if v_lat is None or v_lon is None:
        v_lat, v_lon, _ = lookup_pin_coordinates(profile.service_area_pin)

    results = []
    max_radius = max_distance_km or profile.service_radius_km

    for r in all_open:
        r_lat, r_lon = r.latitude, r.longitude
        if r_lat is None or r_lon is None:
            r_lat, r_lon, _ = lookup_pin_coordinates(r.pin_code)

        dist = calculate_haversine_distance(v_lat, v_lon, r_lat, r_lon)
        # Always include requests directly targeted to this organization; filter open-pool by radius
        if r.preferred_organization_id == profile.id or max_radius is None or dist <= max_radius:
            results.append(serialize_pickup(r, current_vendor, distance_km=dist))

    results.sort(key=lambda x: x.distance_km if x.distance_km is not None else 999.0)
    return results


@pickups_router.get(
    "/assigned",
    response_model=List[PickupResponse],
    summary="List pickups assigned to this organization",
)
def get_assigned_pickups(
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    requests = (
        db.query(PickupRequest)
        .filter(PickupRequest.vendor_id == current_vendor.id)
        .order_by(PickupRequest.updated_at.desc())
        .all()
    )
    return [serialize_pickup(r, current_vendor) for r in requests]


@pickups_router.get(
    "/organization",
    response_model=List[PickupResponse],
    summary="Unified incoming, active, and historical pickups for the authenticated verified organization",
)
def get_organization_pickups(
    scope: str = Query("all", description="incoming | active | history | all"),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    profile = current_vendor.vendor_profile
    v_lat, v_lon = profile.latitude, profile.longitude
    if v_lat is None or v_lon is None:
        v_lat, v_lon, _ = lookup_pin_coordinates(profile.service_area_pin)

    def _dist(r: PickupRequest) -> float:
        r_lat, r_lon = r.latitude, r.longitude
        if r_lat is None or r_lon is None:
            r_lat, r_lon, _ = lookup_pin_coordinates(r.pin_code)
        return calculate_haversine_distance(v_lat, v_lon, r_lat, r_lon)

    results: List[PickupResponse] = []
    if scope in ("incoming", "all"):
        incoming = get_available_pickups(current_vendor=current_vendor, db=db)
        results.extend(incoming)

    if scope in ("active", "history", "all"):
        assigned_query = db.query(PickupRequest).filter(PickupRequest.vendor_id == current_vendor.id)
        if scope == "active":
            assigned_query = assigned_query.filter(
                PickupRequest.status.in_([PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value, PickupStatus.PICKED_UP.value])
            )
        elif scope == "history":
            assigned_query = assigned_query.filter(
                PickupRequest.status.in_([PickupStatus.COMPLETED.value, PickupStatus.DECLINED.value, PickupStatus.CANCELLED.value])
            )
        for r in assigned_query.order_by(PickupRequest.updated_at.desc()).all():
            results.append(serialize_pickup(r, current_vendor, distance_km=_dist(r)))

    return results


@pickups_router.post(
    "/{request_id}/accept",
    response_model=PickupResponse,
    summary="Atomically accept an open pickup request (Approved Organization)",
)
def accept_pickup(
    request_id: int,
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    req = accept_pickup_request_atomically(db=db, vendor_user=current_vendor, request_id=request_id)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/reject",
    response_model=PickupResponse,
    summary="Reject a targeted or assigned pickup request (Approved Organization)",
)
def reject_pickup(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    req = reject_pickup_request(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/schedule",
    response_model=PickupResponse,
    summary="Schedule pickup date & time (Assigned Organization)",
)
def schedule_pickup(
    request_id: int,
    payload: PickupScheduleRequest,
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    req = schedule_pickup_request(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/mark-picked-up",
    response_model=PickupResponse,
    summary="Mark e-waste item as collected from address (Assigned Organization)",
)
def mark_picked_up(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    req = mark_request_picked_up(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/complete",
    response_model=PickupResponse,
    summary="Mark recycling process completed (Assigned Organization)",
)
def complete_pickup(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    req = complete_pickup_request(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.patch(
    "/{request_id}/status",
    response_model=PickupResponse,
    summary="Update pickup status (Approved Organization or Admin only)",
)
def patch_pickup_status(
    request_id: int,
    payload: PickupStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Enforce approved vendor guard for organizations (pending/rejected get 403)
    if is_organization_role(current_user.role):
        get_current_approved_vendor(current_user)
    req = update_pickup_status_unified(db=db, actor_user=current_user, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_user)


# ─────────────────────────────────────────────
# 3. COMMON & ADMINISTRATIVE ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.get(
    "/admin/all",
    response_model=List[PickupResponse],
    summary="Inspect all pickup requests across platform (Admin Only)",
)
def get_all_pickups_admin(
    status_filter: Optional[str] = Query(None, description="Optional status filter"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(PickupRequest)
    if status_filter:
        query = query.filter(PickupRequest.status == status_filter.lower())
    requests = query.order_by(PickupRequest.created_at.desc()).all()
    return [serialize_pickup(r, current_admin) for r in requests]


@pickups_router.post(
    "/{request_id}/cancel",
    response_model=PickupResponse,
    summary="Cancel a pickup request (Requester, Assigned Organization, or Admin)",
)
@pickups_router.patch(
    "/{request_id}/cancel",
    response_model=PickupResponse,
    include_in_schema=False,
)
def cancel_pickup(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = cancel_pickup_request(db=db, actor_user=current_user, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_user)


@pickups_router.get(
    "/{request_id}/photo",
    summary="Retrieve consented pickup photo (Requester, Assigned/Targeted Org, or Admin)",
)
def get_pickup_photo(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req or not req.photo_filename:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup photo not found.")

    is_requester = req.user_id == current_user.id
    is_assigned = req.vendor_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value
    my_org_id = current_user.vendor_profile.id if current_user.vendor_profile else None
    is_targeted = my_org_id is not None and req.preferred_organization_id == my_org_id

    if not (is_requester or is_assigned or is_admin or is_targeted):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this pickup photo.")

    photo_path = resolve_pickup_photo_path(req.photo_filename)
    if not photo_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo file no longer exists.")

    return FileResponse(path=str(photo_path), media_type="image/jpeg")


@pickups_router.get(
    "/{request_id}/events",
    response_model=List[RequestEventOut],
    summary="Retrieve immutable audit trail for a pickup request",
)
def get_pickup_events(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    is_requester = req.user_id == current_user.id
    is_assigned = req.vendor_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value

    if not (is_requester or is_assigned or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Audit trail is restricted to request participants and administration.",
        )

    resp = serialize_pickup(req, current_user)
    return resp.events or []


@pickups_router.get(
    "/{request_id}",
    response_model=PickupResponse,
    summary="Get pickup request details with role-appropriate privacy",
)
def get_pickup_by_id(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    is_requester = req.user_id == current_user.id
    is_assigned = req.vendor_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value
    profile = current_user.vendor_profile
    is_approved_org = (
        is_organization_role(current_user.role)
        and profile is not None
        and profile.approval_status == VendorStatus.APPROVED.value
    )

    if not (is_requester or is_admin or is_assigned or is_approved_org):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this pickup request.",
        )

    response = serialize_pickup(req, current_user)
    if is_approved_org and not is_assigned:
        response.user_id = None
        response.requester_name = None
        response.additional_instructions = None
        response.photo_filename = None
        response.events = []
        response.status_history = []
    return response
