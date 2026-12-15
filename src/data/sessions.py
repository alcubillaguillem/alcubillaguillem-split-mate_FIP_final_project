"""SQL for the sessions table: one row per signed-in browser (or MCP token)."""
from datetime import datetime

from sqlalchemy import text

from src.data.database import engine


def create(session_id: str, user_id: int, expires_at: datetime) -> None:
    with engine().begin() as conn:
        conn.execute(
            text("INSERT INTO sessions (id, user_id, expires_at) VALUES (:id, :u, :x)"),
            {"id": session_id, "u": user_id, "x": expires_at},
        )


def user_id_for(session_id: str) -> int | None:
    with engine().connect() as conn:
        return conn.execute(
            text("SELECT user_id FROM sessions WHERE id = :id AND expires_at > now()"), {"id": session_id}
        ).scalar_one_or_none()


def delete(session_id: str) -> None:
    with engine().begin() as conn:
        conn.execute(text("DELETE FROM sessions WHERE id = :id"), {"id": session_id})


def count() -> int:
    with engine().connect() as conn:
        return conn.execute(text("SELECT count(*) FROM sessions")).scalar_one()
