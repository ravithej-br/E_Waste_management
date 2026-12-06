"""
backend/pickups/service.py
──────────────────────────
Core business logic and state machine engine for E-Waste Pickup Requests:
  1. Citizen request initiation with automatic PIN centroid geocoding.
  2. Atomic conditional acceptance (UPDATE ... WHERE vendor_id IS NULL) preventing race conditions.
  3. Audited lifecycle transitions: requested -> accepted -> scheduled -> picked_up -> completed.
  4. Privacy preservation with role-based selective unmasking.
  5. Immutable event logging and cross-role notification dispatch.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, List, Tuple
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
)
from backend.pickups.schemas import (
    PickupCreateRequest,
    PickupScheduleRequest,
    PickupActionRequest,
    PickupResponse,
    RequestEventOut,
)
from backend.pickups.geo_lookup import lookup_pin_coordinates, calculate_haversine_distance
from backend.photo_store import delete_staged_photo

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
    """Produces human-readable unique tracking string (e.g. ECO-20261130-A1B2C3)."""
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uuid = uuid.uuid4().hex[:6].upper()
    return f"ECO-{date_str}-{short_uuid}"


def create_pickup_request(
    db: Session,
    user: User,
    payload: PickupCreateRequest,
) -> PickupRequest:
    """Creates a new pickup request in 'requested' state and records creation audit event."""
    tracking_id = generate_tracking_id()
    hazard = payload.hazard_level or DEFAULT_HAZARDS.get(payload.item_category.lower(), "MODERATE")
    lat, lon, _ = lookup_pin_coordinates(payload.pin_code)

    request = PickupRequest(
        tracking_id=tracking_id,
        user_id=user.id,
        item_category=payload.item_category.lower(),
        estimated_quantity=payload.estimated_quantity,
        hazard_level=hazard,
        status=PickupStatus.REQUESTED.value,
        locality=payload.locality,
        pin_code=payload.pin_code,
        address_line=payload.address_line,
        contact_phone=payload.contact_phone,
        latitude=lat,
        longitude=lon,
        photo_consent=payload.photo_consent,
        photo_filename=payload.photo_filename if payload.photo_consent else None,
    )
    db.add(request)
    db.flush()

    # Immutable Audit Log
    event = RequestEvent(
        request_id=request.id,
        actor_id=user.id,
        previous_status=None,
        new_status=PickupStatus.REQUESTED.value,
        notes=payload.notes or "Pickup request created by citizen",
    )
    db.add(event)

    # In-app notification for requester
    notif = Notification(
        user_id=user.id,
        title="Pickup Request Submitted",
        message=f"Request {tracking_id} submitted for {payload.item_category}. Nearby authorized recyclers have been notified.",
        link=f"/pickups/{request.id}",
    )
    db.add(notif)

    db.commit()
    db.refresh(request)
    return request


def accept_pickup_request_atomically(
    db: Session,
    vendor_user: User,
    request_id: int,
) -> PickupRequest:
    """
    Executes atomic conditional SQL update to claim a request.
    Prevents double-booking / race conditions when multiple recyclers attempt to accept simultaneously.
    """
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
            updated_at=now,
        )
    )
    result = db.execute(stmt)
    db.commit()

    if result.rowcount == 0:
        req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
        if not req:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This pickup request has already been claimed or is no longer available.",
        )

    # Re-fetch accepted request
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    company = vendor_user.vendor_profile.company_name if vendor_user.vendor_profile else vendor_user.full_name

    # Immutable Audit Log
    event = RequestEvent(
        request_id=req.id,
        actor_id=vendor_user.id,
        previous_status=PickupStatus.REQUESTED.value,
        new_status=PickupStatus.ACCEPTED.value,
        notes=f"Accepted by verified vendor: {company}",
    )
    db.add(event)

    # Notification to citizen
    notif = Notification(
        user_id=req.user_id,
        title="Pickup Request Accepted",
        message=f"Your e-waste request ({req.tracking_id}) was accepted by '{company}'. They will schedule collection soon.",
        link=f"/pickups/{req.id}",
    )
    db.add(notif)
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

    event = RequestEvent(
        request_id=req.id,
        actor_id=actor_user.id,
        previous_status=prev_status,
        new_status=PickupStatus.SCHEDULED.value,
        notes=f"Scheduled for {payload.scheduled_date.strftime('%Y-%m-%d %H:%M')}. Notes: {payload.notes or 'None'}",
    )
    db.add(event)

    notif = Notification(
        user_id=req.user_id,
        title="Pickup Scheduled",
        message=f"Collection scheduled for {payload.scheduled_date.strftime('%d %b %Y, %I:%M %p')}.",
        link=f"/pickups/{req.id}",
    )
    db.add(notif)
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

    event = RequestEvent(
        request_id=req.id,
        actor_id=actor_user.id,
        previous_status=prev_status,
        new_status=PickupStatus.PICKED_UP.value,
        notes=payload.notes or "Item collected from citizen address",
    )
    db.add(event)

    notif = Notification(
        user_id=req.user_id,
        title="E-Waste Collected",
        message=f"Your e-waste item ({req.item_category}) has been collected by the recycling partner.",
        link=f"/pickups/{req.id}",
    )
    db.add(notif)
    db.commit()
    db.refresh(req)
    return req


def complete_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Marks pickup 'completed' after material arrives at certified facility."""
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

    # Privacy data retention cleanup: purge temporary staged photo upon lifecycle completion
    if req.photo_filename:
        delete_staged_photo(req.photo_filename)
        req.photo_filename = None

    event = RequestEvent(
        request_id=req.id,
        actor_id=actor_user.id,
        previous_status=prev_status,
        new_status=PickupStatus.COMPLETED.value,
        notes=payload.notes or "E-waste securely transferred into authorized recycling process.",
    )
    db.add(event)

    notif = Notification(
        user_id=req.user_id,
        title="Recycling Process Completed",
        message=f"Request {req.tracking_id} successfully processed according to E-Waste Rules 2022. Thank you for protecting the environment!",
        link=f"/pickups/{req.id}",
    )
    db.add(notif)
    db.commit()
    db.refresh(req)
    return req


def cancel_pickup_request(
    db: Session,
    actor_user: User,
    request_id: int,
    payload: PickupActionRequest,
) -> PickupRequest:
    """Cancels a requested or accepted pickup request."""
    req = db.query(PickupRequest).filter(PickupRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pickup request not found")

    # Only requester, assigned vendor, or admin can cancel
    is_requester = req.user_id == actor_user.id
    is_assigned_vendor = req.vendor_id == actor_user.id
    is_admin = actor_user.role == UserRole.ADMIN.value

    if not (is_requester or is_assigned_vendor or is_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to cancel this pickup")

    if req.status in (PickupStatus.PICKED_UP.value, PickupStatus.COMPLETED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel request in '{req.status}' state. Material has already been collected.",
        )

    prev_status = req.status
    req.status = PickupStatus.CANCELLED.value
    req.updated_at = utcnow()
    if req.photo_filename:
        delete_staged_photo(req.photo_filename)
        req.photo_filename = None

    event = RequestEvent(
        request_id=req.id,
        actor_id=actor_user.id,
        previous_status=prev_status,
        new_status=PickupStatus.CANCELLED.value,
        notes=payload.notes or f"Cancelled by {actor_user.role} ({actor_user.full_name})",
    )
    db.add(event)

    # Notify counterpart
    if is_requester and req.vendor_id:
        db.add(Notification(
            user_id=req.vendor_id,
            title="Pickup Cancelled",
            message=f"Pickup {req.tracking_id} was cancelled by citizen.",
            link=f"/pickups/{req.id}",
        ))
    elif not is_requester:
        db.add(Notification(
            user_id=req.user_id,
            title="Pickup Cancelled",
            message=f"Pickup {req.tracking_id} was cancelled. Reason: {payload.notes or 'No reason provided'}",
            link=f"/pickups/{req.id}",
        ))

    db.commit()
    db.refresh(req)
    return req


def serialize_pickup(
    req: PickupRequest,
    current_user: User,
    distance_km: Optional[float] = None,
) -> PickupResponse:
    """
    Applies role-based privacy masking.
    Only the citizen requester, assigned vendor, or admin sees unmasked street address and direct phone.
    All other viewers receive masked strings.
    """
    is_requester = current_user.id == req.user_id
    is_assigned = (req.vendor_id is not None) and (current_user.id == req.vendor_id)
    is_admin = current_user.role == UserRole.ADMIN.value
    can_view_private = is_requester or is_assigned or is_admin

    if can_view_private:
        addr = req.address_line
        phone = req.contact_phone
    else:
        addr = f"[Restricted to Accepted Vendor - Locality: {req.locality}]"
        phone = "[Protected - Released upon Pickup Acceptance]"

    vendor_name = None
    if req.assigned_vendor:
        if req.assigned_vendor.vendor_profile:
            vendor_name = req.assigned_vendor.vendor_profile.company_name
        else:
            vendor_name = req.assigned_vendor.full_name

    requester_name = req.requester.full_name if req.requester else None

    # Events mapping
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
                    actor_name=actor_name,
                    actor_role=actor_role,
                    previous_status=ev.previous_status,
                    new_status=ev.new_status,
                    notes=ev.notes,
                    timestamp=ev.timestamp,
                )
            )

    return PickupResponse(
        id=req.id,
        tracking_id=req.tracking_id,
        user_id=req.user_id,
        requester_name=requester_name,
        vendor_id=req.vendor_id,
        vendor_company=vendor_name,
        item_category=req.item_category,
        estimated_quantity=req.estimated_quantity,
        hazard_level=req.hazard_level,
        status=req.status,
        locality=req.locality,
        pin_code=req.pin_code,
        address_line=addr,
        contact_phone=phone,
        photo_consent=req.photo_consent,
        scheduled_date=req.scheduled_date,
        completed_at=req.completed_at,
        created_at=req.created_at,
        updated_at=req.updated_at,
        distance_km=distance_km,
        events=event_list,
    )
