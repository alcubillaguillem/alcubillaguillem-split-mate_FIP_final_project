"""The Home screen: one summary of every group the user is in."""
from datetime import date

from src.data import expenses
from src.services.group_service import my_groups

RECENT = 5


def dashboard(user: dict) -> dict:
    """Per currency: what the user is owed, what they owe and the net; their share spent this month by
    category; their groups with their balance; and the newest expenses across those groups."""
    groups = my_groups(user)
    totals: dict[str, dict] = {}
    for g in groups:
        t = totals.setdefault(g["currency"], {"currency": g["currency"], "owed_cents": 0, "owe_cents": 0, "net_cents": 0})
        if g["balance_cents"] > 0:
            t["owed_cents"] += g["balance_cents"]
        else:
            t["owe_cents"] -= g["balance_cents"]
        t["net_cents"] += g["balance_cents"]
    first_of_month = date.today().replace(day=1)
    return {
        "totals": list(totals.values()),
        "this_month": expenses.my_shares_by_category(user["id"], first_of_month),
        "groups": groups,
        "recent": expenses.recent_for_user(user["id"], RECENT),
    }
