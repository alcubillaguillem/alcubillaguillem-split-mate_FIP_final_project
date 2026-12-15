import json
import mimetypes
import os
import sys
from datetime import date
from pathlib import Path

FOLDER = Path(__file__).parent

# The project tools reuse the app's services, so the server needs the repository root on the import path.
sys.path.insert(0, str(FOLDER.parent))
from src.errors import AppError  # noqa: E402  (no third-party imports in it)

# Data read once when the server starts.
lectures = json.loads((FOLDER / "lectures.json").read_text(encoding="utf-8"))
categories = json.loads((FOLDER / "categories.json").read_text(encoding="utf-8"))

# The tools this server offers. The description is what the model reads to choose.
tools = [
    {
        "name": "find_lecture",
        "description": "Return the title and topics of one course lecture by its number. "
                       "Use it when asked what a lecture covers. Returns one line of text.",
        "inputSchema": {
            "type": "object",
            "properties": {"number": {"type": "integer", "description": "Lecture number"}},
            "required": ["number"],
        },
    },
    {
        "name": "list_categories",
        "description": "List the expense categories SplitMate accepts, with a short description of each. "
                       "Use it when asked which category an expense belongs to. Returns one line per category.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "my_groups",
        "description": "List the SplitMate groups of the signed-in user, with each group's id, currency, "
                       "number of members and the user's own balance in it. Use it first, to find a group id.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "group_balance",
        "description": "Show every member's balance in one group: what they paid minus their shares. "
                       "Positive means the group owes them; negative means they owe. Only for members of the group.",
        "inputSchema": {
            "type": "object",
            "properties": {"group_id": {"type": "integer", "description": "Group id from my_groups"}},
            "required": ["group_id"],
        },
    },
    {
        "name": "list_expenses",
        "description": "List the expenses of one group, newest first, with payer, amount, date and category. "
                       "Only for members of the group.",
        "inputSchema": {
            "type": "object",
            "properties": {"group_id": {"type": "integer", "description": "Group id from my_groups"}},
            "required": ["group_id"],
        },
    },
    {
        "name": "add_expense",
        "description": "Add an expense that the signed-in user paid to a group. Give member_ids to split it equally, "
                       "or shares (user id -> cents) for an exact split; shares must add up to amount_cents. "
                       "Refuses bad shares, a future date or an unknown category with a sentence that says why.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "group_id": {"type": "integer"},
                "description": {"type": "string", "description": "What it was, up to 80 characters"},
                "amount_cents": {"type": "integer", "description": "Total in cents: 12.50 EUR is 1250"},
                "date": {"type": "string", "description": "YYYY-MM-DD, today or earlier; defaults to today"},
                "category": {"type": "string", "description": "One of the names list_categories returns"},
                "member_ids": {"type": "array", "items": {"type": "integer"}, "description": "Split equally between these members"},
                "shares": {"type": "object", "additionalProperties": {"type": "integer"}, "description": "Exact split: user id -> cents"},
            },
            "required": ["group_id", "description", "amount_cents", "category"],
        },
    },
    {
        "name": "read_receipt",
        "description": "Read a photo of a shop receipt (JPEG, PNG or WebP on this computer) and suggest amount, date, "
                       "merchant and category. Saves nothing: check the suggestion, then call add_expense.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path of the image file"}},
            "required": ["path"],
        },
    },
]


def money(cents):
    return f"{cents / 100:.2f}"


def run_project_tool(name, args):
    """Each tool calls the same service function as the HTTP route, so the same rules apply. Returns text."""
    # Imported here, not at the top: find_lecture and list_categories keep working where the
    # app's packages are not installed (the MCP job in CI installs only Node).
    from src.services import auth_service, expense_service, group_service, receipt

    # MCP_TOKEN is the user's ordinary session id: the same check as the cookie on the web.
    user = auth_service.user_for_session(os.environ.get("MCP_TOKEN"))

    if name == "my_groups":
        groups = group_service.my_groups(user)
        if not groups:
            return "You are not in any group yet."
        return "\n".join(f"{g['id']}: {g['name']} ({g['currency']}), {g['members']} members, "
                         f"your balance {money(g['balance_cents'])}" for g in groups)

    if name == "group_balance":
        rows = expense_service.balances(user, args.get("group_id"))
        return "\n".join(f"{r['email']} (id {r['user_id']}): {money(r['balance_cents'])}" for r in rows)

    if name == "list_expenses":
        rows = expense_service.list_expenses(user, args.get("group_id"))
        if not rows:
            return "No expenses yet in this group."
        return "\n".join(f"{e['spent_on']} {e['description']}: {money(e['amount_cents'])}, "
                         f"paid by {e['payer_email']}, {e['category']}" for e in rows)

    if name == "add_expense":
        data = dict(args)
        data.setdefault("date", date.today().isoformat())
        e = expense_service.add_expense(user, args.get("group_id"), data)
        return f"Saved expense {e['id']}: {e['description']}, {money(e['amount_cents'])}, {e['spent_on']}."

    if name == "read_receipt":
        path = Path(args.get("path", ""))
        if not path.is_file():
            return f"There is no file at {path}."
        mime_type = mimetypes.guess_type(path.name)[0] or ""
        result = receipt.read_receipt(path.read_bytes(), mime_type)
        if result["note"]:
            return result["note"]
        return "Suggestion (nothing saved): " + json.dumps(result["suggestion"])

    return None


PROJECT_TOOLS = {"my_groups", "group_balance", "list_expenses", "add_expense", "read_receipt"}


def send(reply):
    # One reply = one line of JSON on stdout. Flush so the client gets it now.
    print(json.dumps(reply), flush=True)


def text_result(msg_id, text, is_error):
    # A tool result: one text part, and whether the tool failed.
    return {"jsonrpc": "2.0", "id": msg_id,
            "result": {"content": [{"type": "text", "text": text}], "isError": is_error}}


def handle(msg):
    # Decide what to answer. Return the reply, or None to answer nothing.
    method = msg.get("method")

    if method == "initialize":
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {
            "protocolVersion": msg["params"]["protocolVersion"],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "splitmate", "version": "0.1.0"},
        }}

    if method == "notifications/initialized":
        return None  # a notification has no id and gets no reply

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": tools}}

    if method == "tools/call":
        name = msg["params"]["name"]
        args = msg["params"].get("arguments", {})

        if name == "find_lecture":
            lecture = None
            for l in lectures:
                if l["number"] == args.get("number"):
                    lecture = l
            if lecture is None:
                # The tool ran and failed: a normal result the model can read, marked isError.
                text = f"There is no lecture {args.get('number')}. The course has lectures 1 to {len(lectures)}."
                return text_result(msg["id"], text, True)
            text = f"Lecture {lecture['number']}: {lecture['title']}. Topics: {lecture['topics']}"
            return text_result(msg["id"], text, False)

        if name == "list_categories":
            lines = [f"{c['name']}: {c['description']}" for c in categories]
            return text_result(msg["id"], "\n".join(lines), False)

        if name in PROJECT_TOOLS:
            try:
                return text_result(msg["id"], run_project_tool(name, args), False)
            except AppError as error:
                # A rule said no (not signed in, not a member, bad shares): the same sentence the web shows.
                return text_result(msg["id"], error.message, True)
            except Exception as error:
                print(f"tool {name} failed: {error!r}", file=sys.stderr)
                return text_result(msg["id"], "SplitMate could not answer right now (is DATABASE_URL set?).", True)

        # A tool we never offered: the message itself is wrong, so it is a protocol error.
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32602, "message": f"Unknown tool: {name}"}}

    if "id" in msg:
        # Any other request we do not know.
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"Unknown method: {method}"}}

    return None


def main():
    # Read stdin one line at a time. Logs go to stderr: stdout is only for the protocol.
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        print("got: " + line, file=sys.stderr)
        reply = handle(json.loads(line))
        if reply is not None:
            send(reply)


if __name__ == "__main__":
    main()
