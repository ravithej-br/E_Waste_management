"""
tests/test_roles_auth.py
────────────────────────
Comprehensive test suite verifying Phase 7 Authentication and Role-Based Access Control (RBAC):
  1. Citizen user signup and authentication (JWT issuance).
  2. Vendor signup with pending status and duplicate prevention.
  3. Login with username and email, plus credential failure rejection.
  4. User profile inspection via /api/auth/me.
  5. RBAC Rule 1: Regular users are rejected from vendor endpoints (403 Forbidden).
  6. RBAC Rule 2: Vendors are rejected from admin endpoints (403 Forbidden).
  7. RBAC Rule 3: Pending vendors cannot access approved vendor endpoints (403 Forbidden).
  8. RBAC Rule 4: Approved vendors successfully access vendor-only endpoints (200 OK).
  9. RBAC Rule 5: Admins successfully access administrative endpoints (200 OK).
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.db.models import (
    User,
    VendorProfile,
    WasteItem,
    PickupRequest,
    RequestEvent,
    Notification,
    UserRole,
    VendorStatus,
)
from backend.auth.security import hash_password, create_access_token
from backend.db.seed import cleanup_demo_data


def test_citizen_signup_and_login(client_and_session):
    client, session = client_and_session

    # 1. Citizen Signup
    signup_payload = {
        "email": "anita.sharma@example.in",
        "username": "anita_s",
        "password": "SecurePassword@123",
        "full_name": "Anita Sharma",
        "phone": "+91 98450 11223",
    }
    res = client.post("/api/auth/signup/user", json=signup_payload)
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["role"] == "user"
    assert data["username"] == "anita_s"

    # 2. Duplicate Signup Rejected
    dup_res = client.post("/api/auth/signup/user", json=signup_payload)
    assert dup_res.status_code == 400

    # 3. Login with username
    login_user = client.post(
        "/api/auth/login",
        json={"email_or_username": "anita_s", "password": "SecurePassword@123"},
    )
    assert login_user.status_code == 200
    assert "access_token" in login_user.json()

    # 4. Login with email
    login_email = client.post(
        "/api/auth/login",
        json={"email_or_username": "anita.sharma@example.in", "password": "SecurePassword@123"},
    )
    assert login_email.status_code == 200

    # 5. Invalid credentials rejected
    fail_res = client.post(
        "/api/auth/login",
        json={"email_or_username": "anita_s", "password": "WrongPassword"},
    )
    assert fail_res.status_code == 401


def test_vendor_signup_and_pending_status(client_and_session):
    client, session = client_and_session

    vendor_payload = {
        "role": "organization",
        "email": "contact@greenewaste.in",
        "username": "green_ewaste",
        "password": "VendorSecret@123",
        "full_name": "Suresh Babu",
        "phone": "+91 80 2839 9999",
        "company_name": "Green E-Waste Recyclers Pvt Ltd",
        "auth_number": "KSPCB/EW/DEMO/2026/099",
        "issuing_authority": "KSPCB",
        "address": "Unit 5, Peenya Industrial Area",
        "latitude": 13.028123,
        "longitude": 77.519456,
        "service_area_pin": "560058",
        "service_radius_km": 20.0,
        "accepted_categories": ["battery", "mobile_phone", "pcb"],
    }

    res = client.post("/api/auth/register", json=vendor_payload)
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "vendor"
    assert data["vendor_status"] == "pending"
    organization = session.query(VendorProfile).filter_by(user_id=data["user_id"]).one()
    assert organization.address == "Unit 5, Peenya Industrial Area"
    assert organization.latitude == 13.028123
    assert organization.longitude == 77.519456

    # Duplicate auth_number rejected
    dup_vendor = {**vendor_payload, "email": "other@green.in", "username": "green2"}
    dup_res = client.post("/api/auth/register", json=dup_vendor)
    assert dup_res.status_code == 400
    assert "Authorization/License number is already registered" in dup_res.json()["detail"]


def test_get_current_user_profile(client_and_session):
    client, session = client_and_session

    # Create user
    user = User(
        email="citizen@bangalore.in",
        username="citizen_user",
        password_hash=hash_password("CitizenPass@123"),
        full_name="Kavitha Gowda",
        phone="+91 99000 12345",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add(user)
    session.commit()

    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})

    # Unauthenticated call fails
    no_auth = client.get("/api/auth/me")
    assert no_auth.status_code == 401

    # Authenticated call succeeds
    auth_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert auth_res.status_code == 200
    profile = auth_res.json()
    assert profile["email"] == "citizen@bangalore.in"
    assert profile["role"] == "user"
    assert profile["vendor_profile"] is None


def test_rbac_user_forbidden_from_vendor_endpoint(client_and_session):
    client, session = client_and_session

    user = User(
        email="citizen2@bangalore.in",
        username="citizen2",
        password_hash=hash_password("Pass@123"),
        full_name="Citizen Two",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add(user)
    session.commit()
    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})

    # Citizen accessing vendor-only endpoint -> 403 Forbidden
    res = client.get("/api/auth/test/vendor-only", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403
    assert "caller is not a registered vendor" in res.json()["detail"]


def test_rbac_vendor_forbidden_from_admin_endpoint(client_and_session):
    client, session = client_and_session

    vendor_user = User(
        email="vendor@example.in",
        username="vendor_user",
        password_hash=hash_password("Pass@123"),
        full_name="Vendor User",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(vendor_user)
    session.commit()
    token = create_access_token(data={"sub": str(vendor_user.id), "username": vendor_user.username, "role": vendor_user.role})

    # Vendor accessing admin-only endpoint -> 403 Forbidden
    res = client.get("/api/auth/test/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403
    assert "lacks permission" in res.json()["detail"]


def test_rbac_pending_vendor_forbidden_from_pickup_operations(client_and_session):
    client, session = client_and_session

    vendor_user = User(
        email="pending@vendor.in",
        username="pending_vendor",
        password_hash=hash_password("Pass@123"),
        full_name="Pending Recycler",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(vendor_user)
    session.flush()

    vp = VendorProfile(
        user_id=vendor_user.id,
        company_name="Pending Recycler Enterprise",
        auth_number="KSPCB/TEST/PENDING/01",
        issuing_authority="KSPCB",
        service_area_pin="560001",
        service_radius_km=10.0,
        accepted_categories='["battery"]',
        approval_status=VendorStatus.PENDING.value,
    )
    session.add(vp)
    session.commit()

    token = create_access_token(data={"sub": str(vendor_user.id), "username": vendor_user.username, "role": vendor_user.role})

    # Pending vendor accessing approved vendor endpoint -> 403 Forbidden
    res = client.get("/api/auth/test/vendor-only", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 403
    assert "pending administrative review" in res.json()["detail"]


def test_rbac_approved_vendor_access_granted(client_and_session):
    client, session = client_and_session

    vendor_user = User(
        email="approved@vendor.in",
        username="approved_vendor",
        password_hash=hash_password("Pass@123"),
        full_name="Approved Recycler",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(vendor_user)
    session.flush()

    vp = VendorProfile(
        user_id=vendor_user.id,
        company_name="Approved Recycler Enterprise",
        auth_number="KSPCB/TEST/APPROVED/01",
        issuing_authority="KSPCB",
        service_area_pin="560058",
        service_radius_km=25.0,
        accepted_categories='["battery", "cfl_bulb"]',
        approval_status=VendorStatus.APPROVED.value,
    )
    session.add(vp)
    session.commit()

    token = create_access_token(data={"sub": str(vendor_user.id), "username": vendor_user.username, "role": vendor_user.role})

    # Approved vendor accessing approved vendor endpoint -> 200 OK
    res = client.get("/api/auth/test/vendor-only", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    assert "Approved Recycler Enterprise" in body["message"]


def test_demo_organizations_are_not_operational_or_discoverable(client_and_session):
    client, session = client_and_session
    demo_user = User(
        email="sample-org@example.in",
        username="sample_org",
        password_hash=hash_password("SamplePass@123"),
        full_name="Sample Organization",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add(demo_user)
    session.flush()
    profile = VendorProfile(
        user_id=demo_user.id,
        company_name="Demo Sample Organization",
        auth_number="DEMO-SAMPLE-001",
        service_area_pin="560058",
        approval_status=VendorStatus.APPROVED.value,
        is_demo_sample=True,
    )
    session.add(profile)
    session.commit()
    token = create_access_token(
        data={
            "sub": str(demo_user.id),
            "username": demo_user.username,
            "role": demo_user.role,
        }
    )
    headers = {"Authorization": f"Bearer {token}"}

    discovery = client.get("/api/organizations/nearby")
    assert discovery.status_code == 200
    assert discovery.json()["count"] == 0
    demo_detail = client.get(f"/api/organizations/{profile.id}")
    assert demo_detail.status_code == 404
    operational = client.get("/api/auth/test/vendor-only", headers=headers)
    assert operational.status_code == 403


def test_inactive_organization_details_are_not_public(client_and_session):
    client, session = client_and_session
    inactive_user = User(
        email="inactive-org@example.in",
        username="inactive_org",
        password_hash=hash_password("InactivePass@123"),
        full_name="Inactive Organization",
        role=UserRole.VENDOR.value,
        is_active=False,
    )
    session.add(inactive_user)
    session.flush()
    profile = VendorProfile(
        user_id=inactive_user.id,
        company_name="Inactive Organization",
        auth_number="TEST-INACTIVE-001",
        service_area_pin="560058",
        approval_status=VendorStatus.APPROVED.value,
    )
    session.add(profile)
    session.commit()

    response = client.get(f"/api/organizations/{profile.id}")

    assert response.status_code == 404


def test_rbac_admin_access_granted(client_and_session):
    client, session = client_and_session

    admin_user = User(
        email="admin@ecoscan.gov.in",
        username="super_admin",
        password_hash=hash_password("AdminPass@123"),
        full_name="Chief Environmental Officer",
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    session.add(admin_user)
    session.commit()

    token = create_access_token(data={"sub": str(admin_user.id), "username": admin_user.username, "role": admin_user.role})

    # Admin accessing admin-only endpoint -> 200 OK
    res = client.get("/api/auth/test/admin-only", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "Chief Environmental Officer" in res.json()["message"]


def test_demo_cleanup_preserves_admin_authentication_and_permissions(client_and_session):
    client, session = client_and_session

    admin = User(
        email="admin@ecoscan.org",
        username="admin",
        password_hash=hash_password("AdminPassword@123"),
        full_name="EcoScan System Administrator",
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    citizen = User(
        email="user@citizendemo.in",
        username="citizen_priya",
        password_hash=hash_password("UserPassword@123"),
        full_name="Priya (Demo Citizen)",
        role=UserRole.USER.value,
        is_active=True,
    )
    organization = User(
        email="vendor@kspcb-demo.in",
        username="demo_vendor_approved",
        password_hash=hash_password("VendorPassword@123"),
        full_name="Demo Organization",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add_all([admin, citizen, organization])
    session.flush()

    profile = VendorProfile(
        user_id=organization.id,
        company_name="[DEMO SAMPLE] Bengaluru Green Recovery",
        auth_number="KSPCB/DEMO/2026/01",
        issuing_authority="KSPCB",
        service_area_pin="560058",
        service_radius_km=25.0,
        approval_status=VendorStatus.APPROVED.value,
        is_demo_sample=True,
    )
    profile.accepted_categories = ["battery"]
    scan = WasteItem(
        scan_uuid="demo-cleanup-scan",
        user_id=citizen.id,
        predicted_category="battery",
        final_category="battery",
        confidence=0.95,
        threshold_used=0.65,
        is_confident=True,
        top_3_json="[]",
        notes="Demo scan",
    )
    session.add_all([profile, scan])
    session.flush()

    pickup = PickupRequest(
        tracking_id="ECO-DEMO-CLEANUP",
        user_id=citizen.id,
        vendor_id=organization.id,
        preferred_organization_id=profile.id,
        waste_item_id=scan.id,
        item_category="battery",
        estimated_quantity="1 demo battery",
        hazard_level="HIGH",
        status="completed",
        locality="Demo Locality",
        pin_code="560058",
        address_line="Demo Address",
        contact_phone="+91 99999 99999",
        additional_instructions="Demo historical collection record.",
    )
    session.add(pickup)
    session.flush()
    session.add_all([
        RequestEvent(
            request_id=pickup.id,
            actor_id=citizen.id,
            previous_status=None,
            new_status="requested",
            notes="Demo pickup event",
        ),
        Notification(
            user_id=organization.id,
            title="Demo notification",
            message="A demo organization notification",
        ),
    ])
    session.commit()

    summary = cleanup_demo_data(session)

    assert summary["users_deleted"] == 2
    assert summary["organizations_deleted"] == 1
    assert summary["scans_deleted"] == 1
    assert summary["pickups_deleted"] == 1
    assert summary["administrators_preserved"] == 1

    login = client.post(
        "/api/auth/login",
        json={"email_or_username": "admin@ecoscan.org", "password": "AdminPassword@123"},
    )
    assert login.status_code == 200
    assert login.json()["role"] == "admin"

    token = login.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "admin@ecoscan.org"
    assert me.json()["role"] == "admin"

    admin_test = client.get(
        "/api/auth/test/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert admin_test.status_code == 200
