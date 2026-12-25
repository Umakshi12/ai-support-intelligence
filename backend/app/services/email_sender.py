"""Explicitly opt-in SMTP delivery for password recovery links.

No outbound email is sent unless PASSWORD_RESET_EMAIL_ENABLED=true and SMTP
configuration is present. Tokens must never be logged.
"""
import os
import smtplib
from email.message import EmailMessage
from urllib.parse import quote


def send_password_reset_email(recipient: str, token: str) -> bool:
    enabled = os.getenv("PASSWORD_RESET_EMAIL_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    if not enabled:
        return False
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("EMAIL_FROM", "").strip()
    if not host or not sender:
        raise RuntimeError("SMTP_HOST and EMAIL_FROM are required when password reset email is enabled.")
    port = int(os.getenv("SMTP_PORT", "587"))
    frontend = os.getenv("FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")
    reset_url = frontend + "/reset-password?token=" + quote(token, safe="")
    message = EmailMessage()
    message["Subject"] = "Reset your AI Support Intelligence password"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "A password reset was requested for your account.\n\n"
        "Use this link within 20 minutes to set a new password:\n"
        + reset_url
        + "\n\nIf you did not request this, you can ignore this email."
    )
    username = os.getenv("SMTP_USERNAME", "")
    password = os.getenv("SMTP_PASSWORD", "")
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"}
    if username and not use_tls:
        raise RuntimeError("SMTP authentication requires STARTTLS.")
    with smtplib.SMTP(host, port, timeout=10) as client:
        client.ehlo()
        if use_tls:
            client.starttls()
            client.ehlo()
        if username:
            client.login(username, password)
        client.send_message(message)
    return True
