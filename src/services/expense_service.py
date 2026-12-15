"""Rules about expenses: validation, how an amount is split, who may change it, and balances."""
from datetime import date

from src.data import expenses, groups
from src.errors import Forbidden, Invalid, NotFound
from src.services.categories import CATEGORIES
from src.services.group_service import require_member

SHARES_MUST_ADD_UP = "The shares must add up to the total"


def split_equally(amount_cents: int, member_ids: list[int], payer_id: int) -> dict[int, int]:
    """Divide the amount between the members; the cents left over go to the payer (or the first member)."""
    base, leftover = divmod(amount_cents, len(member_ids))
    shares = {member_id: base for member_id in member_ids}
    shares[payer_id if payer_id in shares else member_ids[0]] += leftover
    return shares


def _parse_date(value) -> date:
    try:
        spent_on = date.fromisoformat(str(value))
    except ValueError:
        raise Invalid("The date must look like 2026-12-14")
    if spent_on > date.today():
        raise Invalid("The date cannot be in the future")
    return spent_on


def _validated(data: dict, group_id: int, payer_id: int) -> dict:
    """Check every field and work out the shares. Raises 422 with a readable sentence."""
    amount = data.get("amount_cents")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
        raise Invalid("The amount must be more than 0")
    description = str(data.get("description") or "").strip()
    if not 1 <= len(description) <= 80:
        raise Invalid("Describe the expense in up to 80 characters")
    category = data.get("category")
    if category not in CATEGORIES:
        raise Invalid("Choose one of the categories: " + ", ".join(CATEGORIES))
    spent_on = _parse_date(data.get("date"))

    member_ids = {m["id"] for m in groups.members(group_id)}
    if data.get("shares"):
        shares = {int(user_id): cents for user_id, cents in data["shares"].items()}
        if any(not isinstance(c, int) or isinstance(c, bool) or c < 0 for c in shares.values()):
            raise Invalid("Every share must be a whole number of cents, 0 or more")
    elif data.get("member_ids"):
        shares = split_equally(amount, [int(i) for i in data["member_ids"]], payer_id)
    else:
        raise Invalid("Choose who shares this expense")
    if not set(shares) <= member_ids:
        raise Invalid("Every share must be for a member of the group")
    if sum(shares.values()) != amount:
        raise Invalid(SHARES_MUST_ADD_UP)
    return {"description": description, "amount_cents": amount, "spent_on": spent_on,
            "category": category, "shares": shares}


def add_expense(user: dict, group_id: int, data: dict) -> dict:
    """The signed-in user paid; the expense is split as the data says."""
    require_member(user, group_id)
    fields = _validated(data, group_id, user["id"])
    expense_id = expenses.create(group_id, user["id"], **fields)
    return expenses.by_id(expense_id)


def _own_expense(user: dict, expense_id: int) -> dict:
    expense = expenses.by_id(expense_id)
    if not expense:
        raise NotFound("That expense does not exist")
    require_member(user, expense["group_id"])
    if expense["payer_id"] != user["id"]:
        raise Forbidden("Only the person who paid can change or delete this expense")
    return expense


def update_expense(user: dict, expense_id: int, data: dict) -> dict:
    expense = _own_expense(user, expense_id)
    fields = _validated(data, expense["group_id"], user["id"])
    expenses.update(expense_id, **fields)
    return expenses.by_id(expense_id)


def delete_expense(user: dict, expense_id: int) -> None:
    _own_expense(user, expense_id)
    expenses.delete(expense_id)


def list_expenses(user: dict, group_id: int) -> list[dict]:
    require_member(user, group_id)
    return expenses.for_group(group_id)


def balances(user: dict, group_id: int) -> list[dict]:
    """Every member's balance: what they paid minus their shares. They always add up to 0."""
    require_member(user, group_id)
    balance = expenses.balances(group_id)
    return [{"user_id": m["id"], "email": m["email"], "balance_cents": balance.get(m["id"], 0)}
            for m in groups.members(group_id)]


def record_repayment(user: dict, group_id: int, to_user_id: int, amount_cents: int) -> dict:
    """Money the user gave back to another member: stored as an expense with one share, for that member."""
    require_member(user, group_id)
    if not isinstance(amount_cents, int) or isinstance(amount_cents, bool) or amount_cents <= 0:
        raise Invalid("The amount must be more than 0")
    receiver = next((m for m in groups.members(group_id) if m["id"] == to_user_id), None)
    if not receiver or to_user_id == user["id"]:
        raise Invalid("Choose another member of the group to pay back")
    expense_id = expenses.create(group_id, user["id"], f"Repayment to {receiver['email']}", amount_cents,
                                 date.today(), "other", {to_user_id: amount_cents}, kind="repayment")
    return expenses.by_id(expense_id)
