"""
Covers app.services.insights (compute_insights/generate_recommendations)
against seeded PostMetric/Snapshot rows, plus the GET /insights route that
wraps them. No Instagram API calls happen anywhere in this module - these
are pure database + arithmetic computations.
"""
from datetime import datetime, timedelta, timezone

from app.models import PostMetric, Snapshot
from app.services.insights import compute_insights, generate_recommendations


def _post(db, ig_media_id, like_count=0, comments_count=0, media_type="IMAGE", caption=None, timestamp=None):
    post = PostMetric(
        ig_media_id=ig_media_id,
        like_count=like_count,
        comments_count=comments_count,
        media_type=media_type,
        caption=caption,
        timestamp=timestamp,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def test_compute_insights_on_an_empty_database_returns_zeroed_stats(db_session):
    stats = compute_insights(db_session)

    assert stats["post_count"] == 0
    assert stats["account_avg_engagement"] == 0.0
    assert stats["account_avg_engagement_rate"] is None
    assert stats["best_hours"] == []
    assert stats["best_days"] == []
    assert stats["top_post"] is None
    assert stats["trend"] is None


def test_compute_insights_averages_engagement_and_ranks_formats(db_session):
    _post(db_session, "1", like_count=100, comments_count=10, media_type="IMAGE")
    _post(db_session, "2", like_count=50, comments_count=5, media_type="VIDEO")

    stats = compute_insights(db_session)

    assert stats["post_count"] == 2
    assert stats["account_avg_engagement"] == 82.5  # (110 + 55) / 2
    assert stats["format_performance"]["Images"] == {"avg_engagement": 110, "post_count": 1}
    assert stats["format_performance"]["Reels/Videos"] == {"avg_engagement": 55, "post_count": 1}
    assert stats["best_format"] == "Images"


def test_compute_insights_engagement_rate_uses_the_latest_snapshot(db_session):
    db_session.add(Snapshot(followers_count=1000, media_count=5))
    db_session.commit()
    _post(db_session, "1", like_count=90, comments_count=10)

    stats = compute_insights(db_session)

    assert stats["followers_count"] == 1000
    assert stats["account_avg_engagement_rate"] == 10.0  # 100 / 1000 * 100


def test_compute_insights_best_hour_requires_above_average_and_min_bucket_size(db_session):
    # Two posts at 9am, both well above the overall average -> qualifies.
    _post(db_session, "1", like_count=200, timestamp=datetime(2024, 1, 1, 9, 0, tzinfo=timezone.utc))
    _post(db_session, "2", like_count=180, timestamp=datetime(2024, 1, 8, 9, 0, tzinfo=timezone.utc))
    # A single low-engagement post at 3pm - below average and only one post, so it can't qualify.
    _post(db_session, "3", like_count=10, timestamp=datetime(2024, 1, 2, 15, 0, tzinfo=timezone.utc))

    stats = compute_insights(db_session)

    assert len(stats["best_hours"]) == 1
    assert stats["best_hours"][0]["hour"] == 9
    assert stats["best_hours"][0]["post_count"] == 2


def test_compute_insights_top_post_is_the_highest_engagement_post(db_session):
    _post(db_session, "1", like_count=10, comments_count=0, caption="hello #a #b")
    _post(
        db_session,
        "2",
        like_count=500,
        comments_count=50,
        caption="viral #reel",
        timestamp=datetime(2024, 1, 3, 18, 0, tzinfo=timezone.utc),
    )

    stats = compute_insights(db_session)

    assert stats["top_post"]["engagement"] == 550
    assert stats["top_post"]["hashtags"] == ["reel"]
    assert stats["top_post"]["hour"] == 18


def test_compute_insights_trend_detects_rising_engagement(db_session):
    base = datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)
    for i, likes in enumerate([10, 10, 100, 100]):
        _post(db_session, str(i), like_count=likes, timestamp=base + timedelta(days=i))

    stats = compute_insights(db_session)

    assert stats["trend"]["direction"] == "rising"
    assert stats["trend"]["older_avg"] == 10
    assert stats["trend"]["recent_avg"] == 100
    assert stats["trend"]["pct_change"] == 900


def test_generate_recommendations_with_no_posts_prompts_a_collection_run():
    recs = generate_recommendations({"post_count": 0})

    assert len(recs) == 1
    assert "Collect post data" in recs[0]["title"]


def test_generate_recommendations_returns_at_most_five_items(db_session):
    base = datetime(2024, 1, 1, 9, 0, tzinfo=timezone.utc)
    for i in range(8):
        _post(
            db_session,
            str(i),
            like_count=10 + i * 5,
            media_type="IMAGE" if i % 2 == 0 else "VIDEO",
            caption=f"post {i} #tag",
            timestamp=base + timedelta(days=i, hours=i % 3),
        )

    stats = compute_insights(db_session)
    recs = generate_recommendations(stats)

    assert 1 <= len(recs) <= 5
    assert all({"title", "detail", "metric"} <= set(rec) for rec in recs)


def test_insights_endpoint_returns_recommendations_for_seeded_posts(client, db_session):
    _post(db_session, "1", like_count=100, comments_count=10, media_type="IMAGE",
          timestamp=datetime(2024, 1, 1, 9, 0, tzinfo=timezone.utc))
    _post(db_session, "2", like_count=20, comments_count=2, media_type="VIDEO",
          timestamp=datetime(2024, 1, 2, 20, 0, tzinfo=timezone.utc))

    resp = client.get("/insights")

    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    assert all({"title", "detail", "metric"} <= set(rec) for rec in body)


def test_insights_endpoint_on_empty_database_still_returns_200(client):
    resp = client.get("/insights")

    assert resp.status_code == 200
    assert resp.json()[0]["title"] == "Collect post data to unlock insights"
