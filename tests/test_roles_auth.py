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
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import MAX_UPLOAD_SIZE_MB
from backend.db.base import Base, get_db
from backend.db.models import PickupRequest, User, VendorProfile, UserRole, VendorStatus
from backend.auth.security import hash_password, create_access_token
from backend.main import app


@pytest.fixture(scope="function")
def client_and_session():
    """Isolated in-memory SQLite database and test client."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    yield client, session

    app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)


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


def test_demo_accounts_login_and_profile(client_and_session, monkeypatch):
    client, session = client_and_session
    import backend.db.seed as seed_module

    test_engine = session.get_bind()
    test_session_local = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    monkeypatch.setattr(seed_module, "engine", test_engine)
    monkeypatch.setattr(seed_module, "SessionLocal", test_session_local)

    seed_module.seed_database()
    citizen = session.query(User).filter(User.email == "user@citizendemo.in").one()
    citizen.password_hash = hash_password("CustomDemoPassword@123")
    citizen.is_active = False
    citizen.role = UserRole.ADMIN.value
    session.commit()

    pickup_count = session.query(PickupRequest).count()
    seed_module.seed_database()
    session.expire_all()

    citizen = session.query(User).filter(User.email == "user@citizendemo.in").one()
    assert citizen.is_active is True
    assert citizen.role == UserRole.USER.value
    assert session.query(PickupRequest).count() == pickup_count
    custom_password_login = client.post(
        "/api/auth/login",
        json={
            "email_or_username": "user@citizendemo.in",
            "password": "CustomDemoPassword@123",
        },
    )
    assert custom_password_login.status_code == 200

    seed_module.seed_database(reset_demo_passwords=True)
    accounts = [
        ("user@citizendemo.in", "UserPassword@123", UserRole.USER.value, None),
        ("vendor@kspcb-demo.in", "VendorPassword@123", UserRole.VENDOR.value, VendorStatus.APPROVED.value),
        ("pending@peenya-demo.in", "VendorPassword@123", UserRole.VENDOR.value, VendorStatus.PENDING.value),
        ("admin@ecoscan.org", "AdminPassword@123", UserRole.ADMIN.value, None),
    ]

    for email, password, role, vendor_status in accounts:
        response = client.post(
            "/api/auth/login",
            json={"email_or_username": email, "password": password},
        )
        assert response.status_code == 200
        token_data = response.json()
        assert {
            "access_token",
            "token_type",
            "role",
            "user_id",
            "email",
            "username",
        } <= token_data.keys()
        assert token_data["role"] == role
        assert token_data["email"] == email
        assert token_data["token_type"] == "bearer"

        profile_response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        )
        assert profile_response.status_code == 200
        profile = profile_response.json()
        assert profile["id"] == token_data["user_id"]
        assert profile["email"] == email
        assert profile["role"] == role
        if vendor_status:
            assert profile["vendor_profile"]["approval_status"] == vendor_status

    custom_password_login = client.post(
        "/api/auth/login",
        json={
            "email_or_username": "user@citizendemo.in",
            "password": "CustomDemoPassword@123",
        },
    )
    assert custom_password_login.status_code == 401


def test_demo_password_reset_is_development_only(monkeypatch):
    import backend.db.seed as seed_module

    monkeypatch.setattr(seed_module, "ENVIRONMENT", "production")
    with pytest.raises(RuntimeError, match="only in development"):
        seed_module.seed_database(reset_demo_passwords=True)


def test_inactive_account_cannot_login(client_and_session):
    client, session = client_and_session
    user = User(
        email="inactive@example.in",
        username="inactive_user",
        password_hash=hash_password("InactivePass@123"),
        full_name="Inactive User",
        role=UserRole.USER.value,
        is_active=False,
    )
    session.add(user)
    session.commit()

    response = client.post(
        "/api/auth/login",
        json={"email_or_username": user.email, "password": "InactivePass@123"},
    )

    assert response.status_code == 403
    assert "inactive" in response.json()["detail"].lower()


def test_pickup_photo_rejects_oversized_upload(client_and_session):
    client, session = client_and_session
    user = User(
        email="photo-user@example.in",
        username="photo_user",
        password_hash=hash_password("PhotoPass@123"),
        full_name="Photo User",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add(user)
    session.commit()
    token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role}
    )
    oversized_file = {
        "file": (
            "oversized.jpg",
            b"x" * (MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1),
            "image/jpeg",
        )
    }

    response = client.post(
        "/api/pickups/upload-photo",
        headers={"Authorization": f"Bearer {token}"},
        files=oversized_file,
    )

    assert response.status_code == 413


def test_recycler_location_requires_coordinate_pairs_and_preserves_zero(client_and_session):
    client, _ = client_and_session

    assert client.get("/api/organizations/nearby?lat=12.9").status_code == 422
    assert client.get("/recyclers?user_lat=12.9").status_code == 422

    organizations = client.get("/api/organizations/nearby?lat=0&lon=0")
    assert organizations.status_code == 200
    assert organizations.json()["reference_coordinates"] == {
        "lat": 0.0,
        "lon": 0.0,
        "is_default": False,
    }

    recyclers = client.get("/recyclers?user_lat=0&user_lon=0")
    assert recyclers.status_code == 200
    assert recyclers.json()["user_coordinates"] == {
        "lat": 0.0,
        "lon": 0.0,
        "is_default": False,
    }


def test_vendor_signup_and_pending_status(client_and_session):
    client, session = client_and_session

    vendor_payload = {
        "email": "contact@greenewaste.in",
        "username": "green_ewaste",
        "password": "VendorSecret@123",
        "full_name": "Suresh Babu",
        "phone": "+91 80 2839 9999",
        "company_name": "Green E-Waste Recyclers Pvt Ltd",
        "auth_number": "KSPCB/EW/DEMO/2026/099",
        "issuing_authority": "KSPCB",
        "service_area_pin": "560058",
        "service_radius_km": 20.0,
        "accepted_categories": ["battery", "mobile_phone", "pcb"],
    }

    res = client.post("/api/auth/signup/vendor", json=vendor_payload)
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "vendor"
    assert data["vendor_status"] == "pending"

    # Duplicate auth_number rejected
    dup_vendor = {**vendor_payload, "email": "other@green.in", "username": "green2"}
    dup_res = client.post("/api/auth/signup/vendor", json=dup_vendor)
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
