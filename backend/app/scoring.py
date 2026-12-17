from sqlalchemy.orm import Session

from .models import Assignment, Result, Target

W_OPEN, W_CLICK, W_SUBMIT, W_REPORT, W_TRAINED = 5, 25, 40, -20, -15


def risk_score(results: list[Result], completed_trainings: int) -> int:
    s = 0
    for r in results:
        s += W_OPEN if r.opened_at else 0
        s += W_CLICK if r.clicked_at else 0
        s += W_SUBMIT if r.submitted_at else 0
        s += W_REPORT if r.reported_at else 0
    s += W_TRAINED * completed_trainings
    return max(0, min(100, s))


def level(score: int) -> str:
    return "high" if score >= 60 else "medium" if score >= 25 else "low"


def target_scores(db: Session) -> list[dict]:
    results = db.query(Result).all()
    done = db.query(Assignment).filter(Assignment.completed_at.isnot(None)).all()
    out = []
    for t in db.query(Target).order_by(Target.email).all():
        rs = [r for r in results if r.target_id == t.id]
        n_done = sum(1 for a in done if a.target_id == t.id)
        sc = risk_score(rs, n_done)
        out.append({
            "target_id": t.id, "email": t.email, "name": f"{t.first_name} {t.last_name}".strip(),
            "department": t.department, "campaigns": len(rs),
            "clicks": sum(1 for r in rs if r.clicked_at),
            "submissions": sum(1 for r in rs if r.submitted_at),
            "reports": sum(1 for r in rs if r.reported_at),
            "trainings_completed": n_done, "score": sc, "level": level(sc),
        })
    return sorted(out, key=lambda x: -x["score"])
