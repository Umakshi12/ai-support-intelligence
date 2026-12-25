# Multi-factor authentication engineering notes

## Delivered in this phase

- RFC 6238 TOTP secret generation and verification (30-second period, six digits, ±1 time-step tolerance).
- AES-256-GCM encryption of TOTP secrets at rest using a dedicated MFA_ENCRYPTION_KEY. It must be a base64url-encoded 32-byte random key stored in a deployment secret manager, separately from AUTH_SECRET_KEY.
- One-time recovery-code generation and PBKDF2-SHA256 hashing (310,000 iterations); plaintext codes are intended to be shown once at enrollment and never persisted.
- Unit tests for encryption/decryption, wrong-key failure, TOTP verification and recovery-code hashing.

## Critical integration work still required

This is a cryptographic foundation, not an enabled MFA feature. Login remains password-only until the following are implemented and tested together:

1. Pending enrollment state with expiry, confirmation before activation, and safe rotation.
2. Database fields/table for encrypted TOTP secret, enabled state, recovery-code hashes, consumed-at state, and replay prevention (last accepted TOTP time-step).
3. A short-lived, purpose-bound MFA challenge token that cannot access application APIs; login must not return a normal access token before TOTP or a single-use recovery code succeeds.
4. Atomic consume-once recovery-code handling, account/session revocation on MFA changes, and authenticated disable/recovery flows.
5. Redis-backed rate limits for enrollment, challenge, verification and recovery endpoints.
6. Same-origin BFF and login/settings UI flows, plus browser E2E coverage.
7. PostgreSQL migration/RLS validation and a complete rollback/recovery drill.

## Configuration

Generate a dedicated key with:

    python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"

Set it as MFA_ENCRYPTION_KEY in the secret manager. Do not commit it, put it in .env.example, log it, or send it in chat. Back up the key separately from database backups; losing it makes enrolled TOTP secrets unrecoverable.

## Safety status

MFA is not advertised as active, and no existing account is required to enroll. Do not claim the product has MFA until login challenge enforcement and recovery-code consumption are complete and verified. Password login is unchanged in this foundation commit.
