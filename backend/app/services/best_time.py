"""
Best-time-to-post heatmap: groups PostMetric rows by day-of-week x
hour-of-day (same weekday()/hour split app.services.insights uses for its
"best hours"/"best days" recommendations) and averages likes+comments per
slot. Every one of the 7x24 day/hour combinations is returned - including
empty ones - so the frontend can render a complete grid instead of
guessing which cells are missing data.
"""
from collections import defaultdict
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PostMetric

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _engagement(post: PostMetric) -> int:
    return (post.like_count or 0) + (post.comments_count or 0)


def _format_hour(hour: int) -> str:
    period = "AM" if hour < 12 else "PM"
    display = hour % 12 or 12
    return f"{display} {period}"


def compute_best_time(db: Session) -> dict:
    """
    Returns {grid, best_slot, dated_post_count}. grid has one entry per
    (day, hour) pair - post_count is 0 and avg_engagement is 0.0 for slots
    with no posts. best_slot is the highest-average slot with at least one
    post, or None if no post has a timestamp yet.
    """
    posts = db.execute(select(PostMetric)).scalars().all()
    dated_posts = [p for p in posts if p.timestamp is not None]

    slots = defaultdict(list)
    for post in dated_posts:
        slots[(post.timestamp.weekday(), post.timestamp.hour)].append(_engagement(post))

    grid = []
    best_slot = None
    for day_index, day_name in enumerate(DAY_NAMES):
        for hour in range(24):
            values = slots.get((day_index, hour), [])
            avg_engagement = round(mean(values), 1) if values else 0.0
            cell = {
                "day": day_name,
                "day_index": day_index,
                "hour": hour,
                "hour_label": _format_hour(hour),
                "avg_engagement": avg_engagement,
                "post_count": len(values),
            }
            grid.append(cell)
            if values and (best_slot is None or avg_engagement > best_slot["avg_engagement"]):
                best_slot = cell

    return {"grid": grid, "best_slot": best_slot, "dated_post_count": len(dated_posts)}
