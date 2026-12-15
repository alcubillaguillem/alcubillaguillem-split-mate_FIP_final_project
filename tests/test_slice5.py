"""Slice 5: flats and trips, the Home dashboard and invite links (AC-23, AC-24, AC-25, AC-26)."""
from datetime import date, timedelta

from src.data import database
from tests.conftest import ANA, DINNER, LISBON, LUCIA, MARCO, PISO, count, sign_in


def spend(client, group_id, cents, member_ids, days_ago=0, category="food"):
    response = client.post(f"/api/groups/{group_id}/expenses", json={
        "description": "Groceries", "amount_cents": cents, "date": (date.today() - timedelta(days=days_ago)).isoformat(),
        "category": category, "member_ids": member_ids})
    assert response.status_code == 201, response.text


def test_AC_23_a_group_is_a_flat_or_a_trip_and_each_tab_lists_its_own(client):
    sign_in(client)
    created = client.post("/api/groups", json={"name": "Porto weekend", "currency": "EUR", "kind": "trip"})
    assert created.status_code == 201 and created.json()["kind"] == "trip"
    kinds = {g["name"]: g["kind"] for g in client.get("/api/groups").json()}
    assert kinds == {"Piso Ruzafa": "flat", "Trip to Lisbon": "trip", "Porto weekend": "trip"}
    assert client.get("/groups?kind=trip").status_code == 200


def test_AC_23_any_other_kind_is_422_and_nothing_is_created(client):
    sign_in(client)
    before = count("groups")
    response = client.post("/api/groups", json={"name": "Office", "currency": "EUR", "kind": "office"})
    assert response.status_code == 422
    assert response.json() == {"error": "A group is a flat or a trip"}
    assert count("groups") == before


def test_AC_24_the_owner_shares_a_link_and_whoever_opens_it_joins(client):
    sign_in(client)  # Lucía owns the flat Piso Ruzafa... and Marco owns the dinner club, where Lucía is not
    sign_in(client, "marco@splitmate.test")
    link = client.post(f"/api/groups/{DINNER}/invite-link")
    assert link.status_code == 201
    url = link.json()["url"]
    assert url.startswith("http://localhost:3000/join/")
    token = url.rsplit("/", 1)[1]
    sign_in(client)
    assert client.get(f"/api/invites/{token}").json()["name"] == "Erasmus dinner club"
    joined = client.post(f"/api/invites/{token}/join")
    assert joined.status_code == 200 and joined.json()["id"] == DINNER
    assert "Erasmus dinner club" in [g["name"] for g in client.get("/api/groups").json()]
    again = client.post(f"/api/invites/{token}/join")  # already a member: nothing added
    assert again.status_code == 200
    assert count("memberships") == 8


def test_AC_24_only_the_owner_creates_a_link(client):
    sign_in(client, "marco@splitmate.test")  # member, not owner, of Piso Ruzafa
    assert client.post(f"/api/groups/{PISO}/invite-link").status_code == 403
    assert count("invites") == 0


def test_AC_24_an_unknown_or_expired_link_is_404_and_adds_nobody(client):
    sign_in(client, "marco@splitmate.test")
    token = client.post(f"/api/groups/{DINNER}/invite-link").json()["url"].rsplit("/", 1)[1]
    with database.engine().begin() as conn:
        conn.exec_driver_sql("UPDATE invites SET expires_at = now() - interval '1 minute'")
    sign_in(client)
    before = count("memberships")
    for bad in (token, "made-up"):
        response = client.post(f"/api/invites/{bad}/join")
        assert response.status_code == 404
        assert response.json() == {"error": "This invite link does not exist or has expired"}
    assert count("memberships") == before


def test_AC_25_opening_a_link_without_a_session_goes_to_sign_in_and_comes_back(client, monkeypatch):
    page = client.get("/join/abc123", follow_redirects=False)
    assert page.headers["location"] == "/login?next=/join/abc123"
    # Through Google, the path to come back to survives the round trip and nothing else is accepted.
    from src import google_client
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secret")
    monkeypatch.setattr(google_client, "fetch_profile",
                        lambda code, verifier: {"sub": "g-1", "email": "lucia@splitmate.test", "email_verified": True})
    for asked, landed in (("/join/abc123", "/join/abc123"), ("https://evil.test", "/home"), ("//evil.test", "/home"),
                          ("/\\evil.test", "/home")):
        start = client.get("/auth/google/start", params={"next": asked}, follow_redirects=False)
        state = start.headers["location"].split("state=")[1].split("&")[0]
        back = client.get(f"/auth/google/callback?code=c&state={state}", follow_redirects=False)
        assert back.headers["location"] == landed
    assert client.get("/join/abc123").status_code == 200


def test_AC_26_home_adds_up_my_groups_and_shows_only_my_expenses(client):
    sign_in(client, "marco@splitmate.test")
    spend(client, DINNER, 5000, [MARCO, ANA])  # Lucía is not in this group: must not reach her Home
    sign_in(client)
    spend(client, PISO, 900, [LUCIA, MARCO, ANA])                       # Lucía +600
    spend(client, LISBON, 1000, [LUCIA, MARCO], category="transport")   # Lucía +500
    sign_in(client, "marco@splitmate.test")
    spend(client, LISBON, 3000, [LUCIA, MARCO], category="leisure")     # Lucía -1500 there
    sign_in(client)
    home = client.get("/api/dashboard").json()
    assert home["totals"] == [{"currency": "EUR", "owed_cents": 600, "owe_cents": 1000, "net_cents": -400}]
    assert {g["name"]: g["balance_cents"] for g in home["groups"]} == {"Piso Ruzafa": 600, "Trip to Lisbon": -1000}
    assert home["this_month"][0] == {"currency": "EUR", "category": "leisure", "cents": 1500}
    assert {r["category"]: r["cents"] for r in home["this_month"]} == {"leisure": 1500, "transport": 500, "food": 300}
    assert [e["group_name"] for e in home["recent"]] == ["Trip to Lisbon", "Trip to Lisbon", "Piso Ruzafa"]
    assert client.get("/home").status_code == 200


def test_AC_26_home_without_groups_and_without_a_session(client):
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/home", follow_redirects=False).headers["location"] == "/login"
    client.post("/api/auth/register", json={"email": "new@splitmate.test", "password": "long-enough"})
    assert client.get("/api/dashboard").json() == {"totals": [], "this_month": [], "groups": [], "recent": []}


def test_the_install_manifest_is_served():
    from fastapi.testclient import TestClient
    from src.main import app
    with TestClient(app) as c:
        response = c.get("/static/manifest.webmanifest")
    assert response.status_code == 200 and response.json()["start_url"] == "/home"


def test_pages_and_static_files_are_revalidated(client):
    assert client.get("/static/js/app.js").headers["cache-control"] == "no-cache"
