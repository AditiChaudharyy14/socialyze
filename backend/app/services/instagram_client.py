"""
Thin wrapper around the Instagram Graph API.

Every call is a plain HTTPS GET to graph.instagram.com with an access
token attached as a query param - no SDK involved, just `requests`.

Each public function takes an optional `access_token` override. Callers
that have a logged-in, connected user (see app.routers.connect) pass that
user's own stored token via resolve_access_token() so requests hit their
account; callers with no user context (background jobs, the /instagram
test routes with no auth) omit it and fall back to the shared
IG_ACCESS_TOKEN from .env, same as before per-user connections existed.
"""
import requests

from app.config import IG_GRAPH_API_BASE_URL, IG_ACCESS_TOKEN


class InstagramAPIError(Exception):
    """Raised whenever the Graph API call fails or returns an error payload."""


def resolve_access_token(user) -> str | None:
    """
    Picks the token a request should use: the connected user's own token
    if they have one, otherwise the shared .env fallback. `user` may be
    None (no one logged in / no auth on this route).
    """
    if user is not None and user.ig_access_token:
        return user.ig_access_token
    return IG_ACCESS_TOKEN


def _get(path: str, params: dict, access_token: str | None = None) -> dict:
    """
    Shared request helper: attaches the access token, calls the API,
    and turns any failure (network error, timeout, or Graph API error
    payload) into an InstagramAPIError so callers only need one except clause.
    """
    url = f"{IG_GRAPH_API_BASE_URL}/{path}"
    params = {**params, "access_token": access_token or IG_ACCESS_TOKEN}

    try:
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException as exc:
        raise InstagramAPIError(f"Could not reach Instagram Graph API: {exc}") from exc

    data = response.json()

    if response.status_code != 200 or "error" in data:
        message = data.get("error", {}).get("message", response.text)
        raise InstagramAPIError(f"Instagram Graph API error: {message}")

    return data


def get_profile(access_token: str | None = None) -> dict:
    """Returns user_id, username, followers_count, and media_count for the connected account."""
    return _get(
        "me", {"fields": "user_id,username,followers_count,media_count"}, access_token
    )


def get_recent_media(limit: int = 25, access_token: str | None = None) -> list[dict]:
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
        access_token,
    )
    return data.get("data", [])


AUDIENCE_DIMENSIONS = ["age", "gender", "city", "country"]


def _empty_audience() -> dict:
    return {dimension: [] for dimension in AUDIENCE_DIMENSIONS}


def _parse_demographics_response(data: dict) -> dict:
    """
    Normalizes a follower_demographics response into
    {dimension: [{"key": ..., "value": ...}]}. Each breakdown entry
    reports its own dimension_keys, so this works whether the response
    covers one dimension (a single-breakdown fallback call) or all four
    (the combined call).
    """
    result = _empty_audience()
    entries = data.get("data", [])
    if not entries:
        return result

    breakdowns = entries[0].get("total_value", {}).get("breakdowns", [])
    for breakdown in breakdowns:
        keys = breakdown.get("dimension_keys") or []
        if not keys:
            continue
        dimension = keys[0]
        if dimension not in result:
            continue
        for row in breakdown.get("results", []):
            values = row.get("dimension_values") or []
            if not values:
                continue
            result[dimension].append({"key": values[0], "value": row.get("value", 0)})
    return result


def get_audience_demographics(access_token: str | None = None) -> dict:
    """
    Returns follower demographics (age, gender, city, country) for the
    connected account via me/insights?metric=follower_demographics.
    Instagram only serves this metric for accounts with enough followers/
    activity, so a combined breakdown=age,gender,city,country call is
    tried first, then each dimension is requested separately if that
    fails - a dimension that still errors out (or the account not
    qualifying at all) just comes back as an empty list rather than
    raising, so callers always get a well-formed structure.
    """
    base_params = {
        "metric": "follower_demographics",
        "period": "lifetime",
        "timeframe": "this_month",
    }

    try:
        data = _get(
            "me/insights",
            {**base_params, "breakdown": ",".join(AUDIENCE_DIMENSIONS)},
            access_token,
        )
        return _parse_demographics_response(data)
    except InstagramAPIError:
        pass

    merged = _empty_audience()
    for dimension in AUDIENCE_DIMENSIONS:
        try:
            data = _get("me/insights", {**base_params, "breakdown": dimension}, access_token)
        except InstagramAPIError:
            continue
        merged[dimension] = _parse_demographics_response(data)[dimension]
    return merged
