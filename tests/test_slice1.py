"""Slice 1: sign-in and the list of my groups (AC-9, AC-10, AC-11, AC-12)."""
from sqlalchemy import text

from src.data import database
from tests.conftest import count, sign_in


def test_AC_9_without_a_session_groups_redirects_to_login_and_the_api_is_401(client):
    page = client.get("/groups", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/login"
    api = client.get("/api/groups")
    assert api.status_code == 401
    assert api.json() == {"error": "Sign in first"}


def test_AC_10_a_seeded_account_sees_only_its_own_groups_with_member_counts(client):
    sign_in(client)
    groups = client.get("/api/groups").json()
    assert [(g["name"], g["members"]) for g in groups] == [("Piso Ruzafa", 3), ("Trip to Lisbon", 2)]
    assert client.get("/groups").status_code == 200


def test_AC_11_a_wrong_password_is_refused_and_creates_no_session(client):
    before = count("sessions")
    response = client.post("/api/auth/login", json={"email": "lucia@splitmate.test", "password": "wrong-one"})
    assert response.status_code == 401
    assert response.json() == {"error": "Wrong email or password"}
    assert count("sessions") == before


def test_AC_11_an_unknown_email_gets_the_same_message(client):
    response = client.post("/api/auth/login", json={"email": "nobody@splitmate.test", "password": "whatever1"})
    assert response.json() == {"error": "Wrong email or password"}


def test_AC_12_deleting_a_membership_row_removes_the_group_from_my_list(client):
    sign_in(client)
    with database.engine().begin() as conn:
        conn.execute(text("DELETE FROM memberships WHERE user_id = 1 AND group_id = 2"))
    assert [g["name"] for g in client.get("/api/groups").json()] == ["Piso Ruzafa"]


def test_signing_out_deletes_the_session_row(client):
    sign_in(client)
    before = count("sessions")
    assert client.post("/api/auth/logout").status_code == 204
    assert count("sessions") == before - 1
    assert client.get("/api/groups").status_code == 401
    assert client.post("/api/auth/logout").status_code == 204  # signing out twice is harmless


def test_login_ignores_case_and_spaces_in_the_email(client):
    sign_in(client, email="  Lucia@SplitMate.test ")


def test_the_session_cookie_is_httponly(client):
    response = sign_in(client)
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_register_creates_an_account_signs_it_in_and_refuses_duplicates(client):
    response = client.post("/api/auth/register", json={"email": "new@splitmate.test", "password": "long-enough"})
    assert response.status_code == 201
    assert client.get("/api/auth/me").json()["email"] == "new@splitmate.test"
    again = client.post("/api/auth/register", json={"email": "NEW@splitmate.test", "password": "long-enough"})
    assert again.status_code == 409


def test_register_validates_email_and_password_length(client):
    assert client.post("/api/auth/register", json={"email": "not-an-email", "password": "long-enough"}).status_code == 422
    assert client.post("/api/auth/register", json={"email": "a@b.test", "password": "short"}).status_code == 422


def test_pages_and_health(client):
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200
    assert client.get("/health").json() == {"status": "ok", "db": "ok"}
    sign_in(client)
    assert client.get("/", follow_redirects=False).headers["location"] == "/groups"
    assert client.get("/groups/1").status_code == 200
    assert client.get("/groups/1/add").status_code == 200


def test_unknown_pages_and_bad_bodies_get_one_readable_sentence(client):
    assert client.get("/nothing-here").json() == {"error": "Page not found"}
    sign_in(client)
    response = client.post("/api/groups", content="{not json", headers={"content-type": "application/json"})
    assert response.status_code == 422
    assert "error" in response.json()
