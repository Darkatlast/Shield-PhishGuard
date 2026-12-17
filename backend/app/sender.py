import time
from datetime import datetime, timezone

from . import mailer
from .config import settings
from .db import SessionLocal
from .models import Campaign, Result


def render(body: str, r: Result) -> str:
    url = f"{settings.public_base_url}/t/click/{r.token}"
    pixel = f'<img src="{settings.public_base_url}/t/open/{r.token}.gif" width="1" height="1" alt="">'
    for k, v in {"FirstName": r.target.first_name, "LastName": r.target.last_name,
                 "Email": r.target.email, "URL": url, "Tracker": pixel}.items():
        body = body.replace("{{" + k + "}}", v)
    return body if "open/" in body else body + pixel


def send_campaign(campaign_id: int):
    db = SessionLocal()
    try:
        c = db.get(Campaign, campaign_id)
        for r in list(c.results):
            if r.send_status == "sent":
                continue
            try:
                mailer.send_email(r.target.email, c.template.sender_name, c.template.sender_email,
                                  c.template.subject, render(c.template.body_html, r))
                r.send_status, r.sent_at = "sent", datetime.now(timezone.utc)
            except Exception as e:  # keep going; record the failure per recipient
                r.send_status, r.send_error = "failed", str(e)[:250]
            db.commit()
            time.sleep(settings.send_delay_seconds)
        c.status = "sent"
        db.commit()
    finally:
        db.close()
