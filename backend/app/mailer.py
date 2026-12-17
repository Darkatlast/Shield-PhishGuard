import smtplib
from email.message import EmailMessage

from .config import settings


def send_email(to: str, sender_name: str, sender_email: str, subject: str, html: str):
    msg = EmailMessage()
    msg["From"] = f"{sender_name} <{sender_email}>"
    msg["To"] = to
    msg["Subject"] = subject
    # Lets the organisation's mail gateway allow-list / identify simulation traffic.
    msg["X-PhishGuard-Simulation"] = "true"
    msg.set_content("This message requires an HTML-capable email client.")
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as s:
        if settings.smtp_starttls:
            s.starttls()
        if settings.smtp_user:
            s.login(settings.smtp_user, settings.smtp_password)
        s.send_message(msg)
