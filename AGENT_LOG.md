# Agent log

One entry per agent session, newest at the bottom. Be honest: what went wrong is the useful part.

<!-- Copy this block for each session:

## YYYY-MM-DD · <short title>
- Goal:
- Delegated:
- Checkpoints:
- Went wrong:
- Changed by hand:

-->

## 2026-12-08 · Exercise 1: MCP server in Python
- Goal: hand-written MCP server (`mcp-server/server.py`) that passes `check.mjs`.
- Delegated: Claude (claude.ai project) wrote `server.py` as a Python translation of the JavaScript solution in the exercise, plus `categories.json`, `package.json` and the `.gemini/settings.json` change.
- Checkpoints: `node mcp-server/check.mjs -- python3 mcp-server/server.py` → 12/12; same with `npm run --silent mcp` → 12/12.
- Went wrong: the first repository was created empty instead of from the template; recreated from the template. Git was not installed on Windows.
- Changed by hand: `.vscode/mcp.json` (`node` → `python3`, `server.js` → `server.py`); the first edit put `python3` in the wrong key and I fixed it.

## 2026-12-14 · Exercise 1: description experiment
- Goal: connect a real agent to the server and run the description experiment (step 9).
- Delegated: Claude Code CLI (claude-opus-5-5) with the server as MCP server `my-project`, question "What does lecture 7 cover?", two runs.
- Checkpoints: the server showed as connected; run A called `find_lecture` with `{"number": 7}`; run B (description "Lecture tool.") also called it.
- Went wrong: `claude` was not in the Windows PATH and the CLI was not logged in; ran it with the full path and logged in.
- Changed by hand: nothing; `server.py` was restored with `git checkout` after run B.

## 2026-12-14 · Whole app built from SPEC.md
- Goal: build SplitMate end to end from SPEC.md, AGENTS.md and the course requirements, without stopping to ask; no commits.
- Delegated: Claude Code (desktop, Remote Control) wrote `src/` (routes → services → data), migrations 001–003, the UI in `src/static/` with the "Forest" tokens, Google sign-in (state + PKCE), the receipt reader and five MCP tools on the same services.
- Checkpoints: 68 pytest tests, one or more per AC id, against a throwaway local PostgreSQL (`pgserver`); coverage 100% of `src/services`, 97% of `src`; `mcp-server/check.mjs` 12/12; app clicked through in a browser at 375 px and 1366 px.
- Decisions it took: package named `src/` to match the CI coverage paths; AC-22 "record a repayment" so a balance can reach 0 (AC-4); demo accounts in `002_seed.sql`; `read_receipt` over MCP takes a file path; `scripts/mcp_token.py` prints a session id for `MCP_TOKEN`.
- Went wrong: the desktop two-column layout squeezed the list at 800 px; the form now sits beside the list only from 1100 px.
- Changed by hand: nothing yet.
