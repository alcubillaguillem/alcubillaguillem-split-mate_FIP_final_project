"""Sign in with Google (AC-6). Google is never called: fetch_profile is replaced, or answered by a mock transport."""
from urllib.parse import parse_qs, urlparse

import httpx

from src import google_client
from tests.conftest import count


def start_flow(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    response = client.get("/auth/google/start", follow_redirects=False)
    assert response.status_code == 303
    query = parse_qs(urlparse(response.headers["location"]).query)
    assert query["code_challenge_method"] == ["S256"] and query["client_id"] == ["test-client"]
    return query["state"][0]


def google_says(monkeypatch, sub, email, verified):
    monkeypatch.setattr(google_client, "fetch_profile",
                        lambda code, verifier: {"sub": sub, "email": email, "email_verified": verified})


def test_AC_6_a_verified_google_email_reaches_the_existing_account_and_adds_no_user(client, monkeypatch):
    state = start_flow(client, monkeypatch)
    google_says(monkeypatch, "google-123", "lucia@splitmate.test", True)
    before = count("users")
    response = client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert response.headers["location"] == "/groups"
    assert count("users") == before
    assert client.get("/api/auth/me").json()["email"] == "lucia@splitmate.test"
    assert [g["name"] for g in client.get("/api/groups").json()] == ["Piso Ruzafa", "Trip to Lisbon"]


def test_AC_6_the_next_time_the_google_id_alone_finds_the_account(client, monkeypatch):
    state = start_flow(client, monkeypatch)
    google_says(monkeypatch, "google-123", "lucia@splitmate.test", True)
    client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    client.post("/api/auth/logout")
    state = start_flow(client, monkeypatch)
    google_says(monkeypatch, "google-123", "changed@gmail.test", False)
    client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert client.get("/api/auth/me").json()["email"] == "lucia@splitmate.test"


def test_an_unverified_google_email_is_not_linked(client, monkeypatch):
    state = start_flow(client, monkeypatch)
    google_says(monkeypatch, "google-999", "lucia@splitmate.test", False)
    response = client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert response.headers["location"] == "/login?error=google-unverified"
    assert client.get("/api/auth/me").status_code == 401


def test_a_new_google_user_gets_a_new_account_without_password(client, monkeypatch):
    state = start_flow(client, monkeypatch)
    google_says(monkeypatch, "google-new", "erasmus@gmail.test", True)
    client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert client.get("/api/auth/me").json() == {"id": 4, "email": "erasmus@gmail.test", "has_password": False}
    client.post("/api/auth/logout")
    response = client.post("/api/auth/login", json={"email": "erasmus@gmail.test", "password": "anything1"})
    assert response.status_code == 401


def test_a_wrong_state_or_a_google_failure_goes_back_to_login(client, monkeypatch):
    start_flow(client, monkeypatch)
    response = client.get("/auth/google/callback?code=abc&state=forged", follow_redirects=False)
    assert response.headers["location"] == "/login?error=google"

    state = start_flow(client, monkeypatch)
    def broken(code, verifier):
        raise httpx.ConnectError("Google is down")
    monkeypatch.setattr(google_client, "fetch_profile", broken)
    response = client.get(f"/auth/google/callback?code=abc&state={state}", follow_redirects=False)
    assert response.headers["location"] == "/login?error=google"


def test_without_google_keys_the_button_explains_itself(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    response = client.get("/auth/google/start", follow_redirects=False)
    assert response.headers["location"] == "/login?error=google-off"


def test_fetch_profile_swaps_the_code_with_the_verifier(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "secret")

    def handler(request):
        if request.url == google_client.TOKEN_URL:
            assert b"code_verifier=v123" in request.content
            return httpx.Response(200, json={"access_token": "t"})
        assert request.headers["authorization"] == "Bearer t"
        return httpx.Response(200, json={"sub": "42", "email": "a@b.test", "email_verified": True})

    profile = google_client.fetch_profile("code", "v123", transport=httpx.MockTransport(handler))
    assert profile == {"sub": "42", "email": "a@b.test", "email_verified": True}
