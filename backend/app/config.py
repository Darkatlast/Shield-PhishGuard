import os


def _list(name: str) -> list[str]:
    return [x.strip().lower() for x in os.environ.get(name, "").split(",") if x.strip()]


class Settings:
    database_url = os.environ.get("DATABASE_URL", "sqlite:///./phishguard.db")
    secret_key = os.environ.get("SECRET_KEY", "change-me-in-production")
    admin_username = os.environ.get("ADMIN_USERNAME", "admin")
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin")
    public_base_url = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8080").rstrip("/")
    smtp_host = os.environ.get("SMTP_HOST", "localhost")
    smtp_port = int(os.environ.get("SMTP_PORT", "1025"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    smtp_starttls = os.environ.get("SMTP_STARTTLS", "false").lower() == "true"
    # Safeguard: only these email domains may be imported or emailed. Empty = refuse everything.
    allowed_domains = _list("ALLOWED_TARGET_DOMAINS")
    send_delay_seconds = float(os.environ.get("SEND_DELAY_SECONDS", "0.2"))
    token_hours = int(os.environ.get("TOKEN_HOURS", "12"))


settings = Settings()
