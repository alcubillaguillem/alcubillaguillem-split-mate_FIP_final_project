"""Tests run against their own PostgreSQL, never the development database.

TEST_DATABASE_URL (for example a Neon branch called "test") is used when it is set; otherwise pgserver
starts a throwaway local PostgreSQL in a temporary folder. Every test starts from a fresh schema with the seed.
"""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from src.data import database

LUCIA, MARCO, ANA = 1, 2, 3  # seeded users, see migrations/002_seed.sql
PISO, LISBON, DINNER = 1, 2, 3  # seeded groups: a flat, a trip, a flat without Lucía
PASSWORD = "splitmate-demo"


@pytest.fixture(scope="session")
def test_db_url():
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        yield url
        return
    import pgserver
    server = pgserver.get_server(tempfile.mkdtemp(prefix="splitmate-test-"), cleanup_mode="stop")
    yield server.get_uri()


@pytest.fixture(scope="session")
def migrated(test_db_url):
    engine = database.configure(test_db_url)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    database.run_migrations()
    return engine


@pytest.fixture(autouse=True)
def fresh_db(migrated):
    """Empty every table and load the seed again, so each test starts from the same data."""
    with migrated.begin() as conn:
        conn.execute(text("TRUNCATE users, groups, memberships, sessions, expenses, expense_shares, invites RESTART IDENTITY CASCADE"))
        for seed in sorted(database.MIGRATIONS.glob("*_seed*.sql")):  # 002_seed.sql, 005_seed_kinds.sql
            conn.exec_driver_sql(seed.read_text(encoding="utf-8"))
    yield


@pytest.fixture
def client():
    from src.main import app
    with TestClient(app) as c:
        yield c


def sign_in(client, email="lucia@splitmate.test", password=PASSWORD):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response


def count(table: str) -> int:
    with database.engine().connect() as conn:
        return conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def user(user_id: int) -> dict:
    from src.data import users
    return users.by_id(user_id)
