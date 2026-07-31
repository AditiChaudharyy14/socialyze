"""
OAuth flow that lets a logged-in user connect their own Instagram
Business/Creator account, instead of the app running on the single
shared IG_ACCESS_TOKEN from .env.

Flow:
  1. Frontend calls GET /connect/instagram/start (with the user's JWT).
     We build the Instagram authorization URL and hand it back as JSON;
     the frontend redirects the browser there itself.
  2. The user approves access on instagram.com. Instagram redirects the
     browser to REDIRECT_URI with `code` and `state` in the query string.
  3. REDIRECT_URI points at a *frontend* route (e.g. /connect/callback),
     not this backend directly. That's deliberate: Instagram's redirect
     is a plain top-level browser navigation with no custom headers, so
     it can't carry an Authorization bearer token - meaning a backend URL
     as the direct redirect target could never satisfy "protected by
     get_current_user". The frontend page reads `code`/`state` out of the
     URL and calls GET /connect/instagram/callback itself, as an
     authenticated fetch, which is what actually exchanges the code.
  4. `state` is a short-lived, purpose-scoped JWT (see _create_state_token)
     minted in step 1 and echoed back by Instagram unchanged. The callback
     verifies it matches the currently logged-in user before exchanging
     the code, so a code obtained via one person's OAuth attempt can't be
     replayed against a different logged-in session (OAuth login CSRF).

POST /connect/instagram/manual skips all of the above for local dev,
where registering OAuth redirect URIs is often more friction than it's
worth: paste a token (e.g. from the Graph API Explorer) directly and it's
validated + stored the same way a real callback would.

Either path ends the same way: the resulting token is validated against
the Graph API and saved onto the current user's row, which is what
app.services.instagram_client.resolve_access_token() then picks up ahead
of the shared .env fallback.
"""
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests
from fastapi import APIRouter, Depends, HTTPException
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import IG_APP_ID, IG_APP_SECRET, JWT_ALGORITHM, JWT_SECRET, REDIRECT_URI
from app.database import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.services.exchange_token import TokenExpiredError, exchange_for_long_lived_token
from app.services.instagram_client import InstagramAPIError, get_profile

router = APIRouter(prefix="/connect/instagram", tags=["connect"])

AUTHORIZE_URL = "https://www.instagram.com/oauth/authorize"
# Code-for-token exchange for Instagram API with Instagram Login is served
# from this host - distinct from graph.instagram.com used everywhere else.
CODE_EXCHANGE_URL = "https://api.instagram.com/oauth/access_token"
SCOPES = "instagram_business_basic,instagram_business_manage_insights"
STATE_EXPIRE_MINUTES = 10


class AuthorizeUrlResponse(BaseModel):
    authorize_url: str


class ManualConnectRequest(BaseModel):
    access_token: str


class ConnectionResponse(BaseModel):
    connected: bool = True
    ig_user_id: str | None
    ig_username: str | None


class ConnectionStatusResponse(BaseModel):
    connected: bool
    ig_username: str | None


def _create_state_token(email: str) -> str:
    """
    A separate, short-lived, purpose-scoped token - NOT app.services.auth's
    create_access_token(). That one is a 7-day login credential; embedding
    it in a URL that gets sent to Instagram and back (and can land in
    server logs, browser history, a Referer header) would let anyone who
    sees it use it to authenticate as this user. This token can only ever
    be checked against `purpose == "ig_connect"`, so it's useless for that.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=STATE_EXPIRE_MINUTES)
    payload = {"sub": email, "purpose": "ig_connect", "exp": expire}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _verify_state_token(state: str, expected_email: str) -> None:
    try:
        payload = jwt.decode(state, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=400, detail="Connection request expired or invalid - please try again."
        ) from exc

    if payload.get("purpose") != "ig_connect" or payload.get("sub") != expected_email:
        raise HTTPException(
            status_code=400,
            detail="This connection attempt doesn't match the logged-in user - please try again.",
        )


def _require_oauth_config() -> None:
    if not IG_APP_ID or not IG_APP_SECRET or not REDIRECT_URI:
        raise HTTPException(
            status_code=500,
            detail="IG_APP_ID, IG_APP_SECRET, and REDIRECT_URI must be set in .env",
        )


def _exchange_code_for_short_lived_token(code: str) -> str:
    response = requests.post(
        CODE_EXCHANGE_URL,
        data={
            "client_id": IG_APP_ID,
            "client_secret": IG_APP_SECRET,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "code": code,
        },
        timeout=10,
    )
    data = response.json()

    if response.status_code != 200 or "access_token" not in data:
        message = data.get("error_message") or data.get("error", {}).get("message") or response.text
        raise HTTPException(status_code=502, detail=f"Instagram code exchange failed: {message}")

    return data["access_token"]


def _exchange_for_long_lived_token(short_lived_token: str) -> str:
    try:
        result = exchange_for_long_lived_token(short_lived_token, IG_APP_SECRET)
    except TokenExpiredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return result["access_token"]


def _save_connection(db: Session, user: User, access_token: str) -> User:
    try:
        profile = get_profile(access_token=access_token)
    except InstagramAPIError as exc:
        raise HTTPException(
            status_code=400, detail=f"Could not verify that Instagram token: {exc}"
        ) from exc

    user.ig_access_token = access_token
    user.ig_user_id = str(profile.get("user_id", "")) or None
    user.ig_username = profile.get("username")
    db.commit()
    db.refresh(user)
    return user


@router.get("/start", response_model=AuthorizeUrlResponse)
def start(user: User = Depends(get_current_user)):
    _require_oauth_config()

    params = {
        "client_id": IG_APP_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPES,
        "state": _create_state_token(user.email),
    }
    return AuthorizeUrlResponse(authorize_url=f"{AUTHORIZE_URL}?{urlencode(params)}")


@router.get("/callback", response_model=ConnectionResponse)
def callback(
    code: str,
    state: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_oauth_config()
    _verify_state_token(state, user.email)

    short_lived_token = _exchange_code_for_short_lived_token(code)
    long_lived_token = _exchange_for_long_lived_token(short_lived_token)
    user = _save_connection(db, user, long_lived_token)

    return ConnectionResponse(ig_user_id=user.ig_user_id, ig_username=user.ig_username)


@router.post("/manual", response_model=ConnectionResponse)
def manual(
    body: ManualConnectRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = _save_connection(db, user, body.access_token.strip())
    return ConnectionResponse(ig_user_id=user.ig_user_id, ig_username=user.ig_username)


@router.get("/status", response_model=ConnectionStatusResponse)
def status(user: User = Depends(get_current_user)):
    return ConnectionStatusResponse(connected=bool(user.ig_access_token), ig_username=user.ig_username)
