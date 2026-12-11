"""
backend/organizations/router.py
───────────────────────────────
FastAPI APIRouter for Organization Discovery, Maps, Profile Management, and Geocoding:
  - POST /api/organizations/register : Register a recycling organization (pending admin verification)
  - GET  /api/organizations/nearby   : Find nearby verified organizations ranked by Haversine distance
  - GET  /api/organizations          : Search/filter verified organizations
  - GET  /api/organizations/me       : Organization profile & real DB collection analytics
  - PUT  /api/organizations/me       : Update organization details & GPS coordinates
  - GET  /api/organizations/{org_id} : Get single verified organization
  - GET  /api/geo/geocode            : Rate-limited OpenStreetMap Nominatim + local Bengaluru geocoding
"""

from collections import defaultdict
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.auth.dependencies import get_current_organization_user
from backend.auth.router import _create_vendor_account, _generate_unique_username
from backend.auth.schemas import TokenResponse, VendorSignup
from backend.db.base import get_db
from backend.db.models import (
    PickupRequest,
    PickupStatus,
    User,
    VendorProfile,
    VendorStatus,
    WasteCategory,
)
from backend.geo_service import (
    DEFAULT_BLR_LAT,
    DEFAULT_BLR_LON,
    build_google_maps_directions_url,
    geocode_location,
    haversine_distance_km,
)
from backend.organizations.schemas import (
    OrganizationOut,
    OrganizationRegisterRequest,
    OrganizationUpdateRequest,
)
from backend.pickups.geo_lookup import lookup_pin_coordinates

organizations_router = APIRouter(prefix="/api/organizations", tags=["Organizations & Discovery"])
geo_router = APIRouter(prefix="/api/geo", tags=["Geocoding & Maps"])


def _serialize_org(
    vp: VendorProfile,
    distance_km: Optional[float] = None,
) -> OrganizationOut:
    lat = vp.latitude
    lon = vp.longitude
    if lat is None or lon is None:
        lat, lon, _ = lookup_pin_coordinates(vp.service_area_pin)

    return OrganizationOut(
        id=vp.id,
        user_id=vp.user_id,
        company_name=vp.company_name,
        auth_number=vp.auth_number,
        issuing_authority=vp.issuing_authority,
        address=vp.address,
        city=vp.city or "Bengaluru",
        service_area_pin=vp.service_area_pin,
        service_radius_km=vp.service_radius_km,
        latitude=lat,
        longitude=lon,
        contact_phone=vp.contact_phone or (vp.user.phone if vp.user else None),
        contact_email=vp.contact_email or (vp.user.email if vp.user else None),
        website=vp.website,
        description=vp.description,
        accepted_categories=vp.accepted_categories,
        approval_status=vp.approval_status,
        verification_status="VERIFIED" if vp.approval_status == VendorStatus.APPROVED.value else vp.approval_status.upper(),
        is_verified=(vp.approval_status == VendorStatus.APPROVED.value),
        is_demo_sample=bool(vp.is_demo_sample),
        approved_at=vp.approved_at,
        rejection_reason=vp.rejection_reason,
        distance_km=round(distance_km, 2) if distance_km is not None else None,
        google_maps_url=build_google_maps_directions_url(lat, lon),
        created_at=vp.created_at,
    )


@organizations_router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new recycling organization (awaits admin verification)",
)
def register_organization(payload: OrganizationRegisterRequest, db: Session = Depends(get_db)):
    username = payload.username or _generate_unique_username(db, payload.email)
    vendor_payload = VendorSignup(
        email=payload.email,
        username=username,
        password=payload.password,
        full_name=payload.full_name,
        phone=payload.phone,
        company_name=payload.company_name,
        auth_number=payload.auth_number,
        issuing_authority=payload.issuing_authority,
        address=payload.address,
        city=payload.city,
        service_area_pin=payload.service_area_pin,
        service_radius_km=payload.service_radius_km,
        latitude=payload.latitude,
        longitude=payload.longitude,
        website=payload.website,
        description=payload.description,
        accepted_categories=payload.accepted_categories,
    )
    return _create_vendor_account(db, vendor_payload)


@organizations_router.get(
    "/nearby",
    summary="Discover nearby verified recycling organizations sorted by distance",
)
def get_nearby_organizations(
    lat: Optional[float] = Query(None, ge=-90.0, le=90.0, description="User latitude"),
    lon: Optional[float] = Query(None, ge=-180.0, le=180.0, description="User longitude"),
    category: Optional[str] = Query(None, description="Filter by accepted e-waste category"),
    search: Optional[str] = Query(None, description="Search by organization name, address, or PIN"),
    max_distance_km: Optional[float] = Query(None, ge=1.0, le=500.0),
    limit: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    if (lat is None) != (lon is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide both lat and lon, or omit both.",
        )

    is_default_location = lat is None
    ref_lat = lat if lat is not None else DEFAULT_BLR_LAT
    ref_lon = lon if lon is not None else DEFAULT_BLR_LON

    orgs = (
        db.query(VendorProfile)
        .join(User, VendorProfile.user_id == User.id)
        .filter(
            VendorProfile.approval_status == VendorStatus.APPROVED.value,
            VendorProfile.is_demo_sample.is_(False),
            User.is_active.is_(True),
        )
        .all()
    )

    cat_filter = category.strip().lower() if category and category.strip().lower() != "all" else None
    search_term = search.strip().lower() if search and search.strip() else None

    matched = []
    for org in orgs:
        if cat_filter and cat_filter != "other":
            accepted = [c.lower() for c in org.accepted_categories]
            if cat_filter not in accepted:
                continue

        if search_term:
            haystack = " ".join([
                org.company_name or "",
                org.address or "",
                org.city or "",
                org.service_area_pin or "",
                org.auth_number or "",
            ]).lower()
            if search_term not in haystack:
                continue

        o_lat = org.latitude
        o_lon = org.longitude
        if o_lat is None or o_lon is None:
            o_lat, o_lon, _ = lookup_pin_coordinates(org.service_area_pin)

        dist = haversine_distance_km(ref_lat, ref_lon, o_lat, o_lon)
        if max_distance_km is not None and dist > max_distance_km:
            continue

        matched.append(_serialize_org(org, distance_km=dist))

    matched.sort(key=lambda item: item.distance_km if item.distance_km is not None else 9999.0)
    limited = matched[:limit]
    return {
        "count": len(limited),
        "total_matched": len(matched),
        "reference_coordinates": {
            "lat": ref_lat,
            "lon": ref_lon,
            "is_default": is_default_location,
        },
        "organizations": [m.model_dump() for m in limited],
    }


@organizations_router.get(
    "",
    response_model=List[OrganizationOut],
    summary="List verified recycling organizations with search and category filters",
)
def list_verified_organizations(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    orgs = (
        db.query(VendorProfile)
        .join(User, VendorProfile.user_id == User.id)
        .filter(
            VendorProfile.approval_status == VendorStatus.APPROVED.value,
            VendorProfile.is_demo_sample.is_(False),
            User.is_active.is_(True),
        )
        .order_by(VendorProfile.company_name.asc())
        .all()
    )

    cat_filter = category.strip().lower() if category and category.strip().lower() != "all" else None
    search_term = search.strip().lower() if search and search.strip() else None
    city_filter = city.strip().lower() if city and city.strip() else None

    results = []
    for org in orgs:
        if cat_filter and cat_filter != "other":
            if cat_filter not in [c.lower() for c in org.accepted_categories]:
                continue
        if city_filter and city_filter not in (org.city or "").lower():
            continue
        if search_term:
            haystack = " ".join([
                org.company_name or "",
                org.address or "",
                org.service_area_pin or "",
            ]).lower()
            if search_term not in haystack:
                continue
        results.append(_serialize_org(org))
    return results


@organizations_router.get(
    "/me",
    summary="Get authenticated organization profile and real DB collection dashboard metrics",
)
def get_my_organization(
    current_org_user: User = Depends(get_current_organization_user),
    db: Session = Depends(get_db),
):
    vp = current_org_user.vendor_profile
    org_data = _serialize_org(vp).model_dump()

    # Compute genuine database metrics for this organization
    assigned = (
        db.query(PickupRequest)
        .filter(PickupRequest.vendor_id == current_org_user.id)
        .all()
    )
    targeted_pending = (
        db.query(PickupRequest)
        .filter(
            PickupRequest.status == PickupStatus.REQUESTED.value,
            PickupRequest.vendor_id.is_(None),
            PickupRequest.preferred_organization_id == vp.id,
        )
        .count()
    )
    open_pool_count = (
        db.query(PickupRequest)
        .filter(
            PickupRequest.status == PickupStatus.REQUESTED.value,
            PickupRequest.vendor_id.is_(None),
            PickupRequest.preferred_organization_id.is_(None),
        )
        .count()
        if vp.approval_status == VendorStatus.APPROVED.value
        else 0
    )

    # Category factors for estimated weight when user didn't enter explicit kg
    cat_weights = {
        c.slug: c.avg_weight_kg
        for c in db.query(WasteCategory).all()
    }

    accepted_count = 0
    scheduled_count = 0
    picked_up_count = 0
    completed_count = 0
    rejected_count = 0
    total_units_collected = 0
    total_weight_kg = 0.0
    monthly_map = defaultdict(lambda: {"month": "", "collections": 0, "weight_kg": 0.0})
    category_map = defaultdict(lambda: {"category": "", "count": 0, "weight_kg": 0.0})

    for req in assigned:
        if req.status == PickupStatus.ACCEPTED.value:
            accepted_count += 1
        elif req.status == PickupStatus.SCHEDULED.value:
            scheduled_count += 1
        elif req.status == PickupStatus.PICKED_UP.value:
            picked_up_count += 1
        elif req.status == PickupStatus.COMPLETED.value:
            completed_count += 1
        elif req.status == PickupStatus.DECLINED.value:
            rejected_count += 1

        if req.status in (PickupStatus.PICKED_UP.value, PickupStatus.COMPLETED.value):
            qty = req.quantity_count or 1
            wt = req.approx_weight_kg if req.approx_weight_kg is not None else (qty * cat_weights.get(req.item_category, 0.5))
            total_units_collected += qty
            total_weight_kg += wt

            ref_dt = req.completed_at or req.updated_at or req.created_at
            month_key = ref_dt.strftime("%Y-%m") if ref_dt else "Unknown"
            monthly_map[month_key]["month"] = month_key
            monthly_map[month_key]["collections"] += 1
            monthly_map[month_key]["weight_kg"] = round(monthly_map[month_key]["weight_kg"] + wt, 2)

            category_map[req.item_category]["category"] = req.item_category
            category_map[req.item_category]["count"] += 1
            category_map[req.item_category]["weight_kg"] = round(category_map[req.item_category]["weight_kg"] + wt, 2)

    monthly_series = [monthly_map[k] for k in sorted(monthly_map.keys())]
    category_series = sorted(category_map.values(), key=lambda x: x["count"], reverse=True)

    return {
        "organization": org_data,
        "stats": {
            "total_incoming": targeted_pending + open_pool_count + len(assigned),
            "pending_direct_requests": targeted_pending,
            "open_pool_available": open_pool_count,
            "accepted_requests": accepted_count,
            "scheduled_requests": scheduled_count,
            "picked_up_requests": picked_up_count,
            "completed_collections": completed_count,
            "rejected_requests": rejected_count,
            "total_units_collected": total_units_collected,
            "estimated_total_weight_kg": round(total_weight_kg, 2),
        },
        "monthly_stats": monthly_series,
        "category_breakdown": category_series,
    }


@organizations_router.put(
    "/me",
    response_model=OrganizationOut,
    summary="Update authenticated organization's profile and facility location",
)
def update_my_organization(
    payload: OrganizationUpdateRequest,
    current_org_user: User = Depends(get_current_organization_user),
    db: Session = Depends(get_db),
):
    vp = current_org_user.vendor_profile

    if payload.auth_number and payload.auth_number != vp.auth_number:
        duplicate = (
            db.query(VendorProfile)
            .filter(VendorProfile.auth_number == payload.auth_number, VendorProfile.id != vp.id)
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="License number is already registered.")
        vp.auth_number = payload.auth_number

    for field in (
        "company_name",
        "issuing_authority",
        "address",
        "city",
        "service_area_pin",
        "service_radius_km",
        "latitude",
        "longitude",
        "contact_phone",
        "contact_email",
        "website",
        "description",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(vp, field, val)

    if payload.accepted_categories is not None:
        if len(payload.accepted_categories) == 0:
            raise HTTPException(status_code=400, detail="Select at least one accepted e-waste category.")
        vp.accepted_categories = payload.accepted_categories

    if payload.service_area_pin and (payload.latitude is None and payload.longitude is None and (vp.latitude is None or vp.longitude is None)):
        lat, lon, _ = lookup_pin_coordinates(payload.service_area_pin)
        vp.latitude = lat
        vp.longitude = lon

    db.commit()
    db.refresh(vp)
    return _serialize_org(vp)


@organizations_router.get(
    "/{org_id}",
    response_model=OrganizationOut,
    summary="Get verified organization details by ID",
)
def get_organization_by_id(org_id: int, db: Session = Depends(get_db)):
    vp = (
        db.query(VendorProfile)
        .join(User, VendorProfile.user_id == User.id)
        .filter(
            VendorProfile.id == org_id,
            VendorProfile.approval_status == VendorStatus.APPROVED.value,
            VendorProfile.is_demo_sample.is_(False),
            User.is_active.is_(True),
        )
        .first()
    )
    if not vp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verified organization not found.")
    return _serialize_org(vp)


@geo_router.get("/geocode", summary="Geocode address or PIN code responsibly (local index + Nominatim)")
async def geocode_address(q: str = Query(..., min_length=2, max_length=200)):
    results = await geocode_location(q)
    return {
        "query": q,
        "count": len(results),
        "results": results,
    }
