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

# Bump this in one place when Meta deprecates the current version.
IG_GRAPH_API_VERSION = "v25.0"
# Instagram API with Instagram Login serves the Instagram host, not graph.facebook.com.
IG_GRAPH_API_BASE_URL = f"https://graph.instagram.com/{IG_GRAPH_API_VERSION}"
