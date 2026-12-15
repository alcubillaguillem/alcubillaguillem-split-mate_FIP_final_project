"""The one place that knows how to reach PostgreSQL, and the migration runner."""
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src import config

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"

_engine: Engine | None = None


def _sqlalchemy_url(url: str) -> str:
    # Neon gives postgres:// or postgresql://; SQLAlchemy needs the driver name.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def configure(url: str) -> Engine:
    global _engine
    _engine = create_engine(_sqlalchemy_url(url), pool_pre_ping=True)
    return _engine


def engine() -> Engine:
    if _engine is None:
        url = config.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL is not set: add it to .env")
        configure(url)
    return _engine


def run_migrations() -> list[str]:
    """Apply every migrations/NNN_*.sql that has not run yet, in order. Returns the names applied."""
    applied = []
    with engine().begin() as conn:
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"))
        done = {row[0] for row in conn.execute(text("SELECT name FROM schema_migrations"))}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name in done:
                continue
            conn.exec_driver_sql(path.read_text(encoding="utf-8"))
            conn.execute(text("INSERT INTO schema_migrations (name) VALUES (:n)"), {"n": path.name})
            applied.append(path.name)
    return applied


def ping() -> bool:
    try:
        with engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
