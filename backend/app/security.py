import hmac
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import AuditLog

bearer = HTTPBearer(auto_error=False)


def check_credentials(username: str, password: str) -> bool:
    ok_u = hmac.compare_digest(username.encode(), settings.admin_username.encode())
    ok_p = hmac.compare_digest(password.encode(), settings.admin_password.encode())
    return ok_u and ok_p


def make_token(username: str) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.token_hours)
    return jwt.encode({"sub": username, "exp": exp}, settings.secret_key, algorithm="HS256")


def current_admin(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if not cred:
        raise HTTPException(401, "Not authenticated")
    try:
        return jwt.decode(cred.credentials, settings.secret_key, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")


def audit(db: Session, actor: str, action: str, detail: str = ""):
    db.add(AuditLog(actor=actor, action=action, detail=detail))
    db.commit()


def domain_allowed(email: str) -> bool:
    """Safeguard: only emails on explicitly allowed organisation domains may be targeted."""
    return email.rsplit("@", 1)[-1].lower() in settings.allowed_domains
