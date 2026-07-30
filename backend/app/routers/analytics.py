"""
Routes backed by the local database (app.database, app.models) rather
than live Instagram Graph API calls: /collect writes a new Snapshot +
refreshes PostMetric rows, /analytics/growth reads back the stored
follower-count history, /analytics/best-time and /analytics/forecast
delegate their grouping/modeling logic to app.services.best_time and
app.services.forecast respectively.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Snapshot
from app.services.best_time import compute_best_time
from app.services.collector import collect_snapshot
from app.services.forecast import compute_forecast
from app.services.instagram_client import InstagramAPIError

router = APIRouter(tags=["analytics"])


@router.post("/collect")
def collect():
    try:
        snapshot = collect_snapshot()
    except InstagramAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "id": snapshot.id,
        "taken_at": snapshot.taken_at,
        "followers_count": snapshot.followers_count,
        "media_count": snapshot.media_count,
    }


@router.get("/analytics/growth")
def growth(db: Session = Depends(get_db)):
    snapshots = db.execute(select(Snapshot).order_by(Snapshot.taken_at)).scalars().all()
    return [
        {
            "taken_at": snapshot.taken_at,
            "followers_count": snapshot.followers_count,
            "media_count": snapshot.media_count,
        }
        for snapshot in snapshots
    ]


@router.get("/analytics/best-time")
def best_time(db: Session = Depends(get_db)):
    return compute_best_time(db)


@router.get("/analytics/forecast")
def forecast(db: Session = Depends(get_db)):
    return compute_forecast(db)
