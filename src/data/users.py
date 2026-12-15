"""SQL for the users table."""
from sqlalchemy import text

from src.data.database import engine

COLUMNS = "id, email, password_hash, google_sub"


def _one(sql: str, params: dict) -> dict | None:
    with engine().connect() as conn:
        row = conn.execute(text(sql), params).mappings().first()
    return dict(row) if row else None


def by_id(user_id: int) -> dict | None:
    return _one(f"SELECT {COLUMNS} FROM users WHERE id = :id", {"id": user_id})


def by_email(email: str) -> dict | None:
    return _one(f"SELECT {COLUMNS} FROM users WHERE email = :email", {"email": email})


def by_google_sub(sub: str) -> dict | None:
    return _one(f"SELECT {COLUMNS} FROM users WHERE google_sub = :sub", {"sub": sub})


def create(email: str, password_hash: str | None, google_sub: str | None = None) -> dict:
    with engine().begin() as conn:
        row = conn.execute(
            text(f"INSERT INTO users (email, password_hash, google_sub) VALUES (:e, :p, :g) RETURNING {COLUMNS}"),
            {"e": email, "p": password_hash, "g": google_sub},
        ).mappings().one()
    return dict(row)


def link_google(user_id: int, sub: str) -> None:
    with engine().begin() as conn:
        conn.execute(text("UPDATE users SET google_sub = :sub WHERE id = :id"), {"sub": sub, "id": user_id})


def count() -> int:
    with engine().connect() as conn:
        return conn.execute(text("SELECT count(*) FROM users")).scalar_one()
