import base64, os, time
import pytest
from app.services.mfa_crypto import decrypt_totp_secret, encrypt_totp_secret, generate_recovery_codes, generate_totp_secret, hash_recovery_code, verify_recovery_code, verify_totp, _totp

@pytest.fixture(autouse=True)
def encryption_key(monkeypatch):
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())

def test_totp_secret_is_random_and_encrypted_at_rest():
    secret = generate_totp_secret()
    encrypted = encrypt_totp_secret(secret)
    assert encrypted.startswith("v1.") and secret not in encrypted
    assert decrypt_totp_secret(encrypted) == secret

def test_totp_matches_rfc6238_sha1_test_vector():
    assert _totp("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 1) == "287082"

def test_totp_verification_accepts_current_window_and_rejects_invalid():
    secret = generate_totp_secret()
    now = int(time.time())
    code = _totp(secret, now // 30)
    assert verify_totp(secret, code, at_time=now)
    assert not verify_totp(secret, "abcdef", at_time=now)
    assert not verify_totp(secret, "12345", at_time=now)

def test_recovery_codes_are_one_way_verifiable_and_distinct():
    codes = generate_recovery_codes()
    assert len(codes) == len(set(codes)) == 10
    encoded = hash_recovery_code(codes[0])
    assert codes[0] not in encoded
    assert verify_recovery_code(codes[0], encoded)
    assert not verify_recovery_code(codes[1], encoded)

def test_recovery_code_count_is_bounded():
    with pytest.raises(ValueError): generate_recovery_codes(21)

def test_encrypted_secret_requires_correct_key(monkeypatch):
    encrypted = encrypt_totp_secret(generate_totp_secret())
    monkeypatch.setenv("MFA_ENCRYPTION_KEY", base64.urlsafe_b64encode(os.urandom(32)).decode())
    with pytest.raises(Exception): decrypt_totp_secret(encrypted)
