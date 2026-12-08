import json
import sys
from pathlib import Path

FOLDER = Path(__file__).parent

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
]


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

        # A tool we never offered: the message itself is wrong, so it is a protocol error.
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32602, "message": f"Unknown tool: {name}"}}

    if "id" in msg:
        # Any other request we do not know.
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"Unknown method: {method}"}}

    return None


# Read stdin one line at a time. Logs go to stderr: stdout is only for the protocol.
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    print("got: " + line, file=sys.stderr)
    reply = handle(json.loads(line))
    if reply is not None:
        send(reply)
