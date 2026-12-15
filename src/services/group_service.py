"""Rules about groups and who belongs to them. Every check of "may this user do this" lives here."""
import re
import secrets
from datetime import datetime, timedelta, timezone

from src.data import expenses, groups, users
from src.errors import Conflict, Forbidden, Invalid, NotFound

SETTLE_FIRST = "Settle your balance first"
KINDS = ("flat", "trip")
INVITE_DAYS = 7
INVITE_GONE = "This invite link does not exist or has expired"


def require_member(user: dict, group_id: int) -> str:
    """Return the user's role in the group. 404 if the group does not exist, 403 if they are not in it."""
    if not groups.by_id(group_id):
        raise NotFound("That group does not exist")
    role = groups.role_of(user["id"], group_id)
    if not role:
        raise Forbidden("You are not a member of this group")
    return role


def require_owner(user: dict, group_id: int) -> None:
    if require_member(user, group_id) != "owner":
        raise Forbidden("Only the owner of the group can do this")


def my_groups(user: dict) -> list[dict]:
    """The user's groups, each with the number of members and the user's own balance in it."""
    result = []
    for group in groups.for_user(user["id"]):
        group["balance_cents"] = expenses.balances(group["id"]).get(user["id"], 0)
        result.append(group)
    return result


def create_group(user: dict, name: str, currency: str, kind: str) -> dict:
    name = (name or "").strip()
    currency = (currency or "").strip().upper()
    if not 1 <= len(name) <= 60:
        raise Invalid("Give the group a name of up to 60 characters")
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise Invalid("The currency must be a three-letter code such as EUR")
    if kind not in KINDS:
        raise Invalid("A group is a flat or a trip")
    return groups.create(name, currency, kind, user["id"])


def group_detail(user: dict, group_id: int) -> dict:
    """The group, the caller's role, and every member with their balance."""
    role = require_member(user, group_id)
    balance = expenses.balances(group_id)
    members = [dict(m, balance_cents=balance.get(m["id"], 0)) for m in groups.members(group_id)]
    return {**groups.by_id(group_id), "my_role": role, "members": members}


def invite(user: dict, group_id: int, email: str) -> dict:
    require_owner(user, group_id)
    invited = users.by_email((email or "").strip().lower())
    if not invited:
        raise NotFound("No account with that e-mail")
    if groups.role_of(invited["id"], group_id):
        raise Conflict("That person is already in the group")
    groups.add_member(group_id, invited["id"])
    return {"id": invited["id"], "email": invited["email"], "role": "member"}


def _require_settled(group_id: int, user_id: int) -> None:
    if expenses.balances(group_id).get(user_id, 0) != 0:
        raise Conflict(SETTLE_FIRST)


def remove_member(user: dict, group_id: int, member_id: int) -> None:
    require_owner(user, group_id)
    if member_id == user["id"]:
        raise Invalid("The owner cannot remove themselves; delete the group instead")
    if not groups.role_of(member_id, group_id):
        raise NotFound("That person is not in the group")
    _require_settled(group_id, member_id)
    groups.remove_member(group_id, member_id)


def leave(user: dict, group_id: int) -> None:
    if require_member(user, group_id) == "owner":
        raise Conflict("The owner cannot leave the group; delete it instead")
    _require_settled(group_id, user["id"])
    groups.remove_member(group_id, user["id"])


def delete_group(user: dict, group_id: int) -> None:
    require_owner(user, group_id)
    groups.delete(group_id)


def create_invite_link(user: dict, group_id: int) -> dict:
    """Only the owner shares the group, as with inviting by e-mail. The link works for 7 days."""
    require_owner(user, group_id)
    token = secrets.token_urlsafe(16)
    expires_at = datetime.now(timezone.utc) + timedelta(days=INVITE_DAYS)
    groups.create_invite(token, group_id, user["id"], expires_at)
    return {"token": token, "expires_at": expires_at}


def invite_preview(token: str) -> dict:
    """What the join page shows before the user accepts: the group's name, kind and size."""
    group = groups.group_for_invite(token)
    if not group:
        raise NotFound(INVITE_GONE)
    return group


def join_with_invite(user: dict, token: str) -> dict:
    """Join the group the link leads to. Someone already in it simply gets the group back."""
    group = invite_preview(token)
    if not groups.role_of(user["id"], group["id"]):
        groups.add_member(group["id"], user["id"])
    return group
