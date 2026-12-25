# Multi-factor authentication implementation

## Implemented in code

- RFC 6238 TOTP enrollment and verification (six digits, 30-second period, ±1 time-step tolerance).
- AES-256-GCM encryption of pending and active TOTP secrets using a dedicated MFA_ENCRYPTION_KEY.
- Ten one-time recovery codes per enrollment; PBKDF2-SHA256 hashes are persisted, plaintext is returned only at confirmation.
- Five-minute purpose-bound MFA challenge tokens. They cannot be used as normal API bearer sessions.
- Password login for MFA-enabled users returns a challenge only; no application access token is issued until the second factor succeeds.
- TOTP time-step replay prevention and single-use challenge-token consumption, committed with recovery-code consumption.
- PostgreSQL row locking around challenge verification to serialize recovery-code consumption.
- Authenticated enrollment, confirmation, disable, session revocation, Redis-backed IP throttling for verification and enrollment confirmation.
- Next.js same-origin login BFF, MFA verification BFF, enrollment/disable BFF, and account-security UI.
- Backend integration tests cover enrollment, challenge-only login, blocked challenge-token API access, TOTP replay, one-time recovery codes and session revocation.

## Configuration

Generate a dedicated key:

    python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"

Set it as MFA_ENCRYPTION_KEY in the deployment secret manager before a user starts enrollment. It must decode to exactly 32 random bytes. Keep it separate from AUTH_SECRET_KEY, do not commit it or add it to .env.example, and back it up independently from database backups. Losing the key makes existing enrolled TOTP secrets unrecoverable.

## Migration

Apply Alembic revision 0010_user_mfa before deploying the new application code:

    cd backend
    alembic upgrade head

The migration adds MFA state to user_accounts. Review the generated SQL against the target PostgreSQL version and run the migration in staging first. Rollback removes MFA state and therefore must not be used after enrollment without an approved recovery plan.

## Important operational limitations

- The UI displays the TOTP setup key once during enrollment and displays recovery codes once after confirmation. Users must save recovery codes securely.
- Rate limits currently key on client IP through the shared rate-limit middleware. A separate per-account risk/attempt policy, alerting, and suspicious-login telemetry are still needed.
- MFA secret key rotation is not yet implemented. Plan a re-encryption migration before rotating the key.
- Browser E2E coverage for the full MFA journey and a live PostgreSQL migration/RLS drill remain release gates.
- Email-based password recovery is not implemented; this work does not send email.
- The encryption key must be configured before enrollment; existing accounts are not forced into MFA automatically.

## Safety status

MFA enrollment and enforcement are implemented in the backend and reviewer workspace. Do not enable this in a production environment until the current backend, frontend build, browser tests, migration and PostgreSQL checks pass on the same commit, and the deployment secret is provisioned. Customer-facing response sending remains disabled; human approval remains mandatory.
