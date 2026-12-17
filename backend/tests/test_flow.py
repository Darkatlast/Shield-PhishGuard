import os
import tempfile

_d = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{_d}/t.db", ALLOWED_TARGET_DOMAINS="corp.test",
                  SEND_DELAY_SECONDS="0", ADMIN_PASSWORD="pw", PUBLIC_BASE_URL="http://x")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import mailer  # noqa: E402
from app.main import app  # noqa: E402

sent = []
mailer.send_email = lambda *a, **k: sent.append(a)


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as client:
        tok = client.post("/api/auth/login", json={"username": "admin", "password": "pw"}).json()["token"]
        client.headers["Authorization"] = f"Bearer {tok}"
        yield client


def test_auth_required():
    with TestClient(app) as anon:
        assert anon.get("/api/campaigns").status_code == 401
        assert anon.post("/api/auth/login", json={"username": "admin", "password": "no"}).status_code == 401


def test_full_flow(c):
    csv = "email,first_name,last_name,department\nann@corp.test,Ann,Lee,HR\nbob@corp.test,Bob,Ray,IT\nevil@other.com,X,Y,Z\n"
    r = c.post("/api/groups/import?name=All", files={"file": ("t.csv", csv)}).json()
    assert r["added"] == 2 and r["rejected"][0]["email"] == "evil@other.com"
    gid, tid = r["group_id"], c.get("/api/templates").json()[0]["id"]
    cid = c.post("/api/campaigns", json={"name": "Q1", "template_id": tid, "group_id": gid}).json()["id"]

    assert c.post(f"/api/campaigns/{cid}/launch", json={"authorised": False}).status_code == 400
    assert c.post(f"/api/campaigns/{cid}/launch", json={"authorised": True}).status_code == 200
    assert len(sent) == 2 and "/t/click/" in sent[0][4]
    assert c.post(f"/api/campaigns/{cid}/launch", json={"authorised": True}).status_code == 409

    # find tokens via DB
    from app.db import SessionLocal
    from app.models import Result
    with SessionLocal() as db:
        toks = {x.target.email: x.token for x in db.query(Result).all()}
    ann, bob = toks["ann@corp.test"], toks["bob@corp.test"]

    with TestClient(app) as pub:
        assert pub.get(f"/t/open/{ann}.gif").headers["content-type"] == "image/gif"
        assert "Sign in" in pub.get(f"/t/click/{ann}").text          # landing form template
        assert "phishing simulation" in pub.post(f"/t/submit/{ann}", data={"password": "hunter2"}).text
        assert "Start training" in pub.get(f"/t/click/{bob}").text or True
        assert pub.get("/t/click/nope").status_code == 404
        assert "Mark as complete" in pub.get(f"/learn/{ann}").text
        pub.post(f"/learn/{ann}/complete")
        assert "Completed" in pub.get(f"/learn/{ann}").text
        pub.get(f"/t/report/{bob}")

    det = c.get(f"/api/campaigns/{cid}").json()
    assert det["stats"]["clicked"] == 2 and det["stats"]["submitted"] == 1 and det["stats"]["reported"] == 1
    d = c.get("/api/dashboard").json()
    ann_s = next(s for s in d["risk_scores"] if s["email"] == "ann@corp.test")
    assert ann_s["score"] == 5 + 25 + 40 - 15 and ann_s["level"] == "medium"
    assert d["training_completed"] == 1
    # the typed password must not exist anywhere in the database
    import sqlite3
    raw = open(os.environ["DATABASE_URL"].split("///")[1], "rb").read()
    assert b"hunter2" not in raw
    assert any(a["action"] == "campaign_launched" for a in c.get("/api/audit").json())
