"""
Rule-based "AI Insights": pure Python arithmetic over the stored
PostMetric rows (app.models.post_metric) and the most recent Snapshot
(app.models.snapshot, standing in for "the profile" since follower counts
aren't stored anywhere else) - no external API calls, no ML model.

compute_insights() derives the raw numbers; generate_recommendations()
turns those numbers into a small, human-readable list. Both are exposed
separately so a caller (or a test) can inspect the underlying stats
without re-deriving them from the recommendation text.
"""
import re
from collections import defaultdict
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PostMetric, Snapshot

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# The Graph API only ever reports these three media_type values (Reels are
# VIDEO posts under the hood - media_product_type would disambiguate them
# but the collector doesn't fetch that field), so map to friendlier labels.
MEDIA_TYPE_LABELS = {
    "IMAGE": "Images",
    "VIDEO": "Reels/Videos",
    "CAROUSEL_ALBUM": "Carousels",
}

HASHTAG_RE = re.compile(r"#(\w+)")

# A bucket (hour-of-day or day-of-week) needs at least this many posts
# before its average is trusted enough to recommend - otherwise one lucky
# post at 3 AM would look like a "best time to post".
MIN_BUCKET_SIZE = 2

# Trend comparison (older half vs recent half) needs enough dated posts
# that each half is more than a couple of data points.
MIN_POSTS_FOR_TREND = 4


def _engagement(post: PostMetric) -> int:
    return (post.like_count or 0) + (post.comments_count or 0)


def _format_label(media_type: str | None) -> str:
    if not media_type:
        return "Unlabeled"
    return MEDIA_TYPE_LABELS.get(media_type, media_type.replace("_", " ").title())


def _hashtags(caption: str | None) -> list[str]:
    if not caption:
        return []
    return HASHTAG_RE.findall(caption)


def _round(value: float, digits: int = 1) -> float:
    return round(value, digits)


def _format_hour(hour: int) -> str:
    period = "AM" if hour < 12 else "PM"
    display = hour % 12 or 12
    return f"{display}:00 {period}"


def compute_insights(db: Session) -> dict:
    """
    Returns every derived number the recommendations are built from:
    per-post/account engagement, engagement by media_type, above-average
    posting hours/days, the single top post, and older-vs-recent trend.
    Safe to call with zero, one, or many posts - fields that can't be
    computed from too little data come back as None/empty rather than
    raising.
    """
    posts = db.execute(select(PostMetric).order_by(PostMetric.timestamp)).scalars().all()
    latest_snapshot = db.execute(
        select(Snapshot).order_by(Snapshot.taken_at.desc())
    ).scalars().first()

    dated_posts = [p for p in posts if p.timestamp is not None]
    engagements = [_engagement(p) for p in posts]

    account_avg_engagement = _round(mean(engagements)) if engagements else 0.0

    followers = latest_snapshot.followers_count if latest_snapshot else None
    account_avg_engagement_rate = (
        _round(account_avg_engagement / followers * 100, 2)
        if followers
        else None
    )

    by_type = defaultdict(list)
    for post in posts:
        by_type[_format_label(post.media_type)].append(_engagement(post))
    format_performance = {
        label: {"avg_engagement": _round(mean(values)), "post_count": len(values)}
        for label, values in by_type.items()
    }
    best_format = (
        max(format_performance.items(), key=lambda kv: kv[1]["avg_engagement"])[0]
        if format_performance
        else None
    )

    overall_avg_dated = mean(_engagement(p) for p in dated_posts) if dated_posts else 0.0

    hour_buckets = defaultdict(list)
    day_buckets = defaultdict(list)
    for post in dated_posts:
        hour_buckets[post.timestamp.hour].append(_engagement(post))
        day_buckets[post.timestamp.weekday()].append(_engagement(post))

    best_hours = sorted(
        (
            {"hour": hour, "avg_engagement": _round(mean(values)), "post_count": len(values)}
            for hour, values in hour_buckets.items()
            if len(values) >= MIN_BUCKET_SIZE and mean(values) > overall_avg_dated
        ),
        key=lambda bucket: bucket["avg_engagement"],
        reverse=True,
    )
    best_days = sorted(
        (
            {
                "day": DAY_NAMES[day],
                "avg_engagement": _round(mean(values)),
                "post_count": len(values),
            }
            for day, values in day_buckets.items()
            if len(values) >= MIN_BUCKET_SIZE and mean(values) > overall_avg_dated
        ),
        key=lambda bucket: bucket["avg_engagement"],
        reverse=True,
    )

    top_post = None
    if posts:
        top = max(posts, key=_engagement)
        top_post = {
            "media_type": _format_label(top.media_type),
            "engagement": _engagement(top),
            "hashtags": _hashtags(top.caption)[:5],
            "hour": top.timestamp.hour if top.timestamp else None,
            "day": DAY_NAMES[top.timestamp.weekday()] if top.timestamp else None,
        }

    trend = None
    if len(dated_posts) >= MIN_POSTS_FOR_TREND:
        midpoint = len(dated_posts) // 2
        older, recent = dated_posts[:midpoint], dated_posts[midpoint:]
        older_avg = mean(_engagement(p) for p in older)
        recent_avg = mean(_engagement(p) for p in recent)
        pct_change = _round((recent_avg - older_avg) / older_avg * 100) if older_avg else None
        direction = "rising" if recent_avg > older_avg else ("falling" if recent_avg < older_avg else "flat")
        trend = {
            "older_avg": _round(older_avg),
            "recent_avg": _round(recent_avg),
            "pct_change": pct_change,
            "direction": direction,
        }

    return {
        "post_count": len(posts),
        "dated_post_count": len(dated_posts),
        "followers_count": followers,
        "account_avg_engagement": account_avg_engagement,
        "account_avg_engagement_rate": account_avg_engagement_rate,
        "overall_avg_dated": _round(overall_avg_dated),
        "format_performance": format_performance,
        "best_format": best_format,
        "best_hours": best_hours,
        "best_days": best_days,
        "top_post": top_post,
        "trend": trend,
    }


def generate_recommendations(stats: dict) -> list[dict]:
    """Turns compute_insights() output into 4-5 {title, detail, metric} recommendations."""
    if stats["post_count"] == 0:
        return [
            {
                "title": "Collect post data to unlock insights",
                "detail": (
                    "No posts are stored yet. Run a collection (POST /collect) so there's "
                    "engagement data to analyze."
                ),
                "metric": "0 posts analyzed",
            }
        ]

    recs = []

    # 1. Best vs. worst performing format.
    fmt_perf = stats["format_performance"]
    if len(fmt_perf) >= 2:
        ranked = sorted(fmt_perf.items(), key=lambda kv: kv[1]["avg_engagement"], reverse=True)
        best_label, best = ranked[0]
        worst_label, worst = ranked[-1]
        if best["avg_engagement"] > worst["avg_engagement"]:
            recs.append(
                {
                    "title": f"Post more {best_label.lower()}",
                    "detail": (
                        f"{best_label} average {best['avg_engagement']} engagements per post "
                        f"across {best['post_count']} posts, vs {worst['avg_engagement']} for "
                        f"{worst_label.lower()} across {worst['post_count']} posts — shifting your "
                        f"content mix toward {best_label.lower()} should lift average engagement."
                    ),
                    "metric": f"{best['avg_engagement']} vs {worst['avg_engagement']} avg engagement",
                }
            )
    elif len(fmt_perf) == 1:
        only_label, only = next(iter(fmt_perf.items()))
        recs.append(
            {
                "title": "Diversify your content formats",
                "detail": (
                    f"All {only['post_count']} stored posts are {only_label.lower()} "
                    f"(averaging {only['avg_engagement']} engagements). Try reels or carousels to "
                    f"see whether a different format performs better."
                ),
                "metric": f"{only['post_count']}/{only['post_count']} posts are {only_label.lower()}",
            }
        )

    # 2. Best hour of day.
    if stats["best_hours"]:
        top_hour = stats["best_hours"][0]
        overall = stats["overall_avg_dated"]
        pct = _round((top_hour["avg_engagement"] - overall) / overall * 100) if overall else None
        pct_text = f", {pct}% above your {overall} average" if pct is not None else ""
        recs.append(
            {
                "title": f"Post around {_format_hour(top_hour['hour'])}",
                "detail": (
                    f"Posts published around {_format_hour(top_hour['hour'])} average "
                    f"{top_hour['avg_engagement']} engagements across {top_hour['post_count']} "
                    f"posts{pct_text} — schedule more posts in this window."
                ),
                "metric": f"{top_hour['avg_engagement']} avg engagement at {_format_hour(top_hour['hour'])}",
            }
        )

    # 3. Best day of week.
    if stats["best_days"]:
        top_day = stats["best_days"][0]
        overall = stats["overall_avg_dated"]
        pct = _round((top_day["avg_engagement"] - overall) / overall * 100) if overall else None
        pct_text = f", {pct}% above your {overall} average" if pct is not None else ""
        recs.append(
            {
                "title": f"{top_day['day']}s are your best day",
                "detail": (
                    f"Posts published on {top_day['day']}s average {top_day['avg_engagement']} "
                    f"engagements across {top_day['post_count']} posts{pct_text} — prioritize "
                    f"{top_day['day']} for your next post."
                ),
                "metric": f"{top_day['avg_engagement']} avg engagement on {top_day['day']}s",
            }
        )

    # 4. What the single top post had in common.
    top_post = stats["top_post"]
    if top_post:
        when_parts = [part for part in (top_post["day"], _format_hour(top_post["hour"]) if top_post["hour"] is not None else None) if part]
        when_text = " around ".join(when_parts) if when_parts else "an unknown time"
        hashtag_text = (
            f", tagged with {', '.join('#' + h for h in top_post['hashtags'])}"
            if top_post["hashtags"]
            else ""
        )
        vs_avg = (
            f" — {_round(top_post['engagement'] / stats['account_avg_engagement'], 1)}x your account average"
            if stats["account_avg_engagement"]
            else ""
        )
        recs.append(
            {
                "title": "Repeat your top post's formula",
                "detail": (
                    f"Your best post ({top_post['media_type'].lower()}) was posted {when_text} and "
                    f"earned {top_post['engagement']} engagements{hashtag_text}{vs_avg}. Replicate "
                    f"this format/timing combination."
                ),
                "metric": f"{top_post['engagement']} engagements (top post)",
            }
        )

    # 5. Recent trend vs older posts.
    trend = stats["trend"]
    if trend:
        change_word = "increase" if trend["direction"] == "rising" else "decrease"
        pct_text = f" ({abs(trend['pct_change'])}% {change_word})" if trend["pct_change"] is not None else ""
        advice = {
            "rising": "Keep doing what you're doing.",
            "falling": "Revisit recent content choices to reverse the dip.",
            "flat": "Engagement has been steady - try a new format or time to break out.",
        }[trend["direction"]]
        recs.append(
            {
                "title": f"Engagement is {trend['direction']}",
                "detail": (
                    f"Your most recent posts average {trend['recent_avg']} engagements vs "
                    f"{trend['older_avg']} for earlier posts{pct_text}. {advice}"
                ),
                "metric": f"{trend['recent_avg']} vs {trend['older_avg']} avg engagement",
            }
        )

    if not recs:
        recs.append(
            {
                "title": "Collect more posts for deeper insights",
                "detail": (
                    f"Only {stats['post_count']} post(s) with {stats['dated_post_count']} timestamped "
                    "are stored, which isn't enough to detect format, timing, or trend patterns yet."
                ),
                "metric": f"{stats['post_count']} posts analyzed",
            }
        )

    return recs[:5]


def get_insights(db: Session) -> list[dict]:
    """Convenience wrapper used by the /insights route: compute, then summarize."""
    return generate_recommendations(compute_insights(db))
