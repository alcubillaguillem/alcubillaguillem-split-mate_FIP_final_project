"""Sign in with Google: the authorization-code flow with state and PKCE, run on the server.

Only talks to Google. What to do with the answer (link, create, refuse) is decided in auth_service.
"""
import base64
import hashlib
import secrets
from urllib.parse import urlencode

import httpx

from src import config

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


def redirect_uri() -> str:
    return config.public_base_url() + "/auth/google/callback"


def is_configured() -> bool:
    return bool(config.get("GOOGLE_CLIENT_ID") and config.get("GOOGLE_CLIENT_SECRET"))


def start() -> tuple[str, str, str]:
    """Returns (url to send the browser to, state, code_verifier). State and verifier go in a short-lived cookie."""
    state = secrets.token_urlsafe(24)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params = {
        "client_id": config.get("GOOGLE_CLIENT_ID"),
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": "openid email",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return AUTH_URL + "?" + urlencode(params), state, verifier


def fetch_profile(code: str, verifier: str, transport: httpx.BaseTransport | None = None) -> dict:
    """Swap the code for a token, then ask who signed in. Returns {"sub", "email", "email_verified"}."""
    with httpx.Client(timeout=10, transport=transport) as http:
        token = http.post(TOKEN_URL, data={
            "code": code,
            "client_id": config.get("GOOGLE_CLIENT_ID"),
            "client_secret": config.get("GOOGLE_CLIENT_SECRET"),
            "redirect_uri": redirect_uri(),
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        })
        token.raise_for_status()
        info = http.get(USERINFO_URL, headers={"Authorization": "Bearer " + token.json()["access_token"]})
        info.raise_for_status()
    profile = info.json()
    return {"sub": profile["sub"], "email": profile.get("email", ""), "email_verified": profile.get("email_verified") is True}
