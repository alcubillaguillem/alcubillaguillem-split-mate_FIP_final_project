# Instructions for the agent

Read this file at the start of every session. Keep it short and correct; update it when the project changes.

## Project
<!-- One or two sentences: what the app does and for whom. Link SPEC.md. -->
SplitMate: Erasmus students who share a flat or a trip record what each of them paid; the app splits each expense and shows who owes whom.
See `SPEC.md` for goals, non-goals and acceptance criteria.

## Commands
<!-- How to install, run, test. Keep these exact and working. -->
- Install: `python -m venv .venv`, activate it, then `pip install -r requirements.txt` (app and test dependencies)
- Run: `uvicorn src.main:app --reload --port 3000` (serves http://localhost:3000; reads `.env`; needs `DATABASE_URL`; migrations run at boot)
- Test: `pytest` (uses `TEST_DATABASE_URL` if set, otherwise starts a throwaway local PostgreSQL with `pgserver`; never the dev database)
- Coverage: `make coverage` (or the two commands in `Makefile`: 100% of `src/services` with branches, 80% of `src`)
- Docker: `docker build -t splitmate .` then `docker run -p 3000:3000 --env-file .env splitmate` (the image Render builds)
- MCP token: `python scripts/mcp_token.py you@example.com` prints a session id; put it in `.env` as `MCP_TOKEN`
- MCP server: `npm run --silent mcp` (on Windows: `python mcp-server/server.py`)

## Conventions
<!-- Folder layout, naming, where business rules live, how errors are returned to the client. -->
- Three layers that do not skip each other: `src/routes/` → `src/services/` → `src/data/`. No SQL outside `src/data/`.
- Business rules go in `src/services/` and raise domain errors; `src/main.py` turns them into status codes (401 no session, 403 not allowed, 404 not found, 409 conflict, 422 invalid). Errors reach the client as `{"error": "<sentence a person can read>"}`.
- Every schema change is a new numbered file in `migrations/` (`001_init.sql`, ...). Never edit one that has run. `002_seed.sql` holds the demo accounts (password `splitmate-demo`, stored only as a hash). `006_demo_expenses.sql` adds example expenses to the demo groups and `007_demo_account.sql` adds `demo@splitmate.test` with two flats, two trips and three months of expenses; tests load only the seed files (`*_seed*.sql`), not 006 or 007.
- The UI is plain HTML, JavaScript and CSS tokens in `src/static/` (tokens in `src/static/css/tokens.css`). Tests live in `tests/`.
- Money is stored and computed as integer cents, never as floating point: 10.00 € is `1000`.

## Layers
<!-- Fill in the file or folder for each layer. -->
Requests arrive two ways and both end in the same place:

- HTTP route handler → service → data access → database
- MCP tool → **the same service** → data access → database

A route handler reads the request and turns a result into a status code. A service holds the
rules and knows nothing about HTTP or about MCP. Only the data layer writes SQL. An MCP tool
that talks to the database directly is a second, unguarded way into your data: never add one.

## The model feature
<!-- Provider, env var, and the call site. -->
- The provider is named in exactly one file: `src/services/receipt.py`.
- The key comes from an environment variable and is never committed or logged.
- Every call has a timeout and a deterministic fallback, so the app still works when the provider is down or rate-limited.
- The model's output is re-checked against real data before anything is saved or shown.
- Tests never call the provider: they pass in a fake client.

## The MCP server
<!-- Where it lives and how it authenticates. -->
- Lives in `mcp-server/server.py`, grew out of Exercise 1 (`find_lecture` and `list_categories` stay).
- It acts as the user whose session id is in `MCP_TOKEN`, checked by `auth_service.user_for_session`, like the cookie on the web.
- No SQL words in `mcp-server/`: the course check reads that folder for them.
- Every tool calls a service function; none touches the data layer or the database directly.
- It carries a user, and enforces exactly the same authorization rules as the HTTP API.
- Adding a tool means adding a row to the table in `SPEC.md` too.

## Tests and coverage
- Every acceptance criterion in `SPEC.md` has an id like `AC-3`, and a test whose title contains that id.
- The coverage gate runs in CI: 100% of the service layer, 80% overall.
- A test is evidence. Changing a test so the code passes destroys the evidence.

## Always ask before
- deleting files or folders
- editing a migration that has already run
- installing or removing dependencies
- pushing, tagging or changing CI
- anything that touches secrets or `.env`
- changing an authentication or authorization rule
- adding, renaming or removing an MCP tool
- changing a coverage threshold
- sending user data to a third-party model

## Never
- commit secrets, passwords, API keys or an OAuth client secret
- weaken or delete a test to make it pass
- lower a coverage threshold or switch off a CI job to make the build green
- add an MCP tool that reaches past the service layer
- log a prompt that contains somebody's personal data
