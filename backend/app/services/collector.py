"""
Bridges the Instagram Graph API (app.services.instagram_client) to the
local database (app.database, app.models).

- collect_snapshot(): intended to run on a recurring schedule (the /collect
  route, a cron job, etc). Records one Snapshot of current account totals
  and upserts the recent posts returned by the API into PostMetric.
- backfill_posts(): a one-time historical load. Stores whatever recent
  media the API currently returns as PostMetric rows without touching the
  snapshots table, so there's post-level data to look at before the first
  scheduled collection has had a chance to run.
"""
from datetime import datetime, timezone

from app.database import SessionLocal
from app.models import PostMetric, Snapshot
from app.services.instagram_client import get_profile, get_recent_media


def _parse_timestamp(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _upsert_post_metrics(db, media: list[dict]) -> None:
    for post in media:
        row = db.query(PostMetric).filter_by(ig_media_id=post["id"]).one_or_none()
        if row is None:
            row = PostMetric(ig_media_id=post["id"])
            db.add(row)

        row.media_type = post.get("media_type")
        row.timestamp = _parse_timestamp(post.get("timestamp"))
        row.like_count = post.get("like_count", 0)
        row.comments_count = post.get("comments_count", 0)
        row.caption = post.get("caption")
        row.collected_at = datetime.now(timezone.utc)


def collect_snapshot() -> Snapshot:
    """Records one account-level Snapshot and refreshes PostMetric rows for recent posts."""
    profile = get_profile()
    media = get_recent_media()

    db = SessionLocal()
    try:
        snapshot = Snapshot(
            followers_count=profile.get("followers_count", 0),
            media_count=profile.get("media_count", 0),
        )
        db.add(snapshot)
        _upsert_post_metrics(db, media)
        db.commit()
        db.refresh(snapshot)
        return snapshot
    finally:
        db.close()


def backfill_posts() -> int:
    """One-time historical load: stores all currently-available recent media as PostMetric rows."""
    media = get_recent_media()

    db = SessionLocal()
    try:
        _upsert_post_metrics(db, media)
        db.commit()
        return len(media)
    finally:
        db.close()


if __name__ == "__main__":
    stored = backfill_posts()
    print(f"Backfilled {stored} post(s) into PostMetric.")
