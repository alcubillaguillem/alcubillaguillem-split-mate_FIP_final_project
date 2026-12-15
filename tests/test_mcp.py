"""The MCP tools (AC-8). They call the same services as the HTTP routes, as the user whose session is MCP_TOKEN."""
import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest

from src.services import auth_service, group_service, receipt
from tests.conftest import ANA, LUCIA, MARCO, PASSWORD, count

SERVER = Path(__file__).resolve().parents[1] / "mcp-server" / "server.py"
spec = importlib.util.spec_from_file_location("mcp_server", SERVER)
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


@pytest.fixture
def as_lucia(monkeypatch):
    _, session_id = auth_service.login("lucia@splitmate.test", PASSWORD)
    monkeypatch.setenv("MCP_TOKEN", session_id)


def call(name, **arguments):
    reply = server.handle({"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
    result = reply["result"]
    return result["content"][0]["text"], result["isError"]


def test_AC_8_add_expense_refuses_bad_shares_with_the_same_sentence_and_saves_nothing(as_lucia):
    text, is_error = call("add_expense", group_id=1, description="Pizza", amount_cents=1000, category="food",
                          shares={str(LUCIA): 500, str(MARCO): 400})
    assert is_error and text == "The shares must add up to the total"
    assert count("expenses") == 0


def test_add_expense_saves_through_the_service_and_the_balance_tool_sees_it(as_lucia):
    text, is_error = call("add_expense", group_id=1, description="Pizza", amount_cents=900, category="food",
                          member_ids=[LUCIA, MARCO, ANA])
    assert not is_error and text.startswith("Saved expense 1: Pizza, 9.00")
    balance, _ = call("group_balance", group_id=1)
    assert "lucia@splitmate.test (id 1): 6.00" in balance and "ana@splitmate.test (id 3): -3.00" in balance
    expenses, _ = call("list_expenses", group_id=1)
    assert expenses == f"{date.today().isoformat()} Pizza: 9.00, paid by lucia@splitmate.test, food"


def test_my_groups_lists_only_my_groups(as_lucia):
    text, is_error = call("my_groups")
    assert not is_error
    assert text.splitlines() == ["1: Piso Ruzafa (EUR), 3 members, your balance 0.00",
                                 "2: Trip to Lisbon (EUR), 2 members, your balance 0.00"]


def test_a_group_i_am_not_in_is_refused_like_on_the_web(as_lucia):
    assert call("list_expenses", group_id=3) == ("You are not a member of this group", True)
    assert call("group_balance", group_id=3) == ("You are not a member of this group", True)


def test_without_a_valid_token_every_project_tool_says_sign_in(monkeypatch):
    monkeypatch.setenv("MCP_TOKEN", "not-a-session")
    assert call("my_groups") == ("Sign in first", True)
    monkeypatch.delenv("MCP_TOKEN")
    assert call("my_groups") == ("Sign in first", True)


def test_empty_lists_and_read_receipt(as_lucia, tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert call("list_expenses", group_id=2) == ("No expenses yet in this group.", False)
    photo = tmp_path / "ticket.jpg"
    photo.write_bytes(b"\xff\xd8\xff fake")
    assert call("read_receipt", path=str(photo)) == ("Could not read the receipt, type it in", False)
    assert call("read_receipt", path=str(tmp_path / "missing.jpg"))[0].startswith("There is no file")
    assert count("expenses") == 0


def test_read_receipt_returns_the_suggestion(as_lucia, tmp_path, monkeypatch):
    answer = {"suggestion": {"amount_cents": 1250, "category": "food"}, "note": None}
    monkeypatch.setattr(receipt, "read_receipt", lambda image, mime_type: answer)
    photo = tmp_path / "ticket.png"
    photo.write_bytes(b"png")
    text, is_error = call("read_receipt", path=str(photo))
    assert not is_error and json.loads(text.split(": ", 1)[1]) == answer["suggestion"]


def test_a_user_with_no_groups(monkeypatch):
    _, session_id = auth_service.register("new@splitmate.test", "long-enough")
    monkeypatch.setenv("MCP_TOKEN", session_id)
    assert call("my_groups") == ("You are not in any group yet.", False)


def test_an_unexpected_failure_is_reported_without_crashing(as_lucia, monkeypatch):
    def broken(user):
        raise RuntimeError("database is down")
    monkeypatch.setattr(group_service, "my_groups", broken)
    text, is_error = call("my_groups")
    assert is_error and "could not answer" in text


def test_tools_list_offers_the_project_tools_next_to_the_exercise_1_ones():
    reply = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = [t["name"] for t in reply["result"]["tools"]]
    assert names == ["find_lecture", "list_categories", "my_groups", "group_balance", "list_expenses", "add_expense", "read_receipt"]
