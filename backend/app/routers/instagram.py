"""
Endpoints for the Instagram Graph API integration. These just call the
service layer (app/services/instagram_client.py) and expose the result
over HTTP.

Auth is optional here (get_current_user_optional): if the request carries
a valid JWT for a user who has connected their own Instagram account, that
user's token is used, so these routes reflect *their* account. With no
auth (or a user who hasn't connected), they fall back to the shared
IG_ACCESS_TOKEN from .env, which is what lets `curl` or a browser hit
these directly to confirm the credentials in backend/.env work.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.models import User
from app.routers.auth import get_current_user_optional
from app.services.instagram_client import (
    InstagramAPIError,
    get_audience_demographics,
    get_profile,
    get_recent_media,
    resolve_access_token,
)

router = APIRouter(prefix="/instagram", tags=["instagram"])


@router.get("/profile")
def profile(user: User | None = Depends(get_current_user_optional)):
    try:
        return get_profile(access_token=resolve_access_token(user))
    except InstagramAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/media")
def media(user: User | None = Depends(get_current_user_optional)):
    try:
        return get_recent_media(access_token=resolve_access_token(user))
    except InstagramAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/audience")
def audience(user: User | None = Depends(get_current_user_optional)):
    """
    Unlike the other routes, this never raises a 502 - follower
    demographics fail or return empty for lots of legitimate reasons
    (account too small, not enough recent activity), so the frontend
    always gets a well-formed (possibly empty) structure to render.
    """
    try:
        return get_audience_demographics(access_token=resolve_access_token(user))
    except InstagramAPIError:
        return {"age": [], "gender": [], "city": [], "country": []}
