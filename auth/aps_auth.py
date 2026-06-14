"""
APS 2-legged OAuth (client credentials).
All modules import get_token() from here.
"""

import os, time, requests
from dotenv import load_dotenv

load_dotenv()

_cache = {"token": None, "expires_at": 0}

APS_AUTH_URL = "https://developer.api.autodesk.com/authentication/v2/token"

# Scopes needed across all modules
SCOPES = " ".join([
    "data:read",
    "data:write",
    "data:create",
    "account:read",
])


def get_token() -> str:
    """Return a valid APS access token, refreshing if within 60s of expiry."""
    if time.time() < _cache["expires_at"] - 60:
        return _cache["token"]

    resp = requests.post(
        APS_AUTH_URL,
        data={
            "grant_type": "client_credentials",
            "scope": SCOPES,
        },
        auth=(os.environ["APS_CLIENT_ID"], os.environ["APS_CLIENT_SECRET"]),
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    _cache["token"] = data["access_token"]
    _cache["expires_at"] = time.time() + data["expires_in"]
    return _cache["token"]


def headers() -> dict:
    return {"Authorization": f"Bearer {get_token()}", "Content-Type": "application/json"}
