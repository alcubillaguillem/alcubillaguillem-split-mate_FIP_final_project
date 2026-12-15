"""Group, member, expense and balance routes. Each one reads the request and calls one service function."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src import config
from src.deps import current_user
from src.services import dashboard_service, expense_service, group_service

router = APIRouter(prefix="/api")


class NewGroup(BaseModel):
    name: str = ""
    currency: str = ""
    kind: str = ""


class Invite(BaseModel):
    email: str = ""


class Repayment(BaseModel):
    to_user_id: int
    amount_cents: int


@router.get("/groups")
def my_groups(user: dict = Depends(current_user)):
    return group_service.my_groups(user)


@router.post("/groups", status_code=201)
def create_group(body: NewGroup, user: dict = Depends(current_user)):
    return group_service.create_group(user, body.name, body.currency, body.kind)


@router.get("/groups/{group_id}")
def group_detail(group_id: int, user: dict = Depends(current_user)):
    return group_service.group_detail(user, group_id)


@router.delete("/groups/{group_id}", status_code=204)
def delete_group(group_id: int, user: dict = Depends(current_user)):
    group_service.delete_group(user, group_id)


@router.post("/groups/{group_id}/members", status_code=201)
def invite(group_id: int, body: Invite, user: dict = Depends(current_user)):
    return group_service.invite(user, group_id, body.email)


@router.delete("/groups/{group_id}/members/{member_id}", status_code=204)
def remove_member(group_id: int, member_id: int, user: dict = Depends(current_user)):
    group_service.remove_member(user, group_id, member_id)


@router.post("/groups/{group_id}/invite-link", status_code=201)
def invite_link(group_id: int, user: dict = Depends(current_user)):
    invite = group_service.create_invite_link(user, group_id)
    return {"url": f"{config.public_base_url()}/join/{invite['token']}", "expires_at": invite["expires_at"]}


@router.get("/invites/{token}")
def invite_preview(token: str, user: dict = Depends(current_user)):
    return group_service.invite_preview(token)


@router.post("/invites/{token}/join")
def join(token: str, user: dict = Depends(current_user)):
    return group_service.join_with_invite(user, token)


@router.get("/dashboard")
def dashboard(user: dict = Depends(current_user)):
    return dashboard_service.dashboard(user)


@router.post("/groups/{group_id}/leave", status_code=204)
def leave(group_id: int, user: dict = Depends(current_user)):
    group_service.leave(user, group_id)


@router.get("/groups/{group_id}/expenses")
def list_expenses(group_id: int, user: dict = Depends(current_user)):
    return expense_service.list_expenses(user, group_id)


@router.post("/groups/{group_id}/expenses", status_code=201)
def add_expense(group_id: int, body: dict, user: dict = Depends(current_user)):
    return expense_service.add_expense(user, group_id, body)


@router.put("/expenses/{expense_id}")
def update_expense(expense_id: int, body: dict, user: dict = Depends(current_user)):
    return expense_service.update_expense(user, expense_id, body)


@router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, user: dict = Depends(current_user)):
    expense_service.delete_expense(user, expense_id)


@router.get("/groups/{group_id}/balances")
def balances(group_id: int, user: dict = Depends(current_user)):
    return expense_service.balances(user, group_id)


@router.post("/groups/{group_id}/repayments", status_code=201)
def repay(group_id: int, body: Repayment, user: dict = Depends(current_user)):
    return expense_service.record_repayment(user, group_id, body.to_user_id, body.amount_cents)
