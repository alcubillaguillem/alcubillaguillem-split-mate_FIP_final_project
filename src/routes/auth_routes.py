"""Sign-in routes. They read the request, call auth_service and set or clear the cookie; no rules here."""
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from src import config, google_client
from src.deps import COOKIE, current_user
from src.errors import AppError
from src.services import auth_service

router = APIRouter()
OAUTH_COOKIE = "splitmate_google"


class Credentials(BaseModel):
    email: str = ""
    password: str = ""


def _set_session(response: Response, session_id: str) -> None:
    response.set_cookie(COOKIE, session_id, max_age=auth_service.SESSION_DAYS * 86400, httponly=True,
                        samesite="lax", secure=config.cookies_secure(), path="/")


def _public(user: dict) -> dict:
    return {"id": user["id"], "email": user["email"], "has_password": bool(user["password_hash"])}


@router.post("/api/auth/register", status_code=201)
def register(body: Credentials, response: Response):
    user, session_id = auth_service.register(body.email, body.password)
    _set_session(response, session_id)
    return _public(user)


@router.post("/api/auth/login")
def login(body: Credentials, response: Response):
    user, session_id = auth_service.login(body.email, body.password)
    _set_session(response, session_id)
    return _public(user)


@router.post("/api/auth/logout", status_code=204)
def logout(request: Request, response: Response):
    auth_service.logout(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")


@router.get("/api/auth/me")
def me(user: dict = Depends(current_user)):
    return _public(user)


def safe_next(path: str) -> str:
    """Only a path on this site, so a link cannot send someone to another site after sign-in."""
    ok = path.startswith("/") and not path.startswith("//") and "\\" not in path
    return path if ok else "/home"


@router.get("/auth/google/start")
def google_start(next: str = "/home"):
    if not google_client.is_configured():
        return RedirectResponse("/login?error=google-off", status_code=303)
    url, state, verifier = google_client.start()
    response = RedirectResponse(url, status_code=303)
    # state, verifier and where to go afterwards, kept for 10 minutes. state and verifier contain no ".".
    response.set_cookie(OAUTH_COOKIE, f"{state}.{verifier}.{safe_next(next)}", max_age=600, httponly=True,
                        samesite="lax", secure=config.cookies_secure(), path="/auth/google")
    return response


@router.get("/auth/google/callback")
def google_callback(request: Request, code: str = "", state: str = ""):
    saved_state, _, rest = (request.cookies.get(OAUTH_COOKIE) or "").partition(".")
    verifier, _, next_path = rest.partition(".")
    if not code or not saved_state or state != saved_state:
        return RedirectResponse("/login?error=google", status_code=303)
    try:
        profile = google_client.fetch_profile(code, verifier)
        user, session_id = auth_service.google_sign_in(profile["sub"], profile["email"], profile["email_verified"])
    except AppError:
        return RedirectResponse("/login?error=google-unverified", status_code=303)
    except Exception:
        return RedirectResponse("/login?error=google", status_code=303)
    response = RedirectResponse(safe_next(next_path), status_code=303)
    response.delete_cookie(OAUTH_COOKIE, path="/auth/google")
    _set_session(response, session_id)
    return response
