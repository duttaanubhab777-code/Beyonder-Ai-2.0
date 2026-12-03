"""Delivers OTP codes.

Order of delivery:
  1. Email Sender OTP (Zero-Proxy Masked Send-Only mode, default) — signs & masks
     the OTP locally using stdlib HMAC-SHA256 (0 outbound calls; works on
     PythonAnywhere Free, InfinityFree, and every host). The browser relays the
     masked ticket directly to Email Sender (OTP stays hidden from DevTools).
  2. Email Sender OTP (Standard Server-to-Server mode, optional for VPS/Render).
  3. Gmail SMTP — used as a backup if Email Sender is not configured.

Beyonder generates and verifies the code itself in SQLite; Email Sender only delivers it.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import smtplib
import time
from email.message import EmailMessage

from beyonder.settings import get_settings

log = logging.getLogger(__name__)

_PURPOSES = {
    "signup": {
        "subject": "Your Beyonder AI verification code",
        "intro": "Welcome to Beyonder AI! Use the code below to verify your email and finish creating your account.",
        "es_purpose": "register",
    },
    "reset": {
        "subject": "Reset your Beyonder AI password",
        "intro": "We received a request to reset your Beyonder AI password. Use the code below to continue.",
        "es_purpose": "forgot_password",
    },
}


def build_zero_proxy_delivery(to_email: str, otp: str, purpose: str = "signup") -> dict:
    """Create a short-lived HMAC-signed, XOR-masked Send-Only ticket (0 outbound calls)."""
    s = get_settings()
    info = _PURPOSES.get(purpose, _PURPOSES["signup"])
    clean_email = str(to_email or "").strip().lower()
    es_purpose = info["es_purpose"]
    channel = s.EMAIL_SENDER_OTP_CHANNEL or "auto"
    key = s.EMAIL_SENDER_OTP_KEY.encode("utf-8")

    exp = int(time.time()) + 180  # valid 3 minutes
    nonce = secrets.token_hex(16)

    # Encrypt-then-MAC: XOR OTP with fresh HMAC-SHA256 keystream so DevTools cannot read it
    keystream = hmac.new(key, f"mask:{nonce}:{clean_email}:{exp}".encode("utf-8"), hashlib.sha256).digest()
    otp_bytes = str(otp).encode("utf-8")
    masked_otp = bytes(b ^ keystream[i] for i, b in enumerate(otp_bytes)).hex()

    sig = hmac.new(
        key,
        f"sendonly:{clean_email}:{es_purpose}:{channel}:{masked_otp}:{nonce}:{exp}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return {
        "endpoint": f"{s.EMAIL_SENDER_OTP_BASE}/send",
        "ticket": {
            "domain": s.EMAIL_SENDER_OTP_DOMAIN,
            "email": clean_email,
            "purpose": es_purpose,
            "channel": channel,
            "maskedOtp": masked_otp,
            "nonce": nonce,
            "exp": exp,
            "sig": sig,
            "expiresInMinutes": max(2, min(15, s.OTP_EXPIRY_SECONDS // 60)),
        },
    }


def _send_via_email_sender_standard(to_email: str, otp: str, purpose: str) -> None:
    import requests  # lazy import — not needed in zero_proxy mode

    s = get_settings()
    info = _PURPOSES.get(purpose, _PURPOSES["signup"])
    res = requests.post(
        f"{s.EMAIL_SENDER_OTP_BASE}/send",
        headers={"x-api-key": s.EMAIL_SENDER_OTP_KEY, "Content-Type": "application/json"},
        json={
            "email": to_email,
            "otp": str(otp),
            "purpose": info["es_purpose"],
            "channel": s.EMAIL_SENDER_OTP_CHANNEL,
            "expiresInMinutes": max(2, min(15, s.OTP_EXPIRY_SECONDS // 60)),
        },
        timeout=s.EMAIL_SENDER_OTP_TIMEOUT,
    )
    try:
        data = res.json()
    except ValueError:
        data = {}
    if res.status_code != 200 or not data.get("success", False):
        raise RuntimeError(
            f"Email Sender returned {res.status_code}: {data.get('message') or res.text[:200]}"
        )


def _send_via_gmail(to_email: str, otp: str, purpose: str) -> None:
    s = get_settings()
    info = _PURPOSES.get(purpose, _PURPOSES["signup"])
    minutes = max(1, s.OTP_EXPIRY_SECONDS // 60)

    body = (
        f"{info['intro']}\n\n"
        f"        Your code:  {otp}\n\n"
        f"- This code expires in {minutes} minutes.\n"
        f"- Never share this code with anyone. Beyonder AI will never ask for it.\n"
        f"- If you did not request this, you can safely ignore this email.\n\n"
        f"Best regards,\nThe Beyonder AI Team\n\n"
        f"--------------------------------------------------\n"
        f"Created & developed by Anubhab Dutta & Arnab Adhikari\n"
    )

    msg = EmailMessage()
    msg["Subject"] = info["subject"]
    msg["From"] = f"Beyonder AI <{s.GMAIL_ADDRESS}>"
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(s.GMAIL_ADDRESS, s.GMAIL_APP_PASSWORD.replace(" ", ""))
        server.send_message(msg)


def send_otp_email(to_email: str, otp: str, purpose: str = "signup") -> dict:
    """Deliver OTP or return a Zero-Proxy signed delivery ticket for browser relay."""
    s = get_settings()
    if not s.mail_enabled:
        raise RuntimeError(
            "OTP delivery is not configured (EMAIL_SENDER_OTP_KEY or GMAIL_ADDRESS / GMAIL_APP_PASSWORD)."
        )

    if s.email_sender_enabled:
        if s.EMAIL_SENDER_OTP_TRANSPORT == "zero_proxy":
            return {"delivery": build_zero_proxy_delivery(to_email, otp, purpose)}
        try:
            _send_via_email_sender_standard(to_email, otp, purpose)
            return {}
        except Exception as exc:
            log.warning("Email Sender standard OTP failed: %s", exc)
            if not s.gmail_enabled:
                raise

    _send_via_gmail(to_email, otp, purpose)
    return {}
