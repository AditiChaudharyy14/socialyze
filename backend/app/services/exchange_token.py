"""
One-time helper: trades your short-lived IG_ACCESS_TOKEN (expires in
~1 hour) for a long-lived one (lasts ~60 days).

Run it from the backend/ folder with:

    python -m app.services.exchange_token

Then copy the printed token into IG_ACCESS_TOKEN in backend/.env.
It only prints the result - it does not edit .env for you, since that
file holds secrets you may want to review before overwriting.
"""
import requests

from app.config import IG_APP_SECRET, IG_ACCESS_TOKEN

# Instagram Login's long-lived token exchange is served from this unversioned
# endpoint - distinct from the versioned graph.instagram.com/{version} host
# used for regular API calls.
IG_TOKEN_EXCHANGE_URL = "https://graph.instagram.com/access_token"


def exchange_for_long_lived_token(short_lived_token: str) -> dict:
    response = requests.get(
        IG_TOKEN_EXCHANGE_URL,
        params={
            "grant_type": "ig_exchange_token",
            "client_secret": IG_APP_SECRET,
            "access_token": short_lived_token,
        },
        timeout=10,
    )
    data = response.json()

    if response.status_code != 200 or "error" in data:
        message = data.get("error", {}).get("message", response.text)
        raise RuntimeError(f"Token exchange failed: {message}")

    return data


if __name__ == "__main__":
    result = exchange_for_long_lived_token(IG_ACCESS_TOKEN)
    expires_in_days = result.get("expires_in", 0) / 86400

    print("Long-lived access token:")
    print(result["access_token"])
    print(f"\nExpires in ~{expires_in_days:.0f} days.")
    print("Copy the token above into IG_ACCESS_TOKEN in backend/.env")
