def test_admin_can_invite_and_invitation_is_one_time(auth_context):
    client = auth_context["client"]
    headers = auth_context["headers"]
    invited = client.post(
        "/api/v1/users/invitations",
        headers=headers,
        json={"email": "new-agent@example.com", "role": "agent"},
    )
    assert invited.status_code == 201, invited.text
    invitation = invited.json()
    assert invitation["delivery_status"] == "not_sent"
    assert invitation["role"] == "agent"

    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation["invitation_token"],
            "password": "new-agent-password-long",
        },
    )
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["email"] == "new-agent@example.com"
    assert accepted.json()["role"] == "agent"

    reused = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation["invitation_token"],
            "password": "another-password-long",
        },
    )
    assert reused.status_code == 400


def test_member_listing_and_role_management_are_admin_only(auth_context):
    client = auth_context["client"]
    headers = auth_context["headers"]
    reviewer_email = f"reviewer-{auth_context['tenant_id']}@example.com"
    invitation = client.post(
        "/api/v1/users/invitations",
        headers=headers,
        json={"email": reviewer_email, "role": "agent"},
    )
    assert invitation.status_code == 201
    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation.json()["invitation_token"],
            "password": "reviewer-password-long",
        },
    )
    assert accepted.status_code == 201
    member_id = accepted.json()["id"]

    listing = client.get("/api/v1/users", headers=headers)
    assert listing.status_code == 200
    assert reviewer_email in {item["email"] for item in listing.json()}

    changed = client.patch(
        f"/api/v1/users/{member_id}/role",
        headers=headers,
        json={"role": "reviewer"},
    )
    assert changed.status_code == 200
    assert changed.json()["role"] == "reviewer"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": reviewer_email, "password": "reviewer-password-long"},
    )
    reviewer_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    forbidden = client.get("/api/v1/users", headers=reviewer_headers)
    assert forbidden.status_code == 403


def test_admin_cannot_remove_last_admin_or_deactivate_self(auth_context):
    client = auth_context["client"]
    headers = auth_context["headers"]
    me = client.get("/api/v1/auth/me", headers=headers).json()

    demote = client.patch(
        f"/api/v1/users/{me['id']}/role",
        headers=headers,
        json={"role": "reviewer"},
    )
    assert demote.status_code == 409

    deactivate = client.patch(
        f"/api/v1/users/{me['id']}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 409


def test_agent_cannot_create_invitation(auth_context):
    client = auth_context["client"]
    headers = auth_context["headers"]
    invitation = client.post(
        "/api/v1/users/invitations",
        headers=headers,
        json={"email": "agent@example.com", "role": "agent"},
    )
    assert invitation.status_code == 201
    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation.json()["invitation_token"],
            "password": "agent-password-long-enough",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "agent@example.com", "password": "agent-password-long-enough"},
    )
    agent_headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    denied = client.post(
        "/api/v1/users/invitations",
        headers=agent_headers,
        json={"email": "other@example.com", "role": "agent"},
    )
    assert denied.status_code == 403


def test_role_and_status_changes_revoke_existing_member_sessions(auth_context):
    client = auth_context["client"]
    admin_headers = auth_context["headers"]
    email = f"session-revoke-{auth_context['tenant_id']}@example.com"
    invitation = client.post(
        "/api/v1/users/invitations",
        headers=admin_headers,
        json={"email": email, "role": "agent"},
    )
    assert invitation.status_code == 201
    accepted = client.post(
        "/api/v1/users/invitations/accept",
        json={
            "invitation_token": invitation.json()["invitation_token"],
            "password": "member-password-long",
        },
    )
    assert accepted.status_code == 201
    member_id = accepted.json()["id"]

    first_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "member-password-long"},
    )
    first_headers = {"Authorization": "Bearer " + first_login.json()["access_token"]}
    assert client.get("/api/v1/auth/me", headers=first_headers).status_code == 200

    role_change = client.patch(
        f"/api/v1/users/{member_id}/role",
        headers=admin_headers,
        json={"role": "reviewer"},
    )
    assert role_change.status_code == 200
    assert client.get("/api/v1/auth/me", headers=first_headers).status_code == 401

    second_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "member-password-long"},
    )
    second_headers = {"Authorization": "Bearer " + second_login.json()["access_token"]}
    assert client.get("/api/v1/auth/me", headers=second_headers).status_code == 200

    deactivated = client.patch(
        f"/api/v1/users/{member_id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200
    assert client.get("/api/v1/auth/me", headers=second_headers).status_code == 401

    reactivated = client.patch(
        f"/api/v1/users/{member_id}/status",
        headers=admin_headers,
        json={"is_active": True},
    )
    assert reactivated.status_code == 200
    # Old sessions must stay revoked after reactivation, not become usable again.
    assert client.get("/api/v1/auth/me", headers=second_headers).status_code == 401

    fresh_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "member-password-long"},
    )
    fresh_headers = {"Authorization": "Bearer " + fresh_login.json()["access_token"]}
    assert client.get("/api/v1/auth/me", headers=fresh_headers).status_code == 200
