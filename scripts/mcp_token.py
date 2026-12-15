"""Sign in once and print a session id to put in MCP_TOKEN, so the MCP server acts as you.

Usage: python scripts/mcp_token.py you@example.com   (asks for the password; needs DATABASE_URL in .env)
The token is an ordinary 30-day session: signing out of it, or its expiry, ends the MCP server's access too.
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.errors import AppError  # noqa: E402
from src.services import auth_service  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
try:
    _, session_id = auth_service.login(sys.argv[1], getpass.getpass("Password: "))
except AppError as error:
    sys.exit(error.message)
print(session_id)
