ADMIN_EMAILS = [
    "your-admin-email@gmail.com",
]

SECRET_KEY = "PUT-A-LONG-RANDOM-STRING-HERE"
KILL_SWITCH_PASSWORD = ""

# --- OTP delivery: Email Sender (Zero-Proxy Masked Send-Only mode) ---
# Works on PythonAnywhere Free & all hosts with ZERO outbound server requests!
# Get the key from Email Sender -> OTP Studio -> Code & Playground -> Copy .env
EMAIL_SENDER_OTP_KEY = "es_otp_xxxxxxxxxxxxxxxxxxxxxxxx"
EMAIL_SENDER_OTP_DOMAIN = "anubhabdutta.pythonanywhere.com"  # Must match your OTP App domain (no https://)
EMAIL_SENDER_OTP_BASE = "https://email-sender-vercel-otp.vercel.app/api/v1/otp"
EMAIL_SENDER_OTP_CHANNEL = "auto"        # "auto" = Sync DM first, Co-Branded Gmail fallback
EMAIL_SENDER_OTP_TRANSPORT = "zero_proxy"  # "zero_proxy" (recommended) or "standard" (VPS/Render only)
EMAIL_SENDER_OTP_TIMEOUT = 15            # seconds (used only in "standard" mode)

# --- Gmail SMTP (optional backup; used if EMAIL_SENDER_OTP_KEY is empty) ---
GMAIL_ADDRESS = ""
GMAIL_APP_PASSWORD = ""

OTP_EXPIRY_SECONDS = 600
OTP_RESEND_COOLDOWN_SECONDS = 60

ALLOWED_ORIGINS = [
    "https://duttaanubhab777-code.github.io",
]

VAPID_PUBLIC_KEY = ""
VAPID_PRIVATE_KEY = ""
VAPID_CLAIM_EMAIL = "mailto:your-admin-email@gmail.com"

WEBHOOK_SECRET = ""
PYTHONANYWHERE_WSGI_FILE = "/var/www/anubhabdutta_pythonanywhere_com_wsgi.py"
