"""
Test endpoints for the Instagram Graph API integration. These just call
the service layer (app/services/instagram_client.py) and expose the
result over HTTP so you can hit them from a browser or curl to confirm
the credentials in backend/.env actually work.
"""
from fastapi import APIRouter, HTTPException

from app.services.instagram_client import (
    InstagramAPIError,
    get_audience_demographics,
    get_profile,
    get_recent_media,
)

router = APIRouter(prefix="/instagram", tags=["instagram"])


@router.get("/profile")
def profile():
    try:
        return get_profile()
    except InstagramAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/media")
def media():
    try:
        return get_recent_media()
    except InstagramAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/audience")
def audience():
    """
    Unlike the other routes, this never raises a 502 - follower
    demographics fail or return empty for lots of legitimate reasons
    (account too small, not enough recent activity), so the frontend
    always gets a well-formed (possibly empty) structure to render.
    """
    try:
        return get_audience_demographics()
    except InstagramAPIError:
        return {"age": [], "gender": [], "city": [], "country": []}
