"""Sign-in rules: local accounts, sessions, and linking a Google account to one person."""
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt

from src.data import sessions, users
from src.errors import Conflict, Forbidden, Invalid, NotSignedIn

SESSION_DAYS = 30
WRONG_LOGIN = "Wrong email or password"


def normalise_email(email: str) -> str:
    return (email or "").strip().lower()


def _new_session(user_id: int) -> str:
    session_id = secrets.token_urlsafe(32)
    sessions.create(session_id, user_id, datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS))
    return session_id


def register(email: str, password: str) -> tuple[dict, str]:
    """Create a local account and sign it in. Returns (user, session id)."""
    email = normalise_email(email)
    if "@" not in email or "." not in email.split("@")[-1]:
        raise Invalid("Enter a valid e-mail address")
    if len(password or "") < 8:
        raise Invalid("The password needs at least 8 characters")
    if users.by_email(email):
        raise Conflict("An account with that e-mail already exists")
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = users.create(email, password_hash)
    return user, _new_session(user["id"])


def login(email: str, password: str) -> tuple[dict, str]:
    """Check the password. A wrong one creates no session."""
    user = users.by_email(normalise_email(email))
    if not user or not user["password_hash"]:
        raise NotSignedIn(WRONG_LOGIN)
    if not bcrypt.checkpw((password or "").encode(), user["password_hash"].encode()):
        raise NotSignedIn(WRONG_LOGIN)
    return user, _new_session(user["id"])


def logout(session_id: str | None) -> None:
    if session_id:
        sessions.delete(session_id)


def user_for_session(session_id: str | None) -> dict:
    """Who is calling. Raises 401 when there is no valid session."""
    user_id = sessions.user_id_for(session_id) if session_id else None
    user = users.by_id(user_id) if user_id else None
    if not user:
        raise NotSignedIn("Sign in first")
    return user


def google_sign_in(sub: str, email: str, email_verified: bool) -> tuple[dict, str]:
    """One person, one account: match on Google's id, then link on e-mail only if Google verified it."""
    user = users.by_google_sub(sub)
    if user:
        return user, _new_session(user["id"])
    email = normalise_email(email)
    existing = users.by_email(email)
    if existing:
        if not email_verified:
            raise Forbidden("Google has not verified this e-mail, so it cannot be linked to an existing account")
        users.link_google(existing["id"], sub)
        return existing, _new_session(existing["id"])
    user = users.create(email, None, google_sub=sub)
    return user, _new_session(user["id"])
