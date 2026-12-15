"""Who is calling: read the session cookie and ask the auth service."""
from fastapi import Request

from src.services import auth_service

COOKIE = "splitmate_session"


def current_user(request: Request) -> dict:
    """FastAPI dependency for API routes: 401 when there is no valid session."""
    return auth_service.user_for_session(request.cookies.get(COOKIE))
