"""
GET /insights: rule-based recommendations derived from stored
PostMetric/Snapshot rows (app.services.insights) - no external API call,
no ML model, just arithmetic over data already in the local database.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.insights import get_insights

router = APIRouter(tags=["insights"])


@router.get("/insights")
def insights(db: Session = Depends(get_db)):
    return get_insights(db)
