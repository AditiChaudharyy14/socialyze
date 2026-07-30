"""
One row per collection run: a point-in-time reading of account-level
totals. The Instagram Graph API only ever returns the *current*
followers_count/media_count - it has no history endpoint - so storing a
row every time we collect is what turns that single number into a growth
time series for /analytics/growth.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    taken_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), index=True
    )
    followers_count: Mapped[int] = mapped_column(Integer)
    media_count: Mapped[int] = mapped_column(Integer)
