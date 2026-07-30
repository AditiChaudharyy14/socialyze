"""
Routes backed by the local database (app.database, app.models) rather
than live Instagram Graph API calls: /collect writes a new Snapshot +
refreshes PostMetric rows, /analytics/growth reads back the stored
follower-count history.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Snapshot
from app.services.collector import collect_snapshot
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
