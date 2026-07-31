"""
Trains and explains the per-post engagement-prediction model
(app.ml.engagement_model). Unauthenticated, same as the other
database-backed analytics routes (app.routers.analytics, app.routers.insights) -
this operates on the shared PostMetric table, not per-user data.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.ml.engagement_model import InsufficientDataError, ModelNotTrainedError, explain, train

router = APIRouter(prefix="/ml", tags=["ml"])


@router.post("/train")
def train_route(db: Session = Depends(get_db)):
    try:
        return train(db)
    except InsufficientDataError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/insights")
def insights_route():
    try:
        return explain()
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
