from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import update

from .db import Base, SessionLocal, engine
from .models import Campaign, Result
from .routers import admin, track
from .seed import seed


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        seed(db)
        # Campaigns interrupted by a restart: unsent recipients are marked failed so nothing hangs in "sending".
        db.execute(update(Result).where(Result.send_status == "queued",
                                        Result.campaign_id.in_(db.query(Campaign.id).filter(Campaign.status == "sending")))
                   .values(send_status="failed", send_error="interrupted by restart"))
        db.execute(update(Campaign).where(Campaign.status == "sending").values(status="sent"))
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(title="Shield PhishGuard", lifespan=lifespan)
app.include_router(admin.public)
app.include_router(admin.router)
app.include_router(track.router)


@app.get("/api/health")
def health():
    return {"ok": True}
