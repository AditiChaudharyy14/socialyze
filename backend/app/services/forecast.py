"""
Growth forecast: fits an ordinary-least-squares trend line (statsmodels)
over the stored Snapshot follower-count history and projects it 14 days
forward. A line fit through 1-2 points is just noise, not a trend, so
below MIN_SNAPSHOTS_FOR_TREND we skip fitting entirely and return the
current follower count unprojected with a note - the frontend uses that
to show a "collecting data" message instead of a chart.
"""
from datetime import timedelta

import numpy as np
import statsmodels.api as sm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Snapshot

FORECAST_DAYS = 14
MIN_SNAPSHOTS_FOR_TREND = 3
INSUFFICIENT_DATA_NOTE = "Collecting data — forecast improves as more snapshots are gathered."


def compute_forecast(db: Session) -> dict:
    """
    Returns {history, projection, sufficient_data, current_followers, note}.
    history is every stored snapshot; projection is FORECAST_DAYS future
    points (empty when sufficient_data is False).
    """
    snapshots = db.execute(select(Snapshot).order_by(Snapshot.taken_at)).scalars().all()
    history = [
        {"date": s.taken_at.date().isoformat(), "followers_count": s.followers_count}
        for s in snapshots
    ]

    if len(snapshots) < MIN_SNAPSHOTS_FOR_TREND:
        return {
            "history": history,
            "projection": [],
            "sufficient_data": False,
            "current_followers": snapshots[-1].followers_count if snapshots else None,
            "note": INSUFFICIENT_DATA_NOTE,
        }

    first_date = snapshots[0].taken_at
    day_offsets = np.array([(s.taken_at - first_date).days for s in snapshots], dtype=float)
    followers = np.array([s.followers_count for s in snapshots], dtype=float)

    model = sm.OLS(followers, sm.add_constant(day_offsets)).fit()

    last_date = snapshots[-1].taken_at
    last_offset = day_offsets[-1]
    future_offsets = np.arange(last_offset + 1, last_offset + FORECAST_DAYS + 1)
    predictions = model.predict(sm.add_constant(future_offsets))

    projection = [
        {
            "date": (last_date + timedelta(days=i + 1)).date().isoformat(),
            "followers_count": max(0, round(pred)),
        }
        for i, pred in enumerate(predictions)
    ]

    return {
        "history": history,
        "projection": projection,
        "sufficient_data": True,
        "current_followers": snapshots[-1].followers_count,
        "note": None,
    }
