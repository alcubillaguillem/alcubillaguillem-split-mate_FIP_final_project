"""Slice 2: expenses and balances (AC-1, AC-2, AC-3, AC-5, AC-13, AC-14, AC-15, AC-22)."""
from datetime import date, timedelta

from tests.conftest import ANA, LUCIA, MARCO, count, sign_in

TODAY = date.today().isoformat()


def expense(**changes):
    body = {"description": "Mercadona", "amount_cents": 1000, "date": TODAY, "category": "food",
            "member_ids": [LUCIA, MARCO, ANA]}
    body.update(changes)
    return body


def test_AC_1_shares_that_do_not_add_up_are_refused_and_nothing_is_saved(client):
    sign_in(client)
    response = client.post("/api/groups/1/expenses", json=expense(shares={str(LUCIA): 500, str(MARCO): 400}))
    assert response.status_code == 422
    assert response.json() == {"error": "The shares must add up to the total"}
    assert count("expenses") == 0 and count("expense_shares") == 0


def test_AC_2_a_non_member_cannot_add_an_expense(client):
    sign_in(client)  # Lucía is not in group 3
    response = client.post("/api/groups/3/expenses", json=expense(member_ids=[MARCO, ANA]))
    assert response.status_code == 403
    assert count("expenses") == 0


def test_AC_3_only_the_payer_can_edit_or_delete_and_no_session_is_401(client):
    sign_in(client, "marco@splitmate.test")
    created = client.post("/api/groups/1/expenses", json=expense()).json()
    client.post("/api/auth/logout")
    assert client.delete(f"/api/expenses/{created['id']}").status_code == 401
    sign_in(client)
    assert client.delete(f"/api/expenses/{created['id']}").status_code == 403
    assert client.put(f"/api/expenses/{created['id']}", json=expense(amount_cents=1)).status_code == 403
    assert count("expenses") == 1
    assert client.get("/api/groups/1/expenses").json()[0]["amount_cents"] == 1000


def test_AC_5_balances_are_paid_minus_shares_and_add_up_to_zero(client):
    sign_in(client)
    client.post("/api/groups/1/expenses", json=expense(amount_cents=3000))
    sign_in(client, "marco@splitmate.test")
    client.post("/api/groups/1/expenses", json=expense(amount_cents=1200, member_ids=[MARCO, LUCIA]))
    balances = {b["user_id"]: b["balance_cents"] for b in client.get("/api/groups/1/balances").json()}
    assert balances == {LUCIA: 3000 - 1000 - 600, MARCO: 1200 - 1000 - 600, ANA: -1000}
    assert sum(balances.values()) == 0


def test_AC_13_equal_split_newest_first_and_the_leftover_cent_goes_to_the_payer(client):
    sign_in(client)
    client.post("/api/groups/1/expenses", json=expense(description="Older", date=(date.today() - timedelta(days=3)).isoformat()))
    created = client.post("/api/groups/1/expenses", json=expense(description="Pizza", amount_cents=1000))
    assert created.status_code == 201
    listed = client.get("/api/groups/1/expenses").json()
    assert [e["description"] for e in listed] == ["Pizza", "Older"]
    assert listed[0]["shares"] == {str(LUCIA): 334, str(MARCO): 333, str(ANA): 333}


def test_AC_13_only_the_ticked_members_share(client):
    sign_in(client)
    client.post("/api/groups/1/expenses", json=expense(amount_cents=900, member_ids=[MARCO, ANA]))
    balances = {b["user_id"]: b["balance_cents"] for b in client.get("/api/groups/1/balances").json()}
    assert balances == {LUCIA: 900, MARCO: -450, ANA: -450}


def test_AC_14_bad_amount_future_date_or_unknown_category_is_422(client):
    sign_in(client)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    for bad in (expense(amount_cents=0), expense(amount_cents=-5), expense(amount_cents="10"),
                expense(date=tomorrow), expense(date="14/12/2026"), expense(category="beer")):
        assert client.post("/api/groups/1/expenses", json=bad).status_code == 422, bad
    assert count("expenses") == 0


def test_AC_15_the_payer_deletes_an_expense_and_the_balances_go_back(client):
    sign_in(client)
    created = client.post("/api/groups/1/expenses", json=expense(amount_cents=3000)).json()
    assert client.delete(f"/api/expenses/{created['id']}").status_code == 204
    assert client.get("/api/groups/1/expenses").json() == []
    assert all(b["balance_cents"] == 0 for b in client.get("/api/groups/1/balances").json())
    assert count("expense_shares") == 0


def test_the_payer_can_edit_an_expense(client):
    sign_in(client)
    created = client.post("/api/groups/1/expenses", json=expense()).json()
    updated = client.put(f"/api/expenses/{created['id']}", json=expense(description="Lidl", amount_cents=600))
    assert updated.status_code == 200
    assert updated.json()["description"] == "Lidl"
    assert sum(b["balance_cents"] for b in client.get("/api/groups/1/balances").json()) == 0


def test_expense_validation_messages(client):
    sign_in(client)
    cases = [
        (expense(description=" "), "Describe the expense in up to 80 characters"),
        (expense(member_ids=[]), "Choose who shares this expense"),
        (expense(member_ids=[LUCIA, 99]), "Every share must be for a member of the group"),
        (expense(shares={str(LUCIA): 1000.5}), "Every share must be a whole number of cents, 0 or more"),
    ]
    for body, message in cases:
        response = client.post("/api/groups/1/expenses", json=body)
        assert response.json() == {"error": message}


def test_unknown_expense_and_group_are_404(client):
    sign_in(client)
    assert client.delete("/api/expenses/999").status_code == 404
    assert client.get("/api/groups/999/expenses").status_code == 404


def test_AC_22_a_repayment_moves_both_balances_towards_zero(client):
    sign_in(client)
    client.post("/api/groups/1/expenses", json=expense(amount_cents=900))  # Marco and Ana owe 300 each
    sign_in(client, "marco@splitmate.test")
    response = client.post("/api/groups/1/repayments", json={"to_user_id": LUCIA, "amount_cents": 300})
    assert response.status_code == 201
    assert response.json()["kind"] == "repayment"
    balances = {b["user_id"]: b["balance_cents"] for b in client.get("/api/groups/1/balances").json()}
    assert balances == {LUCIA: 300, MARCO: 0, ANA: -300}


def test_AC_22_a_repayment_needs_a_positive_amount_and_another_member(client):
    sign_in(client)
    assert client.post("/api/groups/1/repayments", json={"to_user_id": MARCO, "amount_cents": 0}).status_code == 422
    assert client.post("/api/groups/1/repayments", json={"to_user_id": LUCIA, "amount_cents": 100}).status_code == 422
    assert client.post("/api/groups/2/repayments", json={"to_user_id": ANA, "amount_cents": 100}).status_code == 422
