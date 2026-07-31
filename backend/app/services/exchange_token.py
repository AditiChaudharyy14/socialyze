"""
Instagram access-token helper. Two things you can run from the backend/
folder:

    python -m app.services.exchange_token
        Exchanges the short-lived IG_ACCESS_TOKEN currently sitting in .env
        for a long-lived one (~60 days).

    python -m app.services.exchange_token --refresh
        Refreshes the long-lived IG_ACCESS_TOKEN in .env before it expires.
        Meta rejects refresh requests for tokens that are already expired,
        same as exchange - refresh needs to run sometime before the ~60 day
        window is up (Meta also requires the token be at least 24h old).

Either mode re-reads .env straight off disk right before making the
request, so pasting a fresh short-lived token into .env and immediately
re-running always picks up that value - nothing is cached from
app.config's module-level constants, which are only snapshotted once at
import time and can go stale (e.g. under uvicorn --reload, or if this
script is imported into a long-lived process instead of run standalone).

Neither mode edits .env for you - it only prints the result so you can
review the secret before pasting it in.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

import requests
from dotenv import dotenv_values

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# Instagram Login's token exchange/refresh endpoints are served from this
# unversioned host - distinct from the versioned graph.instagram.com/{version}
# host used for regular API calls.
IG_TOKEN_EXCHANGE_URL = "https://graph.instagram.com/access_token"
IG_TOKEN_REFRESH_URL = "https://graph.instagram.com/refresh_access_token"


class TokenExpiredError(RuntimeError):
    pass


def read_env_fresh() -> dict:
    if not ENV_PATH.exists():
        raise RuntimeError(f".env not found at {ENV_PATH}")
    return dotenv_values(ENV_PATH)


def _request(url: str, params: dict) -> dict:
    response = requests.get(url, params=params, timeout=10)
    data = response.json()

    if response.status_code != 200 or "error" in data:
        error = data.get("error", {})
        message = error.get("message", response.text)
        expired_signals = ("expired", "session key invalid", "invalid oauth access token")
        if error.get("code") == 190 or any(s in message.lower() for s in expired_signals):
            raise TokenExpiredError(
                "The token in .env has already expired or is invalid, so Instagram "
                "rejected the request outright. Short-lived tokens are only good for "
                "about an hour - generate a fresh one, paste it into IG_ACCESS_TOKEN "
                "in .env, and re-run this script right away.\n"
                f"Instagram said: {message}"
            )
        raise RuntimeError(f"Token request failed: {message}")

    return data


def exchange_for_long_lived_token(short_lived_token: str, app_secret: str) -> dict:
    return _request(
        IG_TOKEN_EXCHANGE_URL,
        {
            "grant_type": "ig_exchange_token",
            "client_secret": app_secret,
            "access_token": short_lived_token,
        },
    )


def refresh_long_lived_token(long_lived_token: str) -> dict:
    return _request(
        IG_TOKEN_REFRESH_URL,
        {
            "grant_type": "ig_refresh_token",
            "access_token": long_lived_token,
        },
    )


def _print_result(result: dict) -> None:
    expires_in = result.get("expires_in", 0)
    expiry = datetime.now() + timedelta(seconds=expires_in)

    print("Access token:")
    print(result["access_token"])
    print(f"\nExpires in ~{expires_in / 86400:.0f} days (around {expiry:%Y-%m-%d %H:%M} local time).")
    print("Copy the token above into IG_ACCESS_TOKEN in backend/.env")


if __name__ == "__main__":
    env = read_env_fresh()
    app_secret = env.get("IG_APP_SECRET")
    access_token = env.get("IG_ACCESS_TOKEN")

    if not app_secret or not access_token:
        sys.exit("IG_APP_SECRET and IG_ACCESS_TOKEN must both be set in .env")

    try:
        if "--refresh" in sys.argv:
            result = refresh_long_lived_token(access_token)
        else:
            result = exchange_for_long_lived_token(access_token, app_secret)
    except TokenExpiredError as exc:
        sys.exit(str(exc))

    _print_result(result)
