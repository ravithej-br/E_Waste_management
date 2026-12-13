"""
backend/pickups/service.py
──────────────────────────
Core business logic and state machine engine for E-Waste Pickup Requests:
  1. Citizen request initiation with optional targeted verified organization & GPS coords.
  2. Atomic conditional acceptance preventing double-booking race conditions.
  3. Organization rejection (for targeted/assigned requests) with mandatory audit log.
  4. Audited lifecycle transitions: requested -> accepted -> scheduled -> picked_up -> completed.
  5. Privacy preservation with role-based selective unmasking.
  6. Immutable event logging and cross-role notification dispatch.
"""

import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import update
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from backend.db.models import (
    User,
    VendorProfile,
    PickupRequest,
    RequestEvent,
    Notification,
    UserRole,
    VendorStatus,
    PickupStatus,
    STATUS_INPUT_ALIASES,
    to_canonical_status,
    WasteCategory,
    WasteItem,
)
from backend.pickups.schemas import (
    PickupCreateRequest,
    PickupScheduleRequest,
    PickupActionRequest,
    PickupStatusUpdateRequest,
    PickupResponse,
    RequestEventOut,
)
from backend.pickups.geo_lookup import calculate_haversine_distance, lookup_pin_coordinates
from backend.photo_store import delete_staged_photo
from backend.auth.dependencies import is_organization_role

DISPATCH_OFFER_TTL_HOURS = 2

DEFAULT_HAZARDS = {
    "battery": "CRITICAL",
    "cfl_bulb": "HIGH",
    "monitor_crt": "HIGH",
    "pcb": "MODERATE",
    "mobile_phone": "MODERATE",
    "keyboard": "LOW",
    "other": "MODERATE",
}


def utcnow():
    return datetime.now(timezone.utc)


def generate_tracking_id() -> str:
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:6].upper()
    return f"ECO-{date_str}-{short_uuid}"


def _infer_quantity_count(estimated_quantity: str, explicit_count: int) -> int:
    if explicit_count and explicit_count > 1:
        return explicit_count
    match = re.search(r"\b(\d+)\b", estimated_quantity or "")
    if match:
        val = int(match.group(1))
        if 1 <= val <= 10000:
            return val
    return max(1, explicit_count or 1)


def organization_pickup_distance(
    request: PickupRequest,
    profile: VendorProfile,
    max_distance_km: Optional[float] = None,
) -> Optional[float]:
    """Return distance when an organization can view or accept a request."""
    if profile.is_demo_sample:
        return None
    if (
        request.status != PickupStatus.REQUESTED.value
        or request.vendor_id is not None
    ):
        return None
    if request.dispatch_order_json is not None and request.preferred_organization_id != profile.id:
        return None
    if request.preferred_organization_id not in (None, profile.id):
        return None
    accepted_categories = {
        category.lower() for category in profile.accepted_categories
    }
    if request.item_category.lower() not in accepted_categories:
        return None

    vendor_lat, vendor_lon = profile.latitude, profile.longitude
    if vendor_lat is None or vendor_lon is None:
        vendor_lat, vendor_lon, _ = lookup_pin_coordinates(
            profile.service_area_pin
        )
    request_lat, request_lon = request.latitude, request.longitude
    if request_lat is None or request_lon is None:
        request_lat, request_lon, _ = lookup_pin_coordinates(request.pin_code)

    distance = calculate_haversine_distance(
        vendor_lat,
        vendor_lon,
        request_lat,
        request_lon,
    )
    if request.preferred_organization_id == profile.id:
        return distance

    radius = (
        max_distance_km
        if max_distance_km is not None
        else profile.service_radius_km
    )
    if radius is not None and distance > radius:
        return None
    return distance


def create_pickup_request(
    db: Session,
    user: User,
    payload: PickupCreateRequest,
) -> PickupRequest:
    """Creates a new pickup request in 'requested' (PENDING) state and records audit event."""
    category_slug = payload.item_category.strip().lower()
    category = (
        db.query(WasteCategory)
        .filter(
            WasteCategory.slug == category_slug,
            WasteCategory.is_active.is_(True),
        )
        .first()
    )
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown or inactive e-waste category '{category_slug}'.",
        )

    if payload.waste_item_id is not None:
        scan = (
            db.query(WasteItem)
            .filter(
                WasteItem.id == payload.waste_item_id,
                WasteItem.user_id == user.id,
            )
            .first()
        )
        if not scan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked scan was not found for the authenticated user.",
            )

    target_org_id = (
        payload.preferred_organization_id or payload.organization_id
    )
    target_org: Optional[VendorProfile] = None
    if target_org_id is not None:
        target_org = (
            db.query(VendorProfile)
            .filter(VendorProfile.id == target_org_id)
            .first()
        )
        if not target_org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected recycling organization not found.",
            )
        if target_org.approval_status != VendorStatus.APPROVED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Pickup requests can only be assigned to verified/"
                    "approved recycling organizations."
                ),
            )
        if target_org.is_demo_sample:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Demo sample organizations cannot receive pickup "
                    "requests."
                ),
            )
        if not target_org.user or not target_org.user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "The selected recycling organization is not currently "
                    "active."
                ),
            )
        target_categories = {
            value.lower() for value in target_org.accepted_categories
        }
        if category_slug not in target_categories:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "The selected recycling organization does not accept "
                    "this e-waste category."
                ),
            )

    tracking_id = generate_tracking_id()
    hazard = payload.hazard_level or DEFAULT_HAZARDS.get(category_slug, "MODERATE")

    if payload.latitude is not None and payload.longitude is not None:
        lat, lon = payload.latitude, payload.longitude
    else:
        lat, lon, _ = lookup_pin_coordinates(payload.pin_code)

    qty_count = _infer_quantity_count(
        payload.estimated_quantity,
        payload.quantity_count,
    )
    extra_notes = payload.additional_instructions or payload.notes

    request = PickupRequest(
        tracking_id=tracking_id,
        user_id=user.id,
        preferred_organization_id=target_org.id if target_org else None,
        waste_item_id=payload.waste_item_id,
        item_category=category_slug,
        estimated_quantity=payload.estimated_quantity,
        quantity_count=qty_count,
        approx_weight_kg=payload.approx_weight_kg,
        hazard_level=hazard,
        status=PickupStatus.REQUESTED.value,
        locality=payload.locality,
        pin_code=payload.pin_code,
        address_line=payload.address_line,
        contact_phone=payload.contact_phone,
        latitude=lat,
        longitude=lon,
        preferred_date=payload.preferred_date,
        preferred_time=payload.preferred_time,
        additional_instructions=extra_notes,
        photo_consent=bool(payload.photo_consent or payload.photo_filename),
        photo_filename=(
            payload.photo_filename
            if (payload.photo_consent or payload.photo_filename)
            else None
        ),
    )
    db.add(request)
    db.flush()

    db.add(
        RequestEvent(
            request_id=request.id,
            actor_id=user.id,
            previous_status=None,
            new_status=PickupStatus.REQUESTED.value,
            notes=extra_notes or "Pickup request created by citizen",
        )
    )

    profiles = (
        db.query(VendorProfile)
        .join(User, VendorProfile.user_id == User.id)
        .filter(
            VendorProfile.approval_status == VendorStatus.APPROVED.value,
            User.is_active.is_(True),
        )
        .all()
    )
    # Temporarily clear the preferred target while calculating the complete fallback queue.
    request.preferred_organization_id = None
    ranked = []
    for profile in profiles:
        if target_org is not None and profile.id == target_org.id:
            continue
        distance = organization_pickup_distance(request, profile)
        if distance is not None:
            ranked.append((distance, profile))
    ranked.sort(key=lambda item: (item[0], item[1].id))
    # A citizen-selected recycler gets first opportunity; otherwise use nearest first.
    eligible_orgs = ([target_org] if target_org else []) + [profile for _, profile in ranked]

    request.dispatch_order_json = json.dumps([org.id for org in eligible_orgs])
    request.dispatch_index = 0
    request.preferred_organization_id = eligible_orgs[0].id if eligible_orgs else None
    request.preferred_organization = eligible_orgs[0] if eligible_orgs else None
    request.dispatch_expires_at = utcnow() + timedelta(hours=DISPATCH_OFFER_TTL_HOURS) if eligible_orgs else None

    db.add(
        Notification(
            user_id=user.id,
            title="Pickup Request Submitted",
            message=(
                f"Request {tracking_id} submitted for {category_slug}."
                + (
                    f" Sent to {target_org.company_name}."
                    if target_org
                    else (
                        f" Your request is being offered to the nearest of "
                        f"{len(eligible_orgs)} eligible verified recycler(s) first."
                        if eligible_orgs
                        else (
                            " No verified organization currently matches "
                            "the category and service area."
                        )
                    )
                )
            ),
            link=f"/user/pickups/{request.id}",
        )
    )

    if eligible_orgs:
        first_org = eligible_orgs[0]
        db.add(Notification(
            user_id=first_org.user_id,
            title="New Pickup Request",
            message=f"New {category_slug} pickup request ({tracking_id}) in {payload.locality} ({payload.pin_code}). You have {DISPATCH_OFFER_TTL_HOURS} hours to accept or decline.",
            link=f"/organization/requests/{request.id}",
        ))

    db.commit()
    db.refresh(request)
    return request


def _dispatch_queue(request: PickupRequest) -> list[int]:
    try:
        return [int(value) for value in json.loads(request.dispatch_order_json or '[]')]
    except (TypeError, ValueError):
        return []


def advance_pickup_dispatch(db: Session, request: PickupRequest, reason: str, actor_id: Optional[int] = None) -> PickupRequest:
    """Offer a pending request to the next nearest recycler in its persisted queue."""
    queue = _dispatch_queue(request)
    next_index = (request.dispatch_index or 0) + 1
    previous_org = request.preferred_organization
    request.dispatch_index = next_index
    request.dispatch_expires_at = None
    request.updated_at = utcnow()
    next_org = None
    while next_index < len(queue):
        candidate = db.query(VendorProfile).filter(VendorProfile.id == queue[next_index]).first()
        if candidate and candidate.approval_status == VendorStatus.APPROVED.value and candidate.user and candidate.user.is_active and not candidate.is_demo_sample:
            next_org = candidate
            break
        next_index += 1
        request.dispatch_index = next_index
    if next_org:
        request.preferred_organization_id = next_org.id
        request.preferred_organization = next_org
        request.dispatch_expires_at = utcnow() + __import__('datetime').timedelta(hours=DISPATCH_OFFER_TTL_HOURS)
        db.add(Notification(user_id=next_org.user_id, title='New Pickup Request', message=f'New {request.item_category} pickup request ({request.tracking_id}) in {request.locality} ({request.pin_code}). You have {DISPATCH_OFFER_TTL_HOURS} hours to accept or decline.', link=f'/organization/requests/{request.id}'))
        db.add(Notification(user_id=request.user_id, title='Finding Your Next Recycler', message=f'{previous_org.company_name if previous_org else "The previous recycler"} could not accept request {request.tracking_id}. It has been offered to the next nearest verified recycler.', link=f'/user/pickups/{request.id}'))
    else:
        request.preferred_organization_id = None
        request.preferred_organization = None
        request.dispatch_expires_at = None
        request.rejection_reason = 'No eligible recycler accepted this request. It remains open for administrator review.'
        db.add(Notification(user_id=request.user_id, title='No Recycler Available Yet', message=f'No eligible recycler accepted request {request.tracking_id}. Please contact support for assistance.', link=f'/user/pickups/{request.id}'))
    db.add(RequestEvent(request_id=request.id, actor_id=actor_id or request.user_id, previous_status=PickupStatus.REQUESTED.value, new_status=PickupStatus.REQUESTED.value, notes=f'Dispatch advanced: {reason}'))
    db.commit()
    db.refresh(request)
    return request


def advance_expired_pickup_dispatches(db: Session) -> int:
    """Advance expired offers; called by the application worker and queue reads."""
    expired = db.query(PickupRequest).filter(PickupRequest.status == PickupStatus.REQUESTED.value, PickupRequest.vendor_id.is_(None), PickupRequest.dispatch_order_json.isnot(None), PickupRequest.dispatch_expires_at.isnot(None), PickupRequest.dispatch_expires_at <= utcnow()).all()
    for request in expired:
        advance_pickup_dispatch(db, request, 'Offer response window expired.')
    return len(expired)

def accept_pickup_request_atomically(
    db: Session,
    vendor_user: User,
    request_id: int,
) -> PickupRequest:
    """
    Executes atomic conditional SQL update to claim a request.
    Enforces targeted organization ownership when preferred_organization_id is set.
    """
    existing = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")
    if existing.status != PickupStatus.REQUESTED.value or existing.vendor_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This pickup request has already been claimed or is no longer available.",
        )

    profile = vendor_user.vendor_profile
    if existing.dispatch_order_json is not None and existing.dispatch_expires_at is not None:
        expiry = existing.dispatch_expires_at
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry <= utcnow():
            advance_pickup_dispatch(db, existing, "Offer expired before acceptance.")
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This recycler offer has expired and has been forwarded to the next eligible organization.",
            )
    if profile is None or profile.approval_status != VendorStatus.APPROVED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an approved recycling organization can accept pickup requests.",
        )
    if organization_pickup_distance(existing, profile) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This pickup request is not eligible for your organization.",
        )

    now = utcnow()
    stmt = (
        update(PickupRequest)
        .where(
            PickupRequest.id == request_id,
            PickupRequest.vendor_id.is_(None),
            PickupRequest.status == PickupStatus.REQUESTED.value,
        )
        .values(
            vendor_id=vendor_user.id,
            status=PickupStatus.ACCEPTED.value,
            dispatch_expires_at=None,
            updated_at=now,
        )
    )
    result = db.execute(stmt)
    db.commit()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This pickup request has already been claimed or is no longer available.",
        )

    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    company = vendor_user.vendor_profile.company_name if vendor_user.vendor_profile else vendor_user.full_name

    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=vendor_user.id,
            previous_status=PickupStatus.REQUESTED.value,
            new_status=PickupStatus.ACCEPTED.value,
            notes=f"Accepted by verified organization: {company}",
        )
    )
    db.add(
        Notification(
            user_id=req.user_id,
            title="Pickup Request Accepted",
            message=f"Your e-waste request ({req.tracking_id}) was accepted by '{company}'. They will schedule collection soon.",
            link=f"/user/pickups/{req.id}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


def reject_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Allows a targeted organization (or assigned org before pickup, or admin) to reject a request."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    is_admin = actor_user.role == UserRole.ADMIN.value
    my_org_id = actor_user.vendor_profile.id if actor_user.vendor_profile else None
    is_targeted_org = my_org_id is not None and req.preferred_organization_id == my_org_id
    is_assigned_org = req.vendor_id == actor_user.id

    if not (is_admin or is_targeted_org or is_assigned_org):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the selected or assigned recycling organization can reject this pickup request.",
        )

    if req.status not in (PickupStatus.REQUESTED.value, PickupStatus.ACCEPTED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject request in '{req.status}' state.",
        )

    reason = (payload.rejection_reason or payload.notes or "Organization unavailable for this collection slot.").strip()
    if req.dispatch_order_json is not None and req.status == PickupStatus.REQUESTED.value and is_targeted_org:
        return advance_pickup_dispatch(db, req, f"Offer declined by {actor_user.vendor_profile.company_name}: {reason}", actor_id=actor_user.id)

    prev_status = req.status
    req.status = PickupStatus.DECLINED.value
    req.rejection_reason = reason
    if req.vendor_id is None and is_targeted_org:
        req.vendor_id = actor_user.id
    req.updated_at = utcnow()

    company = actor_user.vendor_profile.company_name if actor_user.vendor_profile else actor_user.full_name
    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=actor_user.id,
            previous_status=prev_status,
            new_status=PickupStatus.DECLINED.value,
            notes=f"Rejected by {company}: {reason}",
        )
    )
    db.add(
        Notification(
            user_id=req.user_id,
            title="Pickup Request Rejected",
            message=f"Request {req.tracking_id} was rejected by '{company}'. Reason: {reason}",
            link=f"/user/pickups/{req.id}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


def schedule_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupScheduleRequest,
) -> PickupRequest:
    """Schedules date and time for an accepted pickup."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    if actor_user.role != UserRole.ADMIN.value and req.vendor_id != actor_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the assigned vendor can schedule this pickup")

    if req.status not in (PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot schedule request in '{req.status}' state. Must be 'accepted'.",
        )

    prev_status = req.status
    req.status = PickupStatus.SCHEDULED.value
    req.scheduled_date = payload.scheduled_date
    req.updated_at = utcnow()

    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=actor_user.id,
            previous_status=prev_status,
            new_status=PickupStatus.SCHEDULED.value,
            notes=f"Scheduled for {payload.scheduled_date.strftime('%Y-%m-%d %H:%M')}. Notes: {payload.notes or 'None'}",
        )
    )
    db.add(
        Notification(
            user_id=req.user_id,
            title="Pickup Scheduled",
            message=f"Collection for {req.tracking_id} scheduled for {payload.scheduled_date.strftime('%d %b %Y, %I:%M %p')}.",
            link=f"/user/pickups/{req.id}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


def mark_request_picked_up(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Updates status to 'picked_up' when item is collected from citizen."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    if actor_user.role != UserRole.ADMIN.value and req.vendor_id != actor_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only assigned vendor can mark item picked up")

    if req.status not in (PickupStatus.ACCEPTED.value, PickupStatus.SCHEDULED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot mark picked up from status '{req.status}'.",
        )

    prev_status = req.status
    req.status = PickupStatus.PICKED_UP.value
    req.updated_at = utcnow()

    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=actor_user.id,
            previous_status=prev_status,
            new_status=PickupStatus.PICKED_UP.value,
            notes=payload.notes or "Item collected from citizen address",
        )
    )
    db.add(
        Notification(
            user_id=req.user_id,
            title="E-Waste Collected",
            message=f"Your e-waste item ({req.item_category}) for {req.tracking_id} has been collected.",
            link=f"/user/pickups/{req.id}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


def complete_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Marks pickup 'completed' (RECYCLED) after material arrives at certified facility."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    if actor_user.role != UserRole.ADMIN.value and req.vendor_id != actor_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only assigned vendor can complete this pickup")

    if req.status != PickupStatus.PICKED_UP.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot complete request from status '{req.status}'. Item must be 'picked_up' first.",
        )

    prev_status = req.status
    now = utcnow()
    req.status = PickupStatus.COMPLETED.value
    req.completed_at = now
    req.updated_at = now

    if req.photo_filename:
        delete_staged_photo(req.photo_filename)
        req.photo_filename = None

    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=actor_user.id,
            previous_status=prev_status,
            new_status=PickupStatus.COMPLETED.value,
            notes=payload.notes or "E-waste securely transferred into authorized recycling process.",
        )
    )
    db.add(
        Notification(
            user_id=req.user_id,
            title="Recycling Process Completed",
            message=f"Request {req.tracking_id} successfully recycled according to E-Waste Rules 2022.",
            link=f"/user/pickups/{req.id}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


def cancel_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Cancels a pending, accepted, or scheduled pickup request."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    is_requester = req.user_id == actor_user.id
    is_assigned_vendor = req.vendor_id == actor_user.id
    is_admin = actor_user.role == UserRole.ADMIN.value

    if not (is_requester or is_assigned_vendor or is_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to cancel this pickup")

    if req.status in (PickupStatus.PICKED_UP.value, PickupStatus.COMPLETED.value, PickupStatus.DECLINED.value, PickupStatus.CANCELLED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel request in '{req.status}' state.",
        )

    prev_status = req.status
    req.status = PickupStatus.CANCELLED.value
    req.updated_at = utcnow()
    if req.photo_filename:
        delete_staged_photo(req.photo_filename)
        req.photo_filename = None

    db.add(
        RequestEvent(
            request_id=req.id,
            actor_id=actor_user.id,
            previous_status=prev_status,
            new_status=PickupStatus.CANCELLED.value,
            notes=payload.notes or f"Cancelled by {actor_user.role} ({actor_user.full_name})",
        )
    )

    if is_requester and req.vendor_id:
        db.add(
            Notification(
                user_id=req.vendor_id,
                title="Pickup Cancelled",
                message=f"Pickup {req.tracking_id} was cancelled by citizen.",
                link=f"/organization/requests/{req.id}",
            )
        )
    elif not is_requester:
        db.add(
            Notification(
                user_id=req.user_id,
                title="Pickup Cancelled",
                message=f"Pickup {req.tracking_id} was cancelled. Reason: {payload.notes or 'No reason provided'}",
                link=f"/user/pickups/{req.id}",
            )
        )

    db.commit()
    db.refresh(req)
    return req


def update_pickup_status_unified(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupStatusUpdateRequest,
) -> PickupRequest:
    """
    Unified status transition endpoint for verified organizations and admins.
    Rejects regular citizen users with 403 Forbidden.
    """
    if not (is_organization_role(actor_user.role) or actor_user.role == UserRole.ADMIN.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users cannot modify pickup collection statuses.",
        )

    target_raw = (payload.status or "").strip().upper()
    normalized = STATUS_INPUT_ALIASES.get(target_raw)
    if not normalized:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported status '{payload.status}'.",
        )

    if normalized == PickupStatus.ACCEPTED.value:
        return accept_pickup_request_atomically(db, actor_user, request_id)
    if normalized == PickupStatus.DECLINED.value:
        return reject_pickup_request(
            db,
            actor_user,
            request_id,
            PickupActionRequest(notes=payload.notes, rejection_reason=payload.rejection_reason),
        )
    if normalized == PickupStatus.SCHEDULED.value:
        if payload.scheduled_date is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="scheduled_date is required when transitioning to SCHEDULED.",
            )
        return schedule_pickup_request(
            db,
            actor_user,
            request_id,
            PickupScheduleRequest(scheduled_date=payload.scheduled_date, notes=payload.notes),
        )
    if normalized == PickupStatus.PICKED_UP.value:
        return mark_request_picked_up(db, actor_user, request_id, PickupActionRequest(notes=payload.notes))
    if normalized == PickupStatus.COMPLETED.value:
        return complete_pickup_request(db, actor_user, request_id, PickupActionRequest(notes=payload.notes))
    if normalized == PickupStatus.CANCELLED.value:
        return cancel_pickup_request(db, actor_user, request_id, PickupActionRequest(notes=payload.notes))

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid transition target '{payload.status}'.")


def serialize_pickup(
    req: PickupRequest,
    current_user: User,
    distance_km: Optional[float] = None,
) -> PickupResponse:
    """
    Applies role-based privacy masking.
    Only requester, assigned organization, or admin sees unmasked street address, exact coords, and direct phone.
    """
    is_requester = current_user.id == req.user_id
    is_assigned = (req.vendor_id is not None) and (current_user.id == req.vendor_id)
    is_admin = current_user.role == UserRole.ADMIN.value
    can_view_private = is_requester or is_assigned or is_admin

    if can_view_private:
        addr = req.address_line
        phone = req.contact_phone
        lat = req.latitude
        lon = req.longitude
        photo_fname = req.photo_filename if req.photo_consent else None
    else:
        addr = f"[Restricted to Accepted Vendor - Locality: {req.locality}]"
        phone = "[Protected - Released upon Pickup Acceptance]"
        lat, lon, _ = lookup_pin_coordinates(req.pin_code)
        photo_fname = None

    vendor_name = None
    if req.assigned_vendor:
        if req.assigned_vendor.vendor_profile:
            vendor_name = req.assigned_vendor.vendor_profile.company_name
        else:
            vendor_name = req.assigned_vendor.full_name

    pref_org_name = req.preferred_organization.company_name if req.preferred_organization else None
    requester_name = req.requester.full_name if req.requester else None

    event_list = []
    if req.events:
        for ev in req.events:
            actor_name = ev.actor.full_name if ev.actor else None
            actor_role = ev.actor.role if ev.actor else None
            event_list.append(
                RequestEventOut(
                    id=ev.id,
                    request_id=ev.request_id,
                    actor_id=ev.actor_id,
                    actor_name=actor_name if can_view_private else None,
                    actor_role=actor_role if can_view_private else None,
                    previous_status=ev.previous_status,
                    new_status=ev.new_status,
                    canonical_status=to_canonical_status(ev.new_status),
                    notes=ev.notes if can_view_private else None,
                    timestamp=ev.timestamp,
                )
            )

    return PickupResponse(
        id=req.id,
        tracking_id=req.tracking_id,
        user_id=req.user_id if can_view_private else None,
        requester_name=requester_name if can_view_private else None,
        vendor_id=req.vendor_id,
        vendor_company=vendor_name,
        preferred_organization_id=req.preferred_organization_id,
        preferred_organization_name=pref_org_name,
        waste_item_id=req.waste_item_id,
        item_category=req.item_category,
        estimated_quantity=req.estimated_quantity,
        quantity_count=req.quantity_count or 1,
        approx_weight_kg=req.approx_weight_kg,
        hazard_level=req.hazard_level,
        status=req.status,
        canonical_status=to_canonical_status(req.status),
        locality=req.locality,
        pin_code=req.pin_code,
        address_line=addr,
        contact_phone=phone,
        latitude=lat,
        longitude=lon,
        preferred_date=req.preferred_date,
        preferred_time=req.preferred_time,
        additional_instructions=req.additional_instructions if can_view_private else None,
        rejection_reason=req.rejection_reason,
        photo_consent=req.photo_consent,
        photo_filename=photo_fname,
        scheduled_date=req.scheduled_date,
        completed_at=req.completed_at,
        created_at=req.created_at,
        updated_at=req.updated_at,
        dispatch_expires_at=req.dispatch_expires_at,
        distance_km=distance_km,
        events=event_list if can_view_private else [],
        status_history=event_list if can_view_private else [],
    )
