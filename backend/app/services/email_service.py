"""
HTTP-based transactional email service (Resend API).
Render free web services block outbound SMTP ports (25, 465, 587),
so transactional emails must use HTTPS APIs.
"""
import logging
import httpx

from app.core.config import settings

logger = logging.getLogger("levelup.email")


async def send_verification_email(recipient_email: str, user_name: str, token: str) -> bool:
    """Send verification email via Resend HTTP API, falling back to structured logs in local dev."""
    base_url = settings.FRONTEND_URL.rstrip("/")
    verify_url = f"{base_url}/verify-email?token={token}"

    if not settings.RESEND_API_KEY:
        logger.info("Email verification link generated (RESEND_API_KEY not set): %s -> %s", recipient_email, verify_url)
        return False

    html_body = (
        f"<div style='font-family:sans-serif;max-width:520px;margin:auto;padding:24px;background:#0B0F19;color:#E2E8F0;border-radius:12px'>"
        f"<h2 style='color:#22D3EE;margin-top:0'>Welcome to LevelUP, {user_name}</h2>"
        f"<p>Verify your email address to complete your Hunter Awakening and secure your account.</p>"
        f"<p style='margin:24px 0'><a href='{verify_url}' style='background:#06B6D4;color:#070B14;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold'>Verify Email Address</a></p>"
        f"<p style='font-size:12px;color:#94A3B8'>If the button doesn't work, open: {verify_url}</p>"
        f"</div>"
    )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.EMAIL_FROM,
                    "to": [recipient_email],
                    "subject": "Verify your LevelUP account",
                    "html": html_body,
                },
            )
            if resp.status_code in (200, 201, 202):
                logger.info("Verification email sent via Resend to %s", recipient_email)
                return True
            logger.warning("Resend API returned %s: %s", resp.status_code, resp.text)
            return False
    except Exception as exc:
        logger.warning("Failed to send verification email via Resend: %s", exc)
        return False
