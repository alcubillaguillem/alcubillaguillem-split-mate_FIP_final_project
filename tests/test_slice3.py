"""Slice 3: groups and members (AC-4, AC-16, AC-17, AC-18, AC-19, AC-22)."""
from datetime import date

from tests.conftest import ANA, LUCIA, MARCO, count, sign_in


def spend(client, group_id, cents, member_ids):
    response = client.post(f"/api/groups/{group_id}/expenses", json={
        "description": "Groceries", "amount_cents": cents, "date": date.today().isoformat(),
        "category": "food", "member_ids": member_ids})
    assert response.status_code == 201, response.text


def test_AC_4_leaving_with_a_balance_is_409_and_the_membership_stays(client):
    sign_in(client)
    spend(client, 1, 900, [LUCIA, MARCO, ANA])
    sign_in(client, "ana@splitmate.test")
    response = client.post("/api/groups/1/leave")
    assert response.status_code == 409
    assert response.json() == {"error": "Settle your balance first"}
    assert "Piso Ruzafa" in [g["name"] for g in client.get("/api/groups").json()]


def test_AC_4_AC_22_after_a_repayment_the_member_can_leave(client):
    sign_in(client)
    spend(client, 1, 900, [LUCIA, MARCO, ANA])
    sign_in(client, "ana@splitmate.test")
    client.post("/api/groups/1/repayments", json={"to_user_id": LUCIA, "amount_cents": 300})
    assert client.post("/api/groups/1/leave").status_code == 204
    assert "Piso Ruzafa" not in [g["name"] for g in client.get("/api/groups").json()]


def test_the_owner_cannot_leave_their_own_group(client):
    sign_in(client)
    assert client.post("/api/groups/1/leave").status_code == 409


def test_AC_16_a_new_group_makes_me_its_owner_and_shows_in_my_groups(client):
    sign_in(client)
    response = client.post("/api/groups", json={"name": "Flat in Sofia", "currency": "bgn", "kind": "flat"})
    assert response.status_code == 201
    assert response.json()["currency"] == "BGN"
    mine = {g["name"]: g for g in client.get("/api/groups").json()}
    assert mine["Flat in Sofia"]["role"] == "owner" and mine["Flat in Sofia"]["members"] == 1


def test_AC_16_name_and_currency_are_checked(client):
    sign_in(client)
    assert client.post("/api/groups", json={"name": "", "currency": "EUR"}).status_code == 422
    assert client.post("/api/groups", json={"name": "Trip", "currency": "EURO"}).status_code == 422


def test_AC_17_the_owner_invites_a_registered_user_who_then_sees_the_group(client):
    sign_in(client, "marco@splitmate.test")  # owner of group 3, where Lucía is not
    response = client.post("/api/groups/3/members", json={"email": "Lucia@splitmate.test"})
    assert response.status_code == 201
    sign_in(client)
    assert "Erasmus dinner club" in [g["name"] for g in client.get("/api/groups").json()]


def test_AC_17_an_unknown_email_is_404_and_nobody_is_added(client):
    sign_in(client, "marco@splitmate.test")
    before = count("memberships")
    response = client.post("/api/groups/3/members", json={"email": "ghost@splitmate.test"})
    assert response.status_code == 404
    assert count("memberships") == before


def test_inviting_someone_already_in_the_group_is_409(client):
    sign_in(client)
    assert client.post("/api/groups/1/members", json={"email": "marco@splitmate.test"}).status_code == 409


def test_AC_18_a_member_who_is_not_the_owner_gets_403(client):
    sign_in(client, "marco@splitmate.test")  # member of group 1, owned by Lucía
    assert client.post("/api/groups/1/members", json={"email": "ana@splitmate.test"}).status_code == 403
    assert client.delete(f"/api/groups/1/members/{ANA}").status_code == 403
    assert client.delete("/api/groups/1").status_code == 403
    assert count("memberships") == 7


def test_AC_19_the_owner_removes_a_settled_member(client):
    sign_in(client)
    assert client.delete(f"/api/groups/1/members/{ANA}").status_code == 204
    detail = client.get("/api/groups/1").json()
    assert ANA not in [m["id"] for m in detail["members"]]


def test_AC_19_a_member_with_a_balance_cannot_be_removed(client):
    sign_in(client)
    spend(client, 1, 900, [LUCIA, MARCO, ANA])
    response = client.delete(f"/api/groups/1/members/{ANA}")
    assert response.status_code == 409
    assert response.json() == {"error": "Settle your balance first"}


def test_removing_self_or_a_stranger(client):
    sign_in(client)
    assert client.delete(f"/api/groups/1/members/{LUCIA}").status_code == 422
    sign_in(client, "marco@splitmate.test")
    assert client.delete(f"/api/groups/2/members/{ANA}").status_code == 404


def test_the_owner_deletes_the_group_with_its_expenses(client):
    sign_in(client)
    spend(client, 1, 900, [LUCIA, MARCO, ANA])
    assert client.delete("/api/groups/1").status_code == 204
    assert count("expenses") == 0
    assert client.get("/api/groups/1").status_code == 404


def test_group_detail_lists_members_with_balances(client):
    sign_in(client)
    spend(client, 1, 900, [LUCIA, MARCO, ANA])
    detail = client.get("/api/groups/1").json()
    assert detail["my_role"] == "owner"
    assert {m["email"]: m["balance_cents"] for m in detail["members"]} == {
        "lucia@splitmate.test": 600, "marco@splitmate.test": -300, "ana@splitmate.test": -300}
    assert client.get("/api/groups").json()[0]["balance_cents"] == 600
    assert client.get("/api/groups/3").status_code == 403
