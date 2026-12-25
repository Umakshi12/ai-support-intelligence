"""MFA primitives: encrypted TOTP secrets, RFC 6238 verification and recovery codes."""
import base64, hashlib, hmac, os, secrets, struct, time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def _key():
    raw = os.getenv("MFA_ENCRYPTION_KEY", "")
    try: key = base64.urlsafe_b64decode(raw.encode("ascii"))
    except Exception as exc: raise RuntimeError("MFA_ENCRYPTION_KEY must be base64url-encoded 32 bytes.") from exc
    if len(key) != 32: raise RuntimeError("MFA_ENCRYPTION_KEY must decode to exactly 32 bytes.")
    return key

def generate_totp_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")

def encrypt_totp_secret(secret):
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(_key()).encrypt(nonce, secret.encode("ascii"), b"ai-support-mfa:v1")
    return "v1." + base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")

def decrypt_totp_secret(encrypted):
    version, payload = encrypted.split(".", 1)
    if version != "v1": raise ValueError("Unsupported MFA secret format.")
    raw = base64.urlsafe_b64decode(payload.encode("ascii"))
    return AESGCM(_key()).decrypt(raw[:12], raw[12:], b"ai-support-mfa:v1").decode("ascii")

def _totp(secret, counter, digits=6):
    normalized = secret.upper()
    normalized += "=" * ((8 - len(normalized) % 8) % 8)
    key = base64.b32decode(normalized, casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(binary % (10 ** digits)).zfill(digits)

def verify_totp(secret, code, *, at_time=None, window=1):
    if not isinstance(code, str) or len(code) != 6 or not code.isdigit() or window < 0 or window > 2: return False
    counter = (int(time.time()) if at_time is None else at_time) // 30
    return any(hmac.compare_digest(_totp(secret, counter + drift), code) for drift in range(-window, window + 1))

def generate_recovery_codes(count=10):
    if count < 1 or count > 20: raise ValueError("Recovery code count must be between 1 and 20.")
    return [secrets.token_hex(5).upper() for _ in range(count)]

def hash_recovery_code(code):
    normalized = "".join(ch for ch in code.upper() if ch.isalnum())
    if len(normalized) != 10: raise ValueError("Invalid recovery code format.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", normalized.encode("ascii"), salt, 310_000)
    return "pbkdf2_sha256$310000$" + base64.urlsafe_b64encode(salt).decode("ascii") + "$" + base64.urlsafe_b64encode(digest).decode("ascii")

def verify_recovery_code(code, encoded):
    try:
        algorithm, iterations, salt_text, digest_text = encoded.split("$", 3)
        normalized = "".join(ch for ch in code.upper() if ch.isalnum())
        if algorithm != "pbkdf2_sha256" or int(iterations) != 310_000 or len(normalized) != 10: return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", normalized.encode("ascii"), salt, 310_000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError): return False
