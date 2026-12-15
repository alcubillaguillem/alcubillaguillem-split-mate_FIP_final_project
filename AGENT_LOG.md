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

## 2026-12-15 · CI fix and Spec vs result
- Goal: get CI green after the first push of the app.
- Delegated: Claude Code read the failed run: `npm test` used Python 3.14, which `pgserver` does not support; it changed `scripts/run_tests.py` to build the test environment with Python 3.9-3.12. After that push, test, coverage and mcp passed.
- At Guillem's request, Claude drafted the "Spec vs result" and "Architecture" sections of SPEC.md from what was built and verified; Guillem reviews them.
- Changed by hand: nothing.

## 2026-12-15 · Full review against the requirements and SPEC
- Goal: check every lecturer requirement and every SPEC item against the code, remove what is not needed, finish what was missing.
- Removed: four data functions no code used (`count` in users, sessions and expenses, `count_shares`), 15 lines.
- Added: member balance chips and a receipt drop zone on desktop, who owes on the balance card, sign out on the mobile group page, `Dockerfile`, `.dockerignore`, `Makefile` with the coverage gates.
- Fixed: 44 px touch targets for tabs and Delete; contrast of balances on `--selected` (3.3:1, now `--text-strong`); placeholder colour; visible focus for the hidden file input; remaining raw sizes in CSS moved to tokens.
- Checked: 68 tests, coverage 100% services and 98% overall; no horizontal scroll at 380, 768 and 1280 px on all five screens; smoke test on Neon (login, groups, add expense, balances, repayment, then both deleted again).
- Changed by hand: nothing.

## 2026-12-15 · Slice 5: flats and trips, Home, invite links
- Goal (Guillem): separate flats from trips, a Home tab with a dashboard, fix "I cannot create a flat", a way to share a group with a flatmate, an app the flatmate can install, and a demo example.
- Bug found: the group form read `name.value`; in a browser `name` is `window.name`, a string, so the name was always empty and the API answered 422. Fields renamed to `group-name` and `group-currency`.
- Delegated: Claude Code wrote migrations 004-006, `src/services/dashboard_service.py`, the invite-link functions in `group_service.py`, `home.html`, `join.html`, the Flats/Trips tabs, the Home/Flats/Trips navigation, the web manifest and icons, AC-23 to AC-26 and `tests/test_slice5.py`.
- Decisions it took: only the owner creates an invite link (same rule as inviting by e-mail); a link works for 7 days; the way back after sign-in is a `next` path that must start with one `/`; no service worker; `Cache-Control: no-cache` on every response after the browser showed stale pages.
- Checked: 78 tests, coverage 100% services; on Neon at 1366 and 375 px: create a flat, tabs, Home, invite link opened by marco after sign-in, who joins and lands in the group (test flat deleted afterwards).
- Changed by hand: nothing.

## 2026-12-15 · Demo account and polish of slice 5
- Goal (Guillem): the Flats / Trips tabs looked like two plain links; an account with data to see the dashboards.
- Cause: his browser still had the old `app.css`, which had no style for link tabs. CSS and JS links now carry `?v=N`, so a new version is always fetched.
- Delegated: Claude Code wrote `007_demo_account.sql` (demo@splitmate.test, 2 flats, 2 trips, 39 expenses, 2 repayments), grouped thousands in amounts, capitalised categories, Home in two columns on desktop, net balance across the row on a phone, short dates in Latest expenses, a narrower Flats / Trips switch.
- Checked: screenshots of Home, Flats, Trips and a group at 1366 and 375 px; no horizontal scroll; shares add up to each amount in every group; 78 tests; ex2 32/32.
- Went wrong: one edit commented out the end of `money()` and Home went blank; caught on the next screenshot and fixed.
- Changed by hand: nothing.

## 2026-12-15 · Deploy prep, UI checklist, model latency
- Goal (Guillem): finish what was left before hand-in.
- Delegated: Claude Code wrote `render.yaml` and `docs/deploy-render.md`, rewrote the two non-goals that the slice 5 features contradicted, ran every check in `docs/UI.md` on localhost (screens at 380/768/1280 px, keyboard-only sign-in and add expense, labels, titles, 44 px targets, contrast with the new `scripts/contrast.py`) and saved the screenshots in `docs/ui/`.
- Found and fixed: `gemini-3.5-flash` took 20-33 s, so every receipt hit the 8 s timeout; `MODEL_NAME` is now `gemini-3.5-flash-lite` (1.1-1.4 s, same fields). The hidden invite-link row took keyboard focus (`.row[hidden]`). Home loaded the side bar after the dashboard; now in parallel (3.5 s → 2.3 s).
- Not done by the agent, on purpose: READINESS.md and DEFENSE.md (the course asks Guillem to write them; Claude left him notes with the verified facts outside the repository). Exercise 5 waits for the peer's repository.
- Checked: 78 tests, coverage 99% of `src`, 100% of services; ex2 32/32, ex3 17/18, ex4 11/14, ex5 3/6, MCP 12/12.
- Changed by hand: nothing.

## 2026-12-15 · READINESS.md and DEFENSE.md drafted by the agent
- Goal: Guillem asked Claude explicitly to write READINESS.md and DEFENSE.md ("hazlos tú"), after being told the course asks the student to write them. Both are Claude's drafts; Guillem must read every line, change what he would not say himself, and be able to back each claim.
- Checked for READINESS: app started with an unreachable database (refuses to start); `/health` with the database failing (503); garbage JSON and bad values (422 with a sentence); deletes as a non-payer and non-owner (403) and without a cookie (401); the Set-Cookie header; 30 wrong passwords in 29 s, none refused (new top gap); one real receipt call used 1180 + 53 tokens, about $0.0005 at the list price of 2026-12-15.
- DEFENSE.md: first person, from SPEC, AGENT_LOG and the code; the last section names `scripts/run_tests.py` as the part Guillem has not read yet.
- Checks: ex4 27/29 (live URL, `.env` false positive), ex5 3/6 (REVIEW.md and the test/fix commits wait for the peer review).
- Changed by hand: nothing.

## 2026-12-15 · Live deploy checks on Render
- Goal: Guillem deployed to https://splitmate-evsz.onrender.com and asked Claude to set `PUBLIC_BASE_URL` in Render himself.
- Done: in the Render dashboard (signed in by Guillem), changed only `PUBLIC_BASE_URL` from `http://localhost:3000` to the live address and saved; Render redeployed. No other variable was read or changed.
- Checked with curl: `/health` ok; demo sign-in and `/api/dashboard` match localhost; receipt read in 1.9 s; http → https 301; Google redirect now points at the live callback; cookie has `Secure`.
- Files: `course.json` liveUrl; READINESS section 1, security HTTPS line and gap 2; DEFENSE gap 2. `node checks/ex4.mjs` 33/34 (only the `.env` false positive).
- Also at his request: added the live callback URI to the Google OAuth client (localhost kept) and saved; opening `/auth/google/start` on the live site came back signed in. Gap removed from READINESS and DEFENSE.
