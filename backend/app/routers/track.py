"""Public, employee-facing endpoints. Server-rendered HTML, no JS needed.

Privacy safeguard: the fake sign-in form never stores what was typed; only the fact that a submission happened.
"""
import base64
from datetime import datetime, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Assignment, Event, Result, TrainingModule

router = APIRouter()
PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")

PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>body{{font-family:system-ui,sans-serif;background:#f6f7f9;margin:0}}
main{{max-width:640px;margin:48px auto;background:#fff;padding:32px;border-radius:12px;box-shadow:0 2px 12px #0001}}
h1{{margin-top:0;color:#b42318}}button,a.btn{{background:#b42318;color:#fff;border:0;padding:10px 18px;border-radius:8px;
font-size:1rem;text-decoration:none;display:inline-block;cursor:pointer}}input{{display:block;width:100%;padding:10px;margin:8px 0;
box-sizing:border-box}}</style></head><body><main>{body}</main></body></html>"""


def page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(PAGE.format(title=escape(title), body=body))


def _result(db: Session, token: str) -> Result:
    r = db.query(Result).filter_by(token=token).first()
    if not r:
        raise HTTPException(404, "Not found")
    return r


def _log(db: Session, r: Result, kind: str, req: Request):
    db.add(Event(result_id=r.id, kind=kind, ip=(req.client.host if req.client else "")[:64],
                 user_agent=req.headers.get("user-agent", "")[:255]))


def _now(): return datetime.now(timezone.utc)


def _assign_training(db: Session, r: Result):
    if db.query(Assignment).filter_by(result_id=r.id).first():
        return
    mid = r.campaign.training_module_id
    m = db.get(TrainingModule, mid) if mid else db.query(TrainingModule).first()
    if m:
        db.add(Assignment(target_id=r.target_id, module_id=m.id, result_id=r.id))


@router.get("/t/open/{token}.gif")
def opened(token: str, request: Request, db: Session = Depends(get_db)):
    r = _result(db, token)
    r.opened_at = r.opened_at or _now()
    _log(db, r, "open", request); db.commit()
    return Response(PIXEL, media_type="image/gif", headers={"Cache-Control": "no-store"})


def _awareness(token: str, submitted: bool) -> HTMLResponse:
    what = "entered details on" if submitted else "clicked a link in"
    return page("This was a phishing simulation", f"""<h1>This was a phishing simulation</h1>
<p>You {what} a simulated phishing email sent by your organisation's security team. <b>No harm was done</b>
and nothing you typed was recorded.</p><p>Real attackers use messages just like this one. A short training
module will show you how to spot them.</p><p><a class="btn" href="/learn/{escape(token)}">Start training</a></p>""")


@router.get("/t/click/{token}")
def clicked(token: str, request: Request, db: Session = Depends(get_db)):
    r = _result(db, token)
    r.opened_at = r.opened_at or _now()
    r.clicked_at = r.clicked_at or _now()
    _log(db, r, "click", request)
    if r.campaign.template.landing_form:
        db.commit()
        return page("Sign in", f"""<h2>Sign in to continue</h2><form method="post" action="/t/submit/{escape(token)}">
<input name="username" placeholder="Email" autocomplete="off"><input name="password" type="password" placeholder="Password" autocomplete="off">
<button>Sign in</button></form>""")
    _assign_training(db, r); db.commit()
    return _awareness(token, False)


@router.post("/t/submit/{token}")
async def submitted(token: str, request: Request, db: Session = Depends(get_db)):
    r = _result(db, token)  # NOTE: the request body is intentionally never read or stored
    r.opened_at = r.opened_at or _now()
    r.clicked_at = r.clicked_at or _now()
    r.submitted_at = r.submitted_at or _now()
    _log(db, r, "submit", request)
    _assign_training(db, r); db.commit()
    return _awareness(token, True)


@router.get("/t/report/{token}")
def reported(token: str, request: Request, db: Session = Depends(get_db)):
    r = _result(db, token)
    r.reported_at = r.reported_at or _now()
    _log(db, r, "report", request); db.commit()
    return page("Thank you", "<h1>Thank you for reporting</h1><p>This was a simulation, and reporting it is exactly right.</p>")


@router.get("/learn/{token}")
def learn(token: str, db: Session = Depends(get_db)):
    r = _result(db, token)
    a = db.query(Assignment).filter_by(result_id=r.id).first()
    if not a:
        raise HTTPException(404, "No training assigned")
    done = "<p><b>Completed. Thank you!</b></p>" if a.completed_at else \
        f'<form method="post" action="/learn/{escape(token)}/complete"><button>Mark as complete</button></form>'
    return page(a.module.title, f"<h1>{escape(a.module.title)}</h1>{a.module.content_html}{done}")


@router.post("/learn/{token}/complete")
def complete(token: str, request: Request, db: Session = Depends(get_db)):
    r = _result(db, token)
    a = db.query(Assignment).filter_by(result_id=r.id).first()
    if not a:
        raise HTTPException(404, "No training assigned")
    if not a.completed_at:
        a.completed_at = _now(); _log(db, r, "training", request); db.commit()
    return RedirectResponse(f"/learn/{token}", status_code=303)
