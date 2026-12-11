from backend.auth.security import create_access_token, hash_password
from backend.db.models import (
    Notification,
    User,
    UserRole,
    VendorProfile,
    VendorStatus,
)


def _token_for(user):
    return create_access_token(data={
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
    })


def test_notification_access_is_user_scoped(client_and_session):
    client, session = client_and_session
    first_user = User(
        email="first-notifications@example.in",
        username="first_notifications",
        password_hash=hash_password("FirstPass@123"),
        full_name="First User",
        role=UserRole.USER.value,
        is_active=True,
    )
    second_user = User(
        email="second-notifications@example.in",
        username="second_notifications",
        password_hash=hash_password("SecondPass@123"),
        full_name="Second User",
        role=UserRole.USER.value,
        is_active=True,
    )
    session.add_all([first_user, second_user])
    session.flush()
    own_notification = Notification(
        user_id=first_user.id,
        title="Own",
        message="Own notification",
    )
    other_notification = Notification(
        user_id=second_user.id,
        title="Other",
        message="Other notification",
    )
    session.add_all([own_notification, other_notification])
    session.commit()

    headers = {"Authorization": f"Bearer {_token_for(first_user)}"}
    listed = client.get("/api/notifications", headers=headers)
    assert listed.status_code == 200
    titles = [item["title"] for item in listed.json()["notifications"]]
    assert titles == ["Own"]
    assert listed.json()["unread_count"] == 1

    forbidden = client.patch(
        f"/api/notifications/{other_notification.id}/read",
        headers=headers,
    )
    assert forbidden.status_code == 403

    marked = client.patch(
        f"/api/notifications/{own_notification.id}/read",
        headers=headers,
    )
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True
    other = (
        session.query(Notification)
        .filter_by(id=other_notification.id)
        .one()
    )
    assert other.is_read is False


def test_org_verification_creates_notification(
    client_and_session,
):
    client, session = client_and_session
    admin = User(
        email="notification-admin@example.in",
        username="notification_admin",
        password_hash=hash_password("AdminPass@123"),
        full_name="Notification Admin",
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    organization_user = User(
        email="notification-org@example.in",
        username="notification_org",
        password_hash=hash_password("OrgPass@123"),
        full_name="Organization Owner",
        role=UserRole.VENDOR.value,
        is_active=True,
    )
    session.add_all([admin, organization_user])
    session.flush()
    profile = VendorProfile(
        user_id=organization_user.id,
        company_name="Notification Test Organization",
        auth_number="TEST-NOTIFICATION-001",
        service_area_pin="560058",
        approval_status=VendorStatus.PENDING.value,
    )
    session.add(profile)
    session.commit()

    response = client.patch(
        f"/api/admin/organizations/{profile.id}/verification",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {_token_for(admin)}"},
    )

    assert response.status_code == 200
    notification = (
        session.query(Notification)
        .filter_by(user_id=organization_user.id)
        .one()
    )
    assert notification.title == "Organization Verified & Approved"
    assert notification.is_read is False
    org_notifications = client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {_token_for(organization_user)}"},
    )
    assert org_notifications.status_code == 200
    assert len(org_notifications.json()["notifications"]) == 1
