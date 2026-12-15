# Defence notes

## What it does

SplitMate is for Erasmus students who share a flat or go on a trip together: each of them writes down what they paid, the app splits it and shows who owes whom. In the demo I sign in as `demo@splitmate.test`, show Home with what I owe and what I am owed across my four groups, read a receipt photo into a new expense, and share an invite link that my flatmate opens to join the flat.

## The three files I will open

1. `src/services/expense_service.py`, because it shows a rule being enforced. `add_expense` checks that the caller is a member (403), that the amount and date are valid (422), splits the amount equally and gives the leftover cent to the payer, and refuses shares that do not add up. `update_expense` and `delete_expense` let only the payer change an expense. The route and the MCP tool both call this same function, so they cannot disagree.
2. `src/routes/group_routes.py` next to `src/data/groups.py`, because they show the boundary between layers. The route only reads the session (`current_user`) and passes the body on; it has no rule of its own. The data module is the only place with SQL. Between them sits `src/services/group_service.py`.
3. `src/services/receipt.py`, my choice, because it holds the whole model feature in one place: the Gemini call with an 8 second timeout, the fallback sentence, and the checks on every field before the user sees anything.

## Decisions I can defend

- **Stack.** I chose Python with FastAPI, SQLAlchemy Core and PostgreSQL on Neon, with plain HTML, CSS and JavaScript in the browser.
  - FastAPI because I know Python best and it validates JSON bodies for me.
  - SQLAlchemy Core and not the ORM, so the SQL is visible and I can explain each query.
  - No front-end framework, because five screens do not need one and every line in `src/static/` is something I can read.
  - I would add a framework if the screens started sharing a lot of state.
- **Where the rules live.** In `src/services/` and nowhere else.
  - Routes in `src/routes/` and the MCP tools in `mcp-server/server.py` only call services.
  - The only place that skips the layer on purpose is `GET /health`, which calls `database.ping()` directly because it has no business rule.
  - I rejected checks in the route handlers because the MCP server would then need its own copy of them.
- **Authentication and authorization.**
  - Password sign-in with bcrypt, plus Google with `state` and PKCE.
  - Both end in the same session: a random id in the `sessions` table, sent as an HttpOnly, SameSite=Lax cookie.
  - I chose sessions in the database over JWT because signing out really ends a session.
  - A Google account is linked to an existing account by e-mail only when Google says the e-mail is verified; otherwise someone could take over an account by creating a Google account with that address.
  - 401 means "sign in first", 403 means "signed in, but this is not yours": only the payer edits an expense, only the owner invites, removes members or deletes the group.
- **The model, and why that one.** Gemini Flash-Lite with vision reads a receipt photo and suggests amount, date, merchant and category.
  - I chose Gemini because it reads images, it has a free tier, and one call costs about $0.0005 (1180 input and 53 output tokens, measured).
  - I started with `gemini-2.5-flash`, which answered 404 for my key, then `gemini-3.5-flash`, which became too slow (20-33 s) on 2026-12-15. Flash-Lite answers in about 1.3 s with the same result.
  - Only the image leaves the app. Every field is checked, and everything filled is labelled "suggested". If the key is missing, the call times out or the provider says 429, the user just types the expense.
- **What the MCP server exposes, and what it deliberately does not.**
  - It exposes seven tools: find a lecture and list categories (from Exercise 1), my groups, a group's balances, the expense list, add an expense and read a receipt from a file path.
  - It acts as one ordinary user through `MCP_TOKEN`, so it can never see a group that user is not in.
  - It deliberately has no tools to delete expenses, remove members or delete groups. Those are destructive and I want a person to click them in the UI.
- **The database shape.**
  - `users`, `groups` and `memberships` (the many-to-many between them, with a role, owner or member).
  - `expenses` with `expense_shares`, one row per member and their part in cents.
  - `sessions`, and `invites` for the join links.
  - Money is always integer cents, never floating point, so 10,00 € is `1000` and shares always add up exactly.
  - A repayment is stored as an expense with one share, which is why balances can reach zero and someone can leave a group.
  - Every change is a numbered migration in `migrations/`.

## How I know it works

- **Tests.** 78 pytest tests. Every acceptance criterion AC-1 to AC-26 has at least one test with its id in the name, so `pytest -k AC_24` shows the evidence for one criterion.
- **Coverage.** `make coverage` gives 100% of the service layer, lines and branches, and 99% of `src`. Coverage only says which lines ran; the tests check results, for example exact balances in cents and that nothing is saved after a refused request.
- **The model and Google sign-in.** Tested with fake clients, never the real services. By hand, a real receipt gave 5,05 €, 2026-12-12, MERCADONA S.A., food, and Google sign-in worked on localhost.
- **The UI.** Clicked through at 380, 768 and 1280 px with no horizontal scroll. Signed in and added an expense with the keyboard only. Contrast measured with `scripts/contrast.py`, the WCAG formula; the lowest pair is 5.08:1. The evidence is in `docs/UI.md` and `docs/ui/`.
- **Checks.** CI on GitHub runs the tests, the coverage gates and the MCP check on every push. `node mcp-server/check.mjs` passes 12/12.

## What is wrong with it

The full list, ranked, is in `READINESS.md`, section 7. The top three:

1. There is no limit on wrong passwords: 30 wrong sign-ins in 29 s were all accepted for checking. I would lock an e-mail for 15 minutes after 10 failures.
2. The Neon password went through a chat with the agent and I did not rotate it. It is a test database, and I accepted that risk.
3. An invite link cannot be stopped: anyone who gets it can join for 7 days. I would add a button that deletes the link.

## The thing in this repository I did not write and cannot explain

`scripts/run_tests.py` and the way the tests get a database. The agent made the tests start a throwaway PostgreSQL with `pgserver`, and when CI failed on Python 3.14 it made the script look for an older Python and build its own virtual environment. I know why (pgserver only ships for Python 3.9 to 3.12), but I have not read how the script finds the interpreter on Windows and on the GitHub runner. I will read it line by line before the defence.
