"""
tests/test_pickups_workflow.py
──────────────────────────────
Comprehensive test suite verifying Phase 8 Role-Based Pickup Workflow:
  1. Citizen creates pickup request (tracking_id, status requested, audit event logged).
  2. Privacy masking: Unassigned approved vendor sees masked address and phone.
  3. Atomic acceptance: Status transitions to accepted, assigned vendor sees unmasked details.
  4. Concurrency race condition prevention: Second vendor trying to accept gets 409 Conflict.
  5. Complete lifecycle: accepted -> scheduled -> picked_up -> completed, with full audit trail.
  6. Cancellation workflow: Requester cancels request; cancelled items cannot be accepted.
  7. Admin supervisory access: Admin views all system requests with unmasked data.
  8. Unapproved vendor rejection: Pending vendor receives 403 Forbidden.
"""

import sys
import json
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.models import (
    User,
    VendorProfile,
    UserRole,
    VendorStatus,
    Notification,
    WasteItem,
)
from backend.auth.security import hash_password, create_access_token


@pytest.fixture(scope="function")
def workflow_setup(client_and_session):
    """Seed pickup workflow actors into the shared isolated test database."""
    client, session = client_and_session

    # 1. Citizen User
    citizen = User(
        email="citizen@bangalore.in",
        username="citizen_one",
        password_hash=hash_password("UserPass@123"),
        full_name="Kavitha Ramesh",
        phone="+91 98450 11111",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add(citizen)

    # 2. Approved Vendor 1
    vendor1_user = User(
        email="vendor1@peenya-recyclers.in",
        username="vendor_peenya",
        password_hash=hash_password("VendorPass@123"),
        full_name="Anand Kumar",
        phone="+91 80 2839 0001",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(vendor1_user)
    session.flush()

    vp1 = VendorProfile(
        user_id=vendor1_user.id,
        company_name="Peenya Eco Recyclers Pvt Ltd",
        auth_number="KSPCB/EW/DEMO/2026/001",
        issuing_authority="KSPCB",
        service_area_pin="560058",
        service_radius_km=30.0,
        accepted_categories_json=json.dumps(["battery", "mobile_phone", "pcb"]),
        approval_status=VendorStatus.APPROVED.value,
    )
    session.add(vp1)

    # 3. Approved Vendor 2 (Competitor in Bengaluru)
    vendor2_user = User(
        email="vendor2@whitefield-recyclers.in",
        username="vendor_whitefield",
        password_hash=hash_password("VendorPass@123"),
        full_name="Mohan Raj",
        phone="+91 80 2845 0002",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(vendor2_user)
    session.flush()

    vp2 = VendorProfile(
        user_id=vendor2_user.id,
        company_name="Whitefield E-Waste Solutions",
        auth_number="KSPCB/EW/DEMO/2026/002",
        issuing_authority="KSPCB",
        service_area_pin="560066",
        service_radius_km=30.0,
        accepted_categories_json=json.dumps(["battery", "pcb", "cfl_bulb"]),
        approval_status=VendorStatus.APPROVED.value,
    )
    session.add(vp2)

    # 4. Pending Vendor (Unapproved)
    pending_vendor = User(
        email="pending@unverified.in",
        username="vendor_pending",
        password_hash=hash_password("VendorPass@123"),
        full_name="Unverified Collector",
        phone="+91 80 2222 3333",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(pending_vendor)
    session.flush()

    vp_pending = VendorProfile(
        user_id=pending_vendor.id,
        company_name="Pending Recyclers Enterprise",
        auth_number="KSPCB/EW/PENDING/003",
        issuing_authority="KSPCB",
        service_area_pin="560001",
        service_radius_km=15.0,
        accepted_categories_json=json.dumps(["battery"]),
        approval_status=VendorStatus.PENDING.value,
    )
    session.add(vp_pending)

    # 5. System Administrator
    admin_user = User(
        email="admin@ecoscan.gov.in",
        username="system_admin",
        password_hash=hash_password("AdminPass@123"),
        full_name="Environmental Audit Officer",
        phone="+91 80 2234 5678",
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    session.add(admin_user)
    session.commit()

    tokens = {
        "citizen": create_access_token(data={"sub": str(citizen.id), "username": citizen.username, "role": citizen.role}),
        "vendor1": create_access_token(data={"sub": str(vendor1_user.id), "username": vendor1_user.username, "role": vendor1_user.role}),
        "vendor2": create_access_token(data={"sub": str(vendor2_user.id), "username": vendor2_user.username, "role": vendor2_user.role}),
        "pending_vendor": create_access_token(data={"sub": str(pending_vendor.id), "username": pending_vendor.username, "role": pending_vendor.role}),
        "admin": create_access_token(data={"sub": str(admin_user.id), "username": admin_user.username, "role": admin_user.role}),
    }

    return client, session, tokens


def test_citizen_create_pickup_and_get_my_pickups(workflow_setup):
    client, session, tokens = workflow_setup

    payload = {
        "item_category": "battery",
        "estimated_quantity": "3 laptop lithium batteries",
        "locality": "Peenya 3rd Phase",
        "pin_code": "560058",
        "address_line": "Plot 42, 2nd Cross, Peenya Industrial Area",
        "contact_phone": "+91 98450 11111",
        "photo_consent": True,
        "notes": "Batteries slightly swollen, keep upright",
    }

    # Create request
    headers = {"Authorization": f"Bearer {tokens['citizen']}"}
    res = client.post("/api/pickups/", json=payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["tracking_id"].startswith("ECO-")
    assert data["status"] == "requested"
    assert data["hazard_level"] == "CRITICAL"
    assert data["address_line"] == "Plot 42, 2nd Cross, Peenya Industrial Area"
    assert data["contact_phone"] == "+91 98450 11111"
    request_id = data["id"]
    org_one = session.query(User).filter_by(username="vendor_peenya").one()
    org_two = session.query(User).filter_by(username="vendor_whitefield").one()
    pending_org = session.query(User).filter_by(username="vendor_pending").one()
    assert session.query(Notification).filter_by(user_id=org_one.id, title="New Pickup Request").count() == 1
    assert session.query(Notification).filter_by(user_id=org_two.id, title="New Pickup Request").count() == 0
    assert session.query(Notification).filter_by(user_id=pending_org.id, title="New Pickup Request").count() == 0

    # Citizen lists their pickups
    my_res = client.get("/api/pickups/my", headers=headers)
    assert my_res.status_code == 200
    my_data = my_res.json()
    assert len(my_data) == 1
    assert my_data[0]["id"] == request_id


def test_privacy_masking_for_unassigned_approved_vendor(workflow_setup):
    client, session, tokens = workflow_setup

    # 1. Citizen creates pickup
    payload = {
        "item_category": "pcb",
        "estimated_quantity": "10 computer motherboards",
        "locality": "Peenya",
        "pin_code": "560058",
        "address_line": "Unit 5, Peenya Industrial Area",
        "contact_phone": "+91 98450 99999",
    }
    client.post("/api/pickups/", json=payload, headers={"Authorization": f"Bearer {tokens['citizen']}"})

    # 2. Approved vendor 1 browses available pickups
    v_headers = {"Authorization": f"Bearer {tokens['vendor1']}"}
    res = client.get("/api/pickups/available", headers=v_headers)
    assert res.status_code == 200
    available = res.json()
    assert len(available) == 1

    item = available[0]
    # Check Privacy Masking
    assert item["address_line"] == "[Restricted to Accepted Vendor - Locality: Peenya]"
    assert item["contact_phone"] == "[Protected - Released upon Pickup Acceptance]"
    # General locality and pin remain accessible for logistics
    assert item["locality"] == "Peenya"
    assert item["pin_code"] == "560058"
    assert item["status"] == "requested"


def test_organization_incoming_scope_returns_empty_or_matching_requests(workflow_setup):
    client, session, tokens = workflow_setup
    organization_headers = {
        "Authorization": f"Bearer {tokens['vendor1']}",
    }

    empty_response = client.get(
        "/api/pickups/organization?scope=incoming",
        headers=organization_headers,
    )
    assert empty_response.status_code == 200
    assert empty_response.json() == []

    create_response = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "Test pickup address",
            "contact_phone": "+91 98450 11111",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    assert create_response.status_code == 201

    incoming_response = client.get(
        "/api/pickups/organization?scope=incoming",
        headers=organization_headers,
    )
    assert incoming_response.status_code == 200
    incoming = incoming_response.json()
    assert [request["id"] for request in incoming] == [create_response.json()["id"]]
    assert incoming[0]["address_line"].startswith("[Restricted")

    pending_response = client.get(
        "/api/pickups/organization?scope=incoming",
        headers={"Authorization": f"Bearer {tokens['pending_vendor']}"},
    )
    assert pending_response.status_code == 403


def test_pickup_details_are_limited_to_targeted_organization(workflow_setup):
    client, session, tokens = workflow_setup
    preferred_org = session.query(VendorProfile).filter_by(company_name="Peenya Eco Recyclers Pvt Ltd").one()
    create_res = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "Private pickup address",
            "contact_phone": "+91 98450 11111",
            "preferred_organization_id": preferred_org.id,
            "photo_consent": True,
            "photo_filename": "consented-photo.jpg",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    assert create_res.status_code == 201
    request_id = create_res.json()["id"]

    authorized = client.get(
        f"/api/pickups/{request_id}",
        headers={"Authorization": f"Bearer {tokens['vendor1']}"},
    )
    assert authorized.status_code == 200
    assert authorized.json()["address_line"].startswith("[Restricted")
    assert authorized.json()["requester_name"] is None
    assert authorized.json()["user_id"] is None

    unrelated = client.get(
        f"/api/pickups/{request_id}",
        headers={"Authorization": f"Bearer {tokens['vendor2']}"},
    )
    assert unrelated.status_code == 403

    pending = client.get(
        f"/api/pickups/{request_id}",
        headers={"Authorization": f"Bearer {tokens['pending_vendor']}"},
    )
    assert pending.status_code == 403
    for token_key in ("vendor2", "pending_vendor"):
        photo = client.get(
            f"/api/pickups/{request_id}/photo",
            headers={"Authorization": f"Bearer {tokens[token_key]}"},
        )
        assert photo.status_code == 403


def test_vendor_atomic_acceptance_and_privacy_unmasking(workflow_setup):
    client, session, tokens = workflow_setup

    # 1. Citizen creates pickup
    create_res = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "2 swollen lithium packs",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "Factory 12, Peenya Industrial Estate",
            "contact_phone": "+91 98450 12345",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    req_id = create_res.json()["id"]

    # 2. Vendor 1 accepts request
    v1_headers = {"Authorization": f"Bearer {tokens['vendor1']}"}
    accept_res = client.post(f"/api/pickups/{req_id}/accept", headers=v1_headers)
    assert accept_res.status_code == 200
    data = accept_res.json()
    assert data["status"] == "accepted"
    assert data["vendor_company"] == "Peenya Eco Recyclers Pvt Ltd"

    # 3. Privacy Unmasking: Assigned vendor now sees full details
    assert data["address_line"] == "Factory 12, Peenya Industrial Estate"
    assert data["contact_phone"] == "+91 98450 12345"

    # 4. A non-assigned organization cannot retrieve the request.
    v2_headers = {"Authorization": f"Bearer {tokens['vendor2']}"}
    inspect_res = client.get(f"/api/pickups/{req_id}", headers=v2_headers)
    assert inspect_res.status_code == 403


def test_open_pickup_acceptance_requires_category_and_service_area(workflow_setup):
    client, session, tokens = workflow_setup
    vendor = session.query(VendorProfile).filter_by(company_name="Peenya Eco Recyclers Pvt Ltd").one()
    vendor.service_radius_km = 0.1
    session.commit()

    headers = {"Authorization": f"Bearer {tokens['citizen']}"}
    outside_area = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Central Bengaluru",
            "pin_code": "560001",
            "address_line": "12 Example Road, Central Bengaluru",
            "contact_phone": "+91 98450 11111",
        },
        headers=headers,
    )
    assert outside_area.status_code == 201
    response = client.post(
        f"/api/pickups/{outside_area.json()['id']}/accept",
        headers={"Authorization": f"Bearer {tokens['vendor1']}"},
    )
    assert response.status_code == 403

    unsupported_category = client.post(
        "/api/pickups/",
        json={
            "item_category": "keyboard",
            "estimated_quantity": "1 keyboard",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "12 Example Road, Peenya",
            "contact_phone": "+91 98450 11111",
        },
        headers=headers,
    )
    assert unsupported_category.status_code == 201
    for vendor_key in ("vendor1", "vendor2"):
        response = client.post(
            f"/api/pickups/{unsupported_category.json()['id']}/accept",
            headers={"Authorization": f"Bearer {tokens[vendor_key]}"},
        )
        assert response.status_code == 403


def test_pickup_rejects_another_users_scan(workflow_setup):
    client, session, tokens = workflow_setup
    other_user = User(
        email="other-citizen@example.in",
        username="other_citizen",
        password_hash=hash_password("OtherPass@123"),
        full_name="Other Citizen",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add(other_user)
    session.flush()
    scan = WasteItem(
        scan_uuid=str(uuid.uuid4()),
        user_id=other_user.id,
        predicted_category="battery",
        final_category="battery",
        confidence=0.9,
        top_3_json="[]",
    )
    session.add(scan)
    session.commit()

    response = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "12 Example Road, Peenya",
            "contact_phone": "+91 98450 11111",
            "waste_item_id": scan.id,
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )

    assert response.status_code == 404
    assert "authenticated user" in response.json()["detail"]


def test_pickup_date_validation_rejects_past_dates(workflow_setup):
    client, _, tokens = workflow_setup

    response = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "12 Example Road, Peenya",
            "contact_phone": "+91 98450 11111",
            "preferred_date": "2000-01-01",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )

    assert response.status_code == 422
    assert "cannot be in the past" in response.json()["detail"][0]["msg"]


def test_concurrency_double_accept_conflict(workflow_setup):
    client, session, tokens = workflow_setup

    # 1. Create pickup
    create_res = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 item",
            "locality": "Hebbal",
            "pin_code": "560092",
            "address_line": "Apartment 10, Hebbal Lake View",
            "contact_phone": "+91 98450 22222",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    req_id = create_res.json()["id"]

    # 2. Vendor 1 successfully claims request
    v1_headers = {"Authorization": f"Bearer {tokens['vendor1']}"}
    claim1 = client.post(f"/api/pickups/{req_id}/accept", headers=v1_headers)
    assert claim1.status_code == 200

    # 3. Vendor 2 concurrently attempts to claim same request -> 409 Conflict
    v2_headers = {"Authorization": f"Bearer {tokens['vendor2']}"}
    claim2 = client.post(f"/api/pickups/{req_id}/accept", headers=v2_headers)
    assert claim2.status_code == 409
    assert "already been claimed" in claim2.json()["detail"]


def test_complete_lifecycle_transitions_and_audit_trail(workflow_setup):
    client, session, tokens = workflow_setup

    # 1. Requested
    create_res = client.post(
        "/api/pickups/",
        json={
            "item_category": "mobile_phone",
            "estimated_quantity": "5 units",
            "locality": "Koramangala",
            "pin_code": "560034",
            "address_line": "House 18, 5th Block, Koramangala",
            "contact_phone": "+91 98450 33333",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    req_id = create_res.json()["id"]

    v1_headers = {"Authorization": f"Bearer {tokens['vendor1']}"}

    # 2. Accepted
    client.post(f"/api/pickups/{req_id}/accept", headers=v1_headers)

    # 3. Scheduled
    sched_time = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    sched_res = client.post(
        f"/api/pickups/{req_id}/schedule",
        json={"scheduled_date": sched_time, "notes": "Electric collection van dispatched"},
        headers=v1_headers,
    )
    assert sched_res.status_code == 200
    assert sched_res.json()["status"] == "scheduled"

    # Attempting to complete before picked up must fail (400 Bad Request)
    premature = client.post(f"/api/pickups/{req_id}/complete", json={"notes": "Too early"}, headers=v1_headers)
    assert premature.status_code == 400

    # 4. Mark Picked Up
    picked_res = client.post(
        f"/api/pickups/{req_id}/mark-picked-up",
        json={"notes": "Items collected with sealed anti-static bag"},
        headers=v1_headers,
    )
    assert picked_res.status_code == 200
    assert picked_res.json()["status"] == "picked_up"

    # 5. Complete
    complete_res = client.post(
        f"/api/pickups/{req_id}/complete",
        json={"notes": "Disassembled and material segregated at Peenya facility"},
        headers=v1_headers,
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "completed"
    assert complete_res.json()["completed_at"] is not None

    # 6. Audit Trail Verification
    events_res = client.get(f"/api/pickups/{req_id}/events", headers=v1_headers)
    assert events_res.status_code == 200
    events = events_res.json()
    assert len(events) == 5
    statuses = [e["new_status"] for e in events]
    assert statuses == ["requested", "accepted", "scheduled", "picked_up", "completed"]


def test_cancellation_workflow(workflow_setup):
    client, session, tokens = workflow_setup

    # 1. Citizen creates pickup
    create_res = client.post(
        "/api/pickups/",
        json={
            "item_category": "pcb",
            "estimated_quantity": "1 item",
            "locality": "Jayanagar",
            "pin_code": "560041",
            "address_line": "12th Main, 4th Block, Jayanagar",
            "contact_phone": "+91 98450 44444",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    req_id = create_res.json()["id"]

    # 2. Citizen cancels pickup
    cancel_res = client.post(
        f"/api/pickups/{req_id}/cancel",
        json={"notes": "Donated to vocational training lab instead"},
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    # 3. Vendor trying to accept a cancelled request -> 409 Conflict
    v1_headers = {"Authorization": f"Bearer {tokens['vendor1']}"}
    claim = client.post(f"/api/pickups/{req_id}/accept", headers=v1_headers)
    assert claim.status_code == 409


def test_admin_supervisory_access(workflow_setup):
    client, session, tokens = workflow_setup

    # Citizen creates pickup
    client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "100 batteries",
            "locality": "Whitefield",
            "pin_code": "560066",
            "address_line": "Tech Park Gate 3, Whitefield",
            "contact_phone": "+91 80 4000 0000",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )

    # Admin lists all pickups
    admin_headers = {"Authorization": f"Bearer {tokens['admin']}"}
    res = client.get("/api/pickups/admin/all", headers=admin_headers)
    assert res.status_code == 200
    pickups = res.json()
    assert len(pickups) >= 1
    # Admin has unmasked access
    assert pickups[0]["address_line"] == "Tech Park Gate 3, Whitefield"
    assert pickups[0]["contact_phone"] == "+91 80 4000 0000"


def test_unapproved_vendor_rejected(workflow_setup):
    client, session, tokens = workflow_setup

    # Pending vendor cannot browse available pickups -> 403 Forbidden
    pending_headers = {"Authorization": f"Bearer {tokens['pending_vendor']}"}
    res = client.get("/api/pickups/available", headers=pending_headers)
    assert res.status_code == 403
    assert "pending administrative review" in res.json()["detail"]


def test_sequential_dispatch_advances_after_decline(workflow_setup):
    client, session, tokens = workflow_setup
    created = client.post(
        "/api/pickups/",
        json={
            "item_category": "battery",
            "estimated_quantity": "1 battery",
            "locality": "Peenya",
            "pin_code": "560058",
            "address_line": "12 Example Road, Peenya",
            "contact_phone": "+91 98450 11111",
        },
        headers={"Authorization": f"Bearer {tokens['citizen']}"},
    )
    assert created.status_code == 201
    request_id = created.json()["id"]
    first = session.query(User).filter_by(username="vendor_peenya").one()
    second = session.query(User).filter_by(username="vendor_whitefield").one()
    assert session.query(Notification).filter_by(user_id=first.id, title="New Pickup Request").count() == 1
    assert session.query(Notification).filter_by(user_id=second.id, title="New Pickup Request").count() == 0

    declined = client.post(
        f"/api/pickups/{request_id}/reject",
        json={"rejection_reason": "No collection capacity today"},
        headers={"Authorization": f"Bearer {tokens['vendor1']}"},
    )
    assert declined.status_code == 200
    assert declined.json()["status"] == "requested"
    assert declined.json()["preferred_organization_id"] == second.vendor_profile.id
    assert session.query(Notification).filter_by(user_id=second.id, title="New Pickup Request").count() == 1

    accepted = client.post(
        f"/api/pickups/{request_id}/accept",
        headers={"Authorization": f"Bearer {tokens['vendor2']}"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    assert accepted.json()["vendor_company"] == "Whitefield E-Waste Solutions"
