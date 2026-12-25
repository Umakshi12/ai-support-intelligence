import base64, os, uuid, time
from app.services.mfa_crypto import _totp


def _account(client):
    email = f"mfa-{uuid.uuid4().hex}@example.com"
    password = "strong-test-password-123"
    created = client.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value",
        "tenant_id": "mfa-tenant-" + uuid.uuid4().hex,
        "email": email, "password": password, "role": "admin",
    })
    assert created.status_code == 201, created.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return email, password, {"Authorization": "Bearer " + login.json()["access_token"]}


def _code(secret):
    return _totp(secret, int(time.time()) // 30)


def test_mfa_enrollment_login_challenge_and_replay_protection(client, monkeypatch):
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    email, password, headers = _account(client)
    enrollment = client.post("/api/v1/auth/mfa/enroll", headers=headers)
    assert enrollment.status_code == 200, enrollment.text
    secret = enrollment.json()["secret"]
    assert enrollment.json()["otpauth_uri"].startswith("otpauth://totp/")
    confirmed = client.post("/api/v1/auth/mfa/enroll/confirm", headers=headers, json={"code": _code(secret)})
    assert confirmed.status_code == 200, confirmed.text
    recovery = confirmed.json()["recovery_codes"]
    assert len(recovery) == 10

    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    challenge = login.json()["challenge_token"]
    assert login.json()["requires_mfa"] is True
    assert "access_token" not in login.json()
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + challenge}).status_code == 401

    verified = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": challenge, "code": _totp(secret, int(time.time()) // 30 + 1)})
    assert verified.status_code == 200, verified.text
    access = verified.json()["access_token"]
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + access}).status_code == 200
    replay = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": challenge, "code": _code(secret)})
    assert replay.status_code == 401


def test_recovery_code_is_consumed_once_and_disabling_revokes_sessions(client, monkeypatch):
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    email, password, headers = _account(client)
    enrollment = client.post("/api/v1/auth/mfa/enroll", headers=headers)
    secret = enrollment.json()["secret"]
    confirmed = client.post("/api/v1/auth/mfa/enroll/confirm", headers=headers, json={"code": _code(secret)})
    assert confirmed.status_code == 200, confirmed.text
    recovery_code = confirmed.json()["recovery_codes"][0]

    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    first = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": login.json()["challenge_token"], "code": recovery_code})
    assert first.status_code == 200, first.text
    fresh = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    second = client.post("/api/v1/auth/mfa/verify", json={"challenge_token": fresh.json()["challenge_token"], "code": recovery_code})
    assert second.status_code == 401

    access = first.json()["access_token"]
    disable = client.post("/api/v1/auth/mfa/disable", headers={"Authorization": "Bearer " + access}, json={
        "current_password": password, "code": confirmed.json()["recovery_codes"][1],
    })
    assert disable.status_code == 200, disable.text
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + access}).status_code == 401
    password_login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert password_login.status_code == 200
    assert "access_token" in password_login.json()


def test_mfa_enrollment_requires_valid_authenticator_code(client, monkeypatch):
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    _, _, headers = _account(client)
    started = client.post("/api/v1/auth/mfa/enroll", headers=headers)
    assert started.status_code == 200
    invalid = client.post("/api/v1/auth/mfa/enroll/confirm", headers=headers, json={"code": "000000"})
    assert invalid.status_code == 400

import uuid

def test_password_reset_is_non_enumerating_one_time_and_revokes_sessions(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("PASSWORD_RESET_EXPOSE_TOKEN", "true")
    monkeypatch.setenv("PASSWORD_RESET_EMAIL_ENABLED", "false")
    email, password, headers = _account(client)

    known = client.post("/api/v1/auth/password/forgot", json={"email": email})
    unknown = client.post("/api/v1/auth/password/forgot", json={"email": "missing-" + uuid.uuid4().hex + "@example.com"})
    assert known.status_code == unknown.status_code == 202
    assert known.json()["message"] == unknown.json()["message"]
    token = known.json()["development_reset_token"]
    assert len(token) >= 40

    reset = client.post("/api/v1/auth/password/reset", json={
        "token": token, "new_password": "new-password-long-enough-2026",
    })
    assert reset.status_code == 200, reset.text
    assert reset.json()["sessions_revoked"] is True
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    reused = client.post("/api/v1/auth/password/reset", json={
        "token": token, "new_password": "another-password-long-enough-2026",
    })
    assert reused.status_code == 400
    old_login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    new_login = client.post("/api/v1/auth/login", json={"email": email, "password": "new-password-long-enough-2026"})
    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_password_reset_request_does_not_expose_token_by_default(client, monkeypatch):
    monkeypatch.setenv("PASSWORD_RESET_EXPOSE_TOKEN", "false")
    monkeypatch.setenv("PASSWORD_RESET_EMAIL_ENABLED", "false")
    email, _, _ = _account(client)
    response = client.post("/api/v1/auth/password/forgot", json={"email": email})
    assert response.status_code == 202
    assert "development_reset_token" not in response.json()


def test_password_reset_rejects_unknown_token(client):
    response = client.post("/api/v1/auth/password/reset", json={
        "token": "this-is-not-a-valid-reset-token",
        "new_password": "new-password-long-enough-2026",
    })
    assert response.status_code == 400
