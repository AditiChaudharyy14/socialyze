"""
Covers app.services.best_time and app.services.forecast against seeded
PostMetric/Snapshot rows, plus the /analytics/* and /collect routes that
wrap them. POST /collect calls the Instagram Graph API through
app.services.collector - the mock_ig_api fixture (backend/tests/conftest.py)
patches that at the requests.get level so it's never actually called.
"""
from datetime import datetime, timedelta, timezone

from app.models import PostMetric, Snapshot
from app.services.best_time import compute_best_time
from app.services.forecast import compute_forecast


def _post(db, ig_media_id, like_count=0, comments_count=0, timestamp=None):
    post = PostMetric(ig_media_id=ig_media_id, like_count=like_count, comments_count=comments_count, timestamp=timestamp)
    db.add(post)
    db.commit()
    return post


# -- compute_best_time -------------------------------------------------


def test_compute_best_time_on_an_empty_database_returns_a_full_empty_grid(db_session):
    result = compute_best_time(db_session)

    assert len(result["grid"]) == 7 * 24  # every day/hour slot, even with no data
    assert result["best_slot"] is None
    assert result["dated_post_count"] == 0


def test_compute_best_time_picks_the_highest_average_slot(db_session):
    _post(db_session, "1", like_count=500, timestamp=datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc))  # Monday

    result = compute_best_time(db_session)

    assert result["best_slot"]["day"] == "Monday"
    assert result["best_slot"]["hour"] == 10
    assert result["best_slot"]["avg_engagement"] == 500.0
    assert result["dated_post_count"] == 1


def test_compute_best_time_ignores_posts_without_a_timestamp(db_session):
    _post(db_session, "1", like_count=999, timestamp=None)

    result = compute_best_time(db_session)

    assert result["best_slot"] is None
    assert result["dated_post_count"] == 0


# -- compute_forecast ----------------------------------------------------


def test_compute_forecast_with_too_few_snapshots_skips_projection(db_session):
    db_session.add(Snapshot(followers_count=100, media_count=1))
    db_session.commit()

    result = compute_forecast(db_session)

    assert result["sufficient_data"] is False
    assert result["projection"] == []
    assert result["current_followers"] == 100
    assert result["note"]


def test_compute_forecast_projects_14_days_from_a_rising_trend(db_session):
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)
    for i, followers in enumerate([100, 110, 120]):
        db_session.add(Snapshot(taken_at=base + timedelta(days=i), followers_count=followers, media_count=1))
    db_session.commit()

    result = compute_forecast(db_session)

    assert result["sufficient_data"] is True
    assert result["note"] is None
    assert len(result["projection"]) == 14
    assert result["projection"][0]["followers_count"] > 120
    # Projection dates continue on from the last snapshot (2024-01-03).
    assert result["projection"][0]["date"] == "2024-01-04"


# -- routes ----------------------------------------------------------------


def test_growth_route_returns_empty_list_with_no_snapshots(client):
    resp = client.get("/analytics/growth")

    assert resp.status_code == 200
    assert resp.json() == []


def test_growth_route_returns_stored_snapshots_in_order(client, db_session):
    db_session.add(Snapshot(followers_count=100, media_count=1, taken_at=datetime(2024, 1, 1, tzinfo=timezone.utc)))
    db_session.add(Snapshot(followers_count=110, media_count=2, taken_at=datetime(2024, 1, 2, tzinfo=timezone.utc)))
    db_session.commit()

    resp = client.get("/analytics/growth")

    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    assert body[0]["followers_count"] == 100
    assert body[1]["followers_count"] == 110


def test_best_time_route_returns_200(client):
    resp = client.get("/analytics/best-time")

    assert resp.status_code == 200
    assert "grid" in resp.json()


def test_forecast_route_returns_200(client):
    resp = client.get("/analytics/forecast")

    assert resp.status_code == 200
    assert "sufficient_data" in resp.json()


def test_collect_route_uses_the_mocked_instagram_api_and_stores_a_snapshot(client, mock_ig_api):
    resp = client.post("/collect")

    assert resp.status_code == 200
    body = resp.json()
    assert body["followers_count"] == mock_ig_api["profile"]["followers_count"]
    assert body["media_count"] == mock_ig_api["profile"]["media_count"]

    growth = client.get("/analytics/growth")
    assert len(growth.json()) == 1
