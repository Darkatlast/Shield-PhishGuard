import csv
import io
import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import scoring
from ..config import settings
from ..db import get_db
from ..models import (Assignment, AuditLog, Campaign, Group, Result, Target, Template, TrainingModule)
from ..security import audit, check_credentials, current_admin, domain_allowed, make_token
from ..sender import send_campaign

public = APIRouter(prefix="/api")
router = APIRouter(prefix="/api", dependencies=[Depends(current_admin)])
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Login(BaseModel):
    username: str
    password: str


@public.post("/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    if not check_credentials(body.username, body.password):
        audit(db, body.username[:100], "login_failed")
        raise HTTPException(401, "Invalid credentials")
    audit(db, body.username, "login")
    return {"token": make_token(body.username)}


# ---------- Templates ----------
class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sender_name: str
    sender_email: str
    subject: str
    body_html: str
    landing_form: bool = False


def _tpl(t): return {c: getattr(t, c) for c in ("id", "name", "sender_name", "sender_email", "subject", "body_html", "landing_form")}


@router.get("/templates")
def list_templates(db: Session = Depends(get_db)):
    return [_tpl(t) for t in db.query(Template).order_by(Template.id)]


@router.post("/templates", status_code=201)
def create_template(body: TemplateIn, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    if db.query(Template).filter_by(name=body.name).first():
        raise HTTPException(409, "Template name already exists")
    t = Template(**body.model_dump())
    db.add(t); db.commit()
    audit(db, who, "template_created", t.name)
    return _tpl(t)


@router.put("/templates/{tid}")
def update_template(tid: int, body: TemplateIn, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    t = db.get(Template, tid) or _404()
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    db.commit(); audit(db, who, "template_updated", t.name)
    return _tpl(t)


@router.delete("/templates/{tid}", status_code=204)
def delete_template(tid: int, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    t = db.get(Template, tid) or _404()
    if db.query(Campaign).filter_by(template_id=tid).first():
        raise HTTPException(409, "Template is used by a campaign")
    db.delete(t); db.commit(); audit(db, who, "template_deleted", t.name)


def _404(): raise HTTPException(404, "Not found")


# ---------- Targets & groups ----------
def _target(t): return {"id": t.id, "email": t.email, "first_name": t.first_name, "last_name": t.last_name, "department": t.department}


@router.get("/targets")
def list_targets(db: Session = Depends(get_db)):
    return [_target(t) for t in db.query(Target).order_by(Target.email)]


@router.delete("/targets/{tid}", status_code=204)
def delete_target(tid: int, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    t = db.get(Target, tid) or _404()
    db.delete(t); db.commit(); audit(db, who, "target_deleted", t.email)


@router.get("/groups")
def list_groups(db: Session = Depends(get_db)):
    return [{"id": g.id, "name": g.name, "size": len(g.targets)} for g in db.query(Group).order_by(Group.name)]


@router.post("/groups/import", status_code=201)
async def import_group(name: str, file: UploadFile, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    """CSV columns: email,first_name,last_name,department. Emails outside ALLOWED_TARGET_DOMAINS are rejected."""
    if not settings.allowed_domains:
        raise HTTPException(400, "ALLOWED_TARGET_DOMAINS is not configured; refusing to import targets")
    raw = (await file.read()).decode("utf-8-sig", errors="replace")
    group = db.query(Group).filter_by(name=name).first() or Group(name=name)
    added, rejected = 0, []
    for row in csv.DictReader(io.StringIO(raw)):
        email = (row.get("email") or "").strip().lower()
        if not EMAIL_RE.match(email):
            rejected.append({"email": email, "reason": "invalid email"}); continue
        if not domain_allowed(email):
            rejected.append({"email": email, "reason": "domain not in allow-list"}); continue
        t = db.query(Target).filter_by(email=email).first()
        if not t:
            t = Target(email=email); db.add(t)
        t.first_name = (row.get("first_name") or "").strip()
        t.last_name = (row.get("last_name") or "").strip()
        t.department = (row.get("department") or "").strip()
        if t not in group.targets:
            group.targets.append(t); added += 1
    db.add(group); db.commit()
    audit(db, who, "group_imported", f"{name}: {added} added, {len(rejected)} rejected")
    return {"group_id": group.id, "added": added, "rejected": rejected}


@router.delete("/groups/{gid}", status_code=204)
def delete_group(gid: int, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    g = db.get(Group, gid) or _404()
    if db.query(Campaign).filter_by(group_id=gid).first():
        raise HTTPException(409, "Group is used by a campaign")
    db.delete(g); db.commit(); audit(db, who, "group_deleted", g.name)


# ---------- Training ----------
class ModuleIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content_html: str


@router.get("/training")
def list_modules(db: Session = Depends(get_db)):
    return [{"id": m.id, "title": m.title, "content_html": m.content_html} for m in db.query(TrainingModule)]


@router.post("/training", status_code=201)
def create_module(body: ModuleIn, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    m = TrainingModule(**body.model_dump()); db.add(m); db.commit()
    audit(db, who, "module_created", m.title)
    return {"id": m.id, "title": m.title, "content_html": m.content_html}


@router.get("/training/assignments")
def assignments(db: Session = Depends(get_db)):
    return [{"id": a.id, "email": db.get(Target, a.target_id).email, "module": a.module.title,
             "assigned_at": a.assigned_at, "completed_at": a.completed_at}
            for a in db.query(Assignment).order_by(Assignment.id.desc())]


# ---------- Campaigns ----------
class CampaignIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    template_id: int
    group_id: int
    training_module_id: int | None = None


def _campaign(c: Campaign, detail=False):
    rs = c.results
    n = len(rs)
    d = {"id": c.id, "name": c.name, "status": c.status, "template": c.template.name, "group": c.group.name,
         "authorised": c.authorised, "authorised_by": c.authorised_by, "created_at": c.created_at,
         "launched_at": c.launched_at, "training_module_id": c.training_module_id,
         "stats": {"targets": n, "sent": sum(r.send_status == "sent" for r in rs),
                   "failed": sum(r.send_status == "failed" for r in rs),
                   "opened": sum(bool(r.opened_at) for r in rs), "clicked": sum(bool(r.clicked_at) for r in rs),
                   "submitted": sum(bool(r.submitted_at) for r in rs), "reported": sum(bool(r.reported_at) for r in rs)}}
    if detail:
        d["results"] = [{"email": r.target.email, "send_status": r.send_status, "send_error": r.send_error,
                         "opened_at": r.opened_at, "clicked_at": r.clicked_at, "submitted_at": r.submitted_at,
                         "reported_at": r.reported_at} for r in rs]
    return d


@router.get("/campaigns")
def list_campaigns(db: Session = Depends(get_db)):
    return [_campaign(c) for c in db.query(Campaign).order_by(Campaign.id.desc())]


@router.post("/campaigns", status_code=201)
def create_campaign(body: CampaignIn, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    if not db.get(Template, body.template_id) or not db.get(Group, body.group_id):
        raise HTTPException(400, "Unknown template or group")
    if body.training_module_id and not db.get(TrainingModule, body.training_module_id):
        raise HTTPException(400, "Unknown training module")
    c = Campaign(**body.model_dump()); db.add(c); db.commit()
    audit(db, who, "campaign_created", c.name)
    return _campaign(db.get(Campaign, c.id))


@router.get("/campaigns/{cid}")
def get_campaign(cid: int, db: Session = Depends(get_db)):
    return _campaign(db.get(Campaign, cid) or _404(), detail=True)


class Launch(BaseModel):
    authorised: bool


@router.post("/campaigns/{cid}/launch")
def launch(cid: int, body: Launch, bg: BackgroundTasks, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    c = db.get(Campaign, cid) or _404()
    if not body.authorised:
        raise HTTPException(400, "You must confirm you have written authorisation to run this simulation")
    if c.status != "draft":
        raise HTTPException(409, "Campaign already launched")
    if not settings.allowed_domains:
        raise HTTPException(400, "ALLOWED_TARGET_DOMAINS is not configured")
    bad = [t.email for t in c.group.targets if not domain_allowed(t.email)]
    if bad:
        raise HTTPException(400, f"Targets outside the allow-list: {', '.join(bad[:5])}")
    if not c.group.targets:
        raise HTTPException(400, "Group has no targets")
    for t in c.group.targets:
        db.add(Result(campaign_id=c.id, target_id=t.id, token=secrets.token_urlsafe(18)))
    c.authorised, c.authorised_by, c.status = True, who, "sending"
    c.launched_at = datetime.now(timezone.utc)
    db.commit()
    audit(db, who, "campaign_launched", f"{c.name} -> {len(c.group.targets)} targets")
    bg.add_task(send_campaign, c.id)
    return {"status": "sending", "targets": len(c.group.targets)}


@router.delete("/campaigns/{cid}", status_code=204)
def delete_campaign(cid: int, db: Session = Depends(get_db), who: str = Depends(current_admin)):
    c = db.get(Campaign, cid) or _404()
    db.delete(c); db.commit(); audit(db, who, "campaign_deleted", c.name)


# ---------- Dashboard / audit ----------
@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    camps = db.query(Campaign).all()
    rs = [r for c in camps for r in c.results]
    sent = sum(r.send_status == "sent" for r in rs) or 0
    pct = lambda n: round(100 * n / sent, 1) if sent else 0.0
    scores = scoring.target_scores(db)
    return {
        "campaigns": len(camps), "emails_sent": sent,
        "open_rate": pct(sum(bool(r.opened_at) for r in rs)),
        "click_rate": pct(sum(bool(r.clicked_at) for r in rs)),
        "submit_rate": pct(sum(bool(r.submitted_at) for r in rs)),
        "report_rate": pct(sum(bool(r.reported_at) for r in rs)),
        "training_assigned": db.query(Assignment).count(),
        "training_completed": db.query(Assignment).filter(Assignment.completed_at.isnot(None)).count(),
        "risk_scores": scores,
        "recent_campaigns": [_campaign(c) for c in sorted(camps, key=lambda c: -c.id)[:5]],
    }


@router.get("/audit")
def audit_log(db: Session = Depends(get_db)):
    return [{"id": a.id, "actor": a.actor, "action": a.action, "detail": a.detail, "created_at": a.created_at}
            for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(200)]
