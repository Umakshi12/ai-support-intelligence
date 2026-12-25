# Password recovery

## Implemented

- Non-enumerating password-reset request endpoint. Existing, missing and inactive accounts receive the same HTTP status and public message.
- Cryptographically random reset token; only its SHA-256 hash is stored in PostgreSQL.
- Twenty-minute expiration and one-time consumption.
- New reset request invalidates older outstanding reset tokens for that user.
- Successful reset changes the password, increments auth_version to revoke all sessions, and consumes all outstanding reset tokens.
- MFA remains enabled after password reset; users must still complete the MFA challenge at next login.
- IP-based throttling on request and reset endpoints.
- Next.js same-origin BFF routes, forgot-password form and reset-password form.
- Backend tests cover non-enumerating response, one-time use, session revocation and login with the new password.

## Email delivery

Email delivery is deliberately disabled by default. No real email was sent or configured as part of this implementation.

To enable delivery in a deployment, an operator must explicitly set PASSWORD_RESET_EMAIL_ENABLED=true and configure SMTP_HOST, SMTP_PORT, EMAIL_FROM, and the optional SMTP_USERNAME/SMTP_PASSWORD credentials. STARTTLS is mandatory. Set FRONTEND_BASE_URL to the public application origin. Keep credentials in the deployment secret manager, never in source control.

When delivery is disabled, the backend still creates a token but does not send it. For local development only, PASSWORD_RESET_EXPOSE_TOKEN=true may return the token from the backend endpoint. The public Next.js BFF always strips this development-only field.

## Operations and security

- Never log reset tokens or complete reset URLs.
- Keep reset links out of analytics/referrer logs where possible; use HTTPS in deployed environments.
- Monitor SMTP delivery failures without logging recipient or token data.
- Configure an appropriate email sender/domain with SPF, DKIM and DMARC before production.
- Use a generic public response to avoid account enumeration.
- Password reset does not disable MFA or bypass the second factor.
- Apply Alembic revision 0011_password_reset before deploying this release.
