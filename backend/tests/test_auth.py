"""
Covers POST /auth/signup, POST /auth/login, POST /auth/forgot-password,
POST /auth/reset-password, and the get_current_user dependency they feed.
"""
from sqlalchemy import select

from app.models import User
from app.services.auth import hash_password, verify_password


def test_signup_creates_a_user_and_returns_a_token(client, db_session):
    resp = client.post("/auth/signup", json={"email": "new@example.com", "password": "hunter2"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    user = db_session.execute(select(User).where(User.email == "new@example.com")).scalar_one()
    assert user.hashed_password != "hunter2"  # stored as a bcrypt hash, never plaintext


def test_signup_rejects_duplicate_email(client):
    client.post("/auth/signup", json={"email": "dup@example.com", "password": "pw12345"})

    resp = client.post("/auth/signup", json={"email": "dup@example.com", "password": "different"})

    assert resp.status_code == 409


def test_login_returns_a_token_for_the_correct_password(client):
    client.post("/auth/signup", json={"email": "user@example.com", "password": "correct-horse"})

    resp = client.post("/auth/login", json={"email": "user@example.com", "password": "correct-horse"})

    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_login_rejects_wrong_password(client):
    client.post("/auth/signup", json={"email": "user2@example.com", "password": "correct-horse"})

    resp = client.post("/auth/login", json={"email": "user2@example.com", "password": "wrong-password"})

    assert resp.status_code == 401


def test_login_rejects_unknown_email(client):
    resp = client.post("/auth/login", json={"email": "ghost@example.com", "password": "whatever"})

    assert resp.status_code == 401


def test_token_from_signup_authenticates_a_protected_route(client):
    signup = client.post("/auth/signup", json={"email": "connect@example.com", "password": "pw123456"})
    token = signup.json()["access_token"]

    resp = client.get("/connect/instagram/status", headers={"Authorization": f"Bearer {token}"})

    assert resp.status_code == 200
    assert resp.json() == {"connected": False, "ig_username": None}


def test_protected_route_without_a_token_is_rejected(client):
    resp = client.get("/connect/instagram/status")

    assert resp.status_code == 401


def test_protected_route_with_a_garbage_token_is_rejected(client):
    resp = client.get("/connect/instagram/status", headers={"Authorization": "Bearer not-a-real-token"})

    assert resp.status_code == 401


def test_forgot_password_returns_a_reset_token_for_a_registered_email(client):
    client.post("/auth/signup", json={"email": "reset@example.com", "password": "original-pw"})

    resp = client.post("/auth/forgot-password", json={"email": "reset@example.com"})

    assert resp.status_code == 200
    assert resp.json()["reset_token"]


def test_forgot_password_gives_the_same_response_for_an_unknown_email(client):
    """No account-enumeration signal: an unregistered email gets the same message and no token."""
    resp = client.post("/auth/forgot-password", json={"email": "nobody@example.com"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["reset_token"] is None
    assert body["message"] == "If that email is registered, a password reset link has been sent."


def test_reset_password_updates_the_hashed_password(client, db_session):
    client.post("/auth/signup", json={"email": "reset2@example.com", "password": "original-pw"})
    reset_token = client.post("/auth/forgot-password", json={"email": "reset2@example.com"}).json()["reset_token"]

    resp = client.post("/auth/reset-password", json={"token": reset_token, "new_password": "brand-new-pw"})

    assert resp.status_code == 200
    user = db_session.execute(select(User).where(User.email == "reset2@example.com")).scalar_one()
    assert verify_password("brand-new-pw", user.hashed_password)
    assert not verify_password("original-pw", user.hashed_password)


def test_reset_password_then_login_works_with_the_new_password(client):
    client.post("/auth/signup", json={"email": "reset3@example.com", "password": "original-pw"})
    reset_token = client.post("/auth/forgot-password", json={"email": "reset3@example.com"}).json()["reset_token"]
    client.post("/auth/reset-password", json={"token": reset_token, "new_password": "brand-new-pw"})

    resp = client.post("/auth/login", json={"email": "reset3@example.com", "password": "brand-new-pw"})

    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_reset_password_rejects_a_garbage_token(client):
    resp = client.post("/auth/reset-password", json={"token": "not-a-real-token", "new_password": "whatever123"})

    assert resp.status_code == 400


def test_reset_password_rejects_a_login_token_used_as_a_reset_token(client):
    """Login tokens and reset tokens are both JWTs - reset-password must check the `purpose` claim, not just the signature."""
    signup = client.post("/auth/signup", json={"email": "reset4@example.com", "password": "original-pw"})
    login_token = signup.json()["access_token"]

    resp = client.post("/auth/reset-password", json={"token": login_token, "new_password": "whatever123"})

    assert resp.status_code == 400


def test_reset_password_rejects_reuse_after_the_password_already_changed(client):
    """A reset token is single-use: it must not work again once it's already been redeemed."""
    client.post("/auth/signup", json={"email": "reset5@example.com", "password": "original-pw"})
    reset_token = client.post("/auth/forgot-password", json={"email": "reset5@example.com"}).json()["reset_token"]
    client.post("/auth/reset-password", json={"token": reset_token, "new_password": "brand-new-pw"})

    resp = client.post("/auth/reset-password", json={"token": reset_token, "new_password": "yet-another-pw"})

    assert resp.status_code == 400
