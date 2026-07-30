"""
Thin wrapper around the Instagram Graph API for the single connected
account configured in backend/.env.

Every call is a plain HTTPS GET to graph.instagram.com with the access
token attached as a query param - no SDK involved, just `requests`.
"""
import requests

from app.config import IG_GRAPH_API_BASE_URL, IG_ACCESS_TOKEN


class InstagramAPIError(Exception):
    """Raised whenever the Graph API call fails or returns an error payload."""


def _get(path: str, params: dict) -> dict:
    """
    Shared request helper: attaches the access token, calls the API,
    and turns any failure (network error, timeout, or Graph API error
    payload) into an InstagramAPIError so callers only need one except clause.
    """
    url = f"{IG_GRAPH_API_BASE_URL}/{path}"
    params = {**params, "access_token": IG_ACCESS_TOKEN}

    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException as exc:
        raise InstagramAPIError(f"Could not reach Instagram Graph API: {exc}") from exc

    data = response.json()

    if response.status_code != 200 or "error" in data:
        message = data.get("error", {}).get("message", response.text)
        raise InstagramAPIError(f"Instagram Graph API error: {message}")

    return data


def get_profile() -> dict:
    """Returns user_id, username, followers_count, and media_count for the connected account."""
    return _get("me", {"fields": "user_id,username,followers_count,media_count"})


def get_recent_media(limit: int = 25) -> list[dict]:
    """
    Returns the account's most recent posts (id, media_type, timestamp,
    like_count, comments_count, caption), newest first.
    """
    data = _get(
        "me/media",
        {
            "fields": "id,media_type,timestamp,like_count,comments_count,caption",
            "limit": limit,
        },
    )
    return data.get("data", [])
