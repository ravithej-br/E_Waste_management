"""
backend/pickups/router.py
─────────────────────────
FastAPI APIRouter for E-Waste Pickup Requests:
Role-based workflows for Citizens (User), Verified Recyclers (Vendor), and Administrators.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.db.base import get_db
from backend.db.models import User, PickupRequest, PickupStatus, UserRole
from backend.auth.dependencies import (
    get_current_user,
    get_current_approved_vendor,
    get_current_admin,
    require_role,
)
from backend.pickups.schemas import (
    PickupCreateRequest,
    PickupScheduleRequest,
    PickupActionRequest,
    PickupResponse,
    RequestEventOut,
)
from backend.pickups.service import (
    create_pickup_request,
    accept_pickup_request_atomically,
    schedule_pickup_request,
    mark_request_picked_up,
    complete_pickup_request,
    cancel_pickup_request,
    serialize_pickup,
)
from backend.pickups.geo_lookup import lookup_pin_coordinates, calculate_haversine_distance

pickups_router = APIRouter(prefix="/api/pickups", tags=["Pickup Workflow"])


# ─────────────────────────────────────────────
# 1. CITIZEN (USER) ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.post(
    "/",
    response_model=PickupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a door-to-door pickup request (Citizen)",
)
def create_pickup(
    payload: PickupCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Citizens submit e-waste for authorized vendor collection."""
    req = create_pickup_request(db=db, user=current_user, payload=payload)
    return serialize_pickup(req, current_user)


@pickups_router.get(
    "/my",
    response_model=List[PickupResponse],
    summary="List citizen's own pickup requests",
)
def get_my_pickups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns all requests initiated by the authenticated citizen."""
    requests = (
        db.query(PickupRequest)
        .filter(PickupRequest.user_id == current_user.id)
        .order_by(PickupRequest.created_at.desc())
        .all()
    )
    return [serialize_pickup(r, current_user) for r in requests]


# ─────────────────────────────────────────────
# 2. VENDOR (RECYCLER) ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.get(
    "/available",
    response_model=List[PickupResponse],
    summary="Browse open pickup requests matching vendor license (Approved Vendors)",
)
def get_available_pickups(
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
    max_distance_km: Optional[float] = Query(None, description="Optional distance filter in km"),
):
    """
    Approved recyclers browse available requests in Bengaluru.
    Enforces privacy data minimization: street address and direct phone are masked.
    Filters by the vendor's licensed accepted_categories and operational radius.
    """
    profile = current_vendor.vendor_profile
    accepted_cats = [c.lower() for c in profile.accepted_categories]

    # Query open unassigned requests
    query = (
        db.query(PickupRequest)
        .filter(
            PickupRequest.status == PickupStatus.REQUESTED.value,
            PickupRequest.vendor_id.is_(None),
        )
    )

    # Filter categories if vendor has specific license list
    if accepted_cats:
        query = query.filter(PickupRequest.item_category.in_(accepted_cats))

    all_open = query.order_by(PickupRequest.created_at.desc()).all()

    # Vendor location for distance sorting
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
        if max_radius is None or dist <= max_radius:
            # Sensitive contact details are masked
            results.append(serialize_pickup(r, current_vendor, distance_km=dist))

    # Sort nearest first
    results.sort(key=lambda x: x.distance_km if x.distance_km is not None else 999.0)
    return results


@pickups_router.get(
    "/assigned",
    response_model=List[PickupResponse],
    summary="List pickups assigned to this vendor",
)
def get_assigned_pickups(
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    """Returns pickups accepted by this vendor. Private addresses and phones are unmasked."""
    requests = (
        db.query(PickupRequest)
        .filter(PickupRequest.vendor_id == current_vendor.id)
        .order_by(PickupRequest.updated_at.desc())
        .all()
    )
    return [serialize_pickup(r, current_vendor) for r in requests]


@pickups_router.post(
    "/{request_id}/accept",
    response_model=PickupResponse,
    summary="Atomically accept an open pickup request (Approved Vendor)",
)
def accept_pickup(
    request_id: int,
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    """
    Atomically claims a pickup request.
    Prevents race condition: if another recycler claimed it in the interim, returns 409 Conflict.
    Upon acceptance, the full address and contact phone are released to this vendor.
    """
    req = accept_pickup_request_atomically(db=db, vendor_user=current_vendor, request_id=request_id)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/schedule",
    response_model=PickupResponse,
    summary="Schedule pickup date & time (Assigned Vendor)",
)
def schedule_pickup(
    request_id: int,
    payload: PickupScheduleRequest,
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    """Confirms scheduled arrival window for accepted request."""
    req = schedule_pickup_request(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/mark-picked-up",
    response_model=PickupResponse,
    summary="Mark e-waste item as collected from address (Assigned Vendor)",
)
def mark_picked_up(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    """Confirms material was collected from the citizen."""
    req = mark_request_picked_up(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


@pickups_router.post(
    "/{request_id}/complete",
    response_model=PickupResponse,
    summary="Mark recycling process completed (Assigned Vendor)",
)
def complete_pickup(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_vendor: User = Depends(get_current_approved_vendor),
    db: Session = Depends(get_db),
):
    """Marks e-waste safely recycled according to statutory standards."""
    req = complete_pickup_request(db=db, actor_user=current_vendor, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_vendor)


# ─────────────────────────────────────────────
# 3. COMMON & SHARED ACTIONS
# ─────────────────────────────────────────────

@pickups_router.post(
    "/{request_id}/cancel",
    response_model=PickupResponse,
    summary="Cancel a pickup request (Requester, Assigned Vendor, or Admin)",
)
def cancel_pickup(
    request_id: int,
    payload: PickupActionRequest = PickupActionRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancels a requested or accepted pickup request."""
    req = cancel_pickup_request(db=db, actor_user=current_user, request_id=request_id, payload=payload)
    return serialize_pickup(req, current_user)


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
    """
    Returns single request details.
    Unassigned third parties receive masked street address and phone.
    """
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")
    return serialize_pickup(req, current_user)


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
    """Inspects chronological audit transitions."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    is_requester = req.user_id == current_user.id
    is_assigned = req.vendor_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN.value

    if not (is_requester or is_assigned or is_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Audit trail is restricted to request participants and administration.")

    resp = serialize_pickup(req, current_user)
    return resp.events or []


# ─────────────────────────────────────────────
# 4. ADMINISTRATIVE ENDPOINTS
# ─────────────────────────────────────────────

@pickups_router.get(
    "/admin/all",
    response_model=List[PickupResponse],
    summary="Inspect all pickup requests across Bengaluru (Admin Only)",
)
def get_all_pickups_admin(
    status_filter: Optional[str] = Query(None, description="Optional status filter"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Provides complete supervisory access over all requests with full unmasked data."""
    query = db.query(PickupRequest)
    if status_filter:
        query = query.filter(PickupRequest.status == status_filter.lower())
    requests = query.order_by(PickupRequest.created_at.desc()).all()
    return [serialize_pickup(r, current_admin) for r in requests]
