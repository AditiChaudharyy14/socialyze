"""
Loads Instagram Graph API credentials from backend/.env into plain
variables that the rest of the app imports.

Keeping this in one place means every other module does
`from app.config import IG_ACCESS_TOKEN` instead of re-reading the
environment itself.
"""
from dotenv import load_dotenv
import os

load_dotenv()

IG_APP_ID = os.getenv("IG_APP_ID")
IG_APP_SECRET = os.getenv("IG_APP_SECRET")
IG_USER_ID = os.getenv("IG_USER_ID")
IG_ACCESS_TOKEN = os.getenv("IG_ACCESS_TOKEN")

# Where Instagram redirects back to after a user approves the OAuth consent
# screen in app.routers.connect. This must be a URL registered with the IG
# app AND must point at the frontend (not this backend) - see the docstring
# at the top of app/routers/connect.py for why.
REDIRECT_URI = os.getenv("REDIRECT_URI")

# Bump this in one place when Meta deprecates the current version.
IG_GRAPH_API_VERSION = "v25.0"
# Instagram API with Instagram Login serves the Instagram host, not graph.facebook.com.
IG_GRAPH_API_BASE_URL = f"https://graph.instagram.com/{IG_GRAPH_API_VERSION}"

# Signs/verifies login JWTs (app.services.auth). Must be set in .env - there's
# no safe default, since anyone who reads a default from source could forge
# tokens for any user.
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# How long a /auth/forgot-password token stays valid. Short-lived since,
# unlike the login token above, it grants the ability to set a new password.
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES = 30
