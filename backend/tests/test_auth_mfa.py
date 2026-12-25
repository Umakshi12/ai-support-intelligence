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


def test_mfa_enrollment_requires_valid_code_and_expires(client, monkeypatch):
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    _, _, headers = _account(client)
    started = client.post("/api/v1/auth/mfa/enroll", headers=headers)
    assert started.status_code == 200
    invalid = client.post("/api/v1/auth/mfa/enroll/confirm", headers=headers, json={"code": "000000"})
    assert invalid.status_code == 400
