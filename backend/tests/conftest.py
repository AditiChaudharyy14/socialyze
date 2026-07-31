"""
Shared fixtures for the whole suite.

Two things have to happen before `app.*` is ever imported: JWT_SECRET must
be set (app.config has no safe default and other modules read it at import
time), and DATABASE_URL must point somewhere harmless so importing
app.main - which runs Base.metadata.create_all(bind=engine) as a side
effect - can't touch the real backend/instagram_analytics.db. Setting both
via os.environ.setdefault, before any `from app...` import anywhere in the
suite, is what makes that safe: python-dotenv's load_dotenv() (called by
app.config/app.database) defaults to override=False, so these values win
over whatever is in backend/.env.
"""
import os

os.environ.setdefault("JWT_SECRET", "test-secret-key-not-for-production")
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services import collector, instagram_client


@pytest.fixture()
def db_session(monkeypatch):
    """
    A fresh, isolated SQLite database for a single test. StaticPool keeps
    every connection issued by this engine pointed at the same in-memory
    database, so the session yielded here (for seeding data), the sessions
    FastAPI opens per-request (via the get_db override below), and the
    sessions app.services.collector opens directly (via its own
    SessionLocal - it doesn't go through get_db) all see the same rows.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(collector, "SessionLocal", TestingSessionLocal)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """A TestClient wired to the isolated db_session above."""
    with TestClient(app) as test_client:
        yield test_client


class FakeIGResponse:
    """Stands in for requests.Response - only .status_code/.json()/.text are ever used."""

    def __init__(self, json_data: dict, status_code: int = 200):
        self._json = json_data
        self.status_code = status_code
        self.text = str(json_data)

    def json(self):
        return self._json


DEFAULT_PROFILE = {"user_id": "123", "username": "tester", "followers_count": 500, "media_count": 3}
DEFAULT_MEDIA = [
    {
        "id": "m1",
        "media_type": "IMAGE",
        "timestamp": "2024-01-01T10:00:00+0000",
        "like_count": 10,
        "comments_count": 1,
        "caption": "hi #test",
    }
]


@pytest.fixture()
def mock_ig_api(monkeypatch):
    """
    Patches requests.get inside app.services.instagram_client - the single
    place every Instagram Graph API call goes through - so no test ever
    makes a real network call. Returns the fake profile/media it serves,
    so tests can assert against them.
    """

    def fake_get(url, params=None, timeout=None):
        if url.endswith("/me"):
            return FakeIGResponse(DEFAULT_PROFILE)
        if url.endswith("/me/media"):
            return FakeIGResponse({"data": DEFAULT_MEDIA})
        if url.endswith("/me/insights"):
            return FakeIGResponse({"data": []})
        raise AssertionError(f"Unexpected Instagram API call in test: {url}")

    monkeypatch.setattr(instagram_client.requests, "get", fake_get)
    return {"profile": DEFAULT_PROFILE, "media": DEFAULT_MEDIA}
