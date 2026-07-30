"""
Test endpoints for the Instagram Graph API integration. These just call
the service layer (app/services/instagram_client.py) and expose the
result over HTTP so you can hit them from a browser or curl to confirm
the credentials in backend/.env actually work.
"""
from fastapi import APIRouter, HTTPException

from app.services.instagram_client import InstagramAPIError, get_profile, get_recent_media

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
