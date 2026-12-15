# Readiness report: SplitMate

Checked on 2026-12-15. Section 1 was checked on the live site; the other sections were measured on Windows with the app at http://localhost:3000 against the same Neon database.

## 1. Live URL and how to verify it

https://splitmate-evsz.onrender.com (Render, free web service from the `Dockerfile`, Frankfurt; deployed from commit `4b08258`).

- Open `/health`: it answers `{"status":"ok","db":"ok"}`.
- Sign in as `demo@splitmate.test` with password `splitmate-demo` (a demo account, no real data): Home shows +142,30 € owed, −377,87 € owe and four groups.
- Read a receipt photo in a group: the four fields are filled and labelled "suggested".

How I checked (2026-12-15, curl from my PC):
- `curl -s https://splitmate-evsz.onrender.com/health` → `{"status":"ok","db":"ok"}` in 0.19 s (the service was awake).
- `POST /api/auth/login` as the demo account → 200 with the session cookie; `GET /api/dashboard` → owed 14230, owe 37787, net −23557 cents, 4 groups, 5 recent expenses.
- `POST /api/receipts/read` with the test receipt → 5,05 €, 2026-12-12, "MERCADONA S.A.", food, in 1.9 s.
- `http://` redirects to `https://` with 301.
- After setting `PUBLIC_BASE_URL=https://splitmate-evsz.onrender.com` in Render (it was `http://localhost:3000`), `/auth/google/start` sends `redirect_uri=https://splitmate-evsz.onrender.com/auth/google/callback`, and the sign-in cookie is `HttpOnly; Max-Age=2592000; Path=/; SameSite=lax; Secure`.
- Google sign-in on the live site: after adding that redirect URI to the OAuth client in Google Cloud (the localhost one stays), opening `/auth/google/start` in a browser already signed in to Google came back to `/home` as "Signed in as" that Google account, with no `redirect_uri_mismatch`.

## 2. Environment variables

| Name | What it is for | Where the value comes from | Secret |
|---|---|---|---|
| `DATABASE_URL` | connection string of the Neon database | Neon dashboard, "Connection string" | yes |
| `PUBLIC_BASE_URL` | the app's own address; the Google redirect and invite links are built from it, and cookies get `Secure` when it is https | the Render address, no trailing slash | no |
| `GOOGLE_CLIENT_ID` | Google sign-in client | Google Cloud, Credentials, web client | no |
| `GOOGLE_CLIENT_SECRET` | Google sign-in client secret | Google Cloud, Credentials, web client | yes |
| `GEMINI_API_KEY` | key for the receipt reader | Google AI Studio | yes |
| `MODEL_NAME` | which Gemini model reads receipts (`gemini-3.5-flash-lite`) | chosen by me, see section 8 | no |
| `MCP_TOKEN` | session id the MCP server acts with | `python scripts/mcp_token.py demo@splitmate.test` | yes |
| `PORT` | port the container listens on | set by Render; the Dockerfile reads it (`${PORT:-3000}`) | no |
| `SESSION_SECRET` | listed in `.env.example` but not used: sessions are random ids stored in the `sessions` table | none | — |

How I checked:
- Started a second copy of the app with an unreachable `DATABASE_URL`. It refused to start: the log ends with `connection failed … Is the server running on that host` and `Application startup failed. Exiting.`, because migrations run at boot.
- Without `GEMINI_API_KEY`, `receipt.read_receipt` on a real receipt returns `{'suggestion': {}, 'note': 'Could not read the receipt, type it in'}` and the app keeps working (test AC-7).
- `git check-ignore .env` prints `.env`. No real value is in `.env.example`.

## 3. What happens when things fail

- **Database down at start.** The app does not start (see section 2). On Render a failed deploy keeps the previous version running.
- **Database down while running.** `/health` answers 503 `{"status":"error","db":"down"}`. Any page that needs data shows "Something went wrong. Try again." instead of a crash.
  How I checked: called `/health` with `database.ping` made to fail: 503 with that body. The unexpected 500 becomes that sentence in `api()` in `src/static/js/app.js`.
- **Bad deploy.** Not tried yet, because nothing is deployed. Plan: Render, Deploys, roll back to the previous deploy; auto-deploy only after CI passes, so a red test never reaches the site.
- **Garbage input.** Always a 422 with a sentence, never a crash.
  How I checked, with curl against localhost:
  - `{not json` → 422 `Some fields are missing or have the wrong type`.
  - `{"email":["x"],"password":5}` → the same 422.
  - An expense of −5 cents → 422 `The amount must be more than 0`.
  - A description of 3000 characters → 422 `Describe the expense in up to 80 characters`.
- **No network in the browser.** The page shows "Could not reach SplitMate. Check your connection and try again." (`api()` in `app.js`).
- **Model slow or down.** See section 8.

## 4. Four states of one screen

Screen: Home and the group lists, with the demo account and a new empty account.

- Loading: grey skeleton cards where the content will be ([loading](docs/ui/loading.jpg)).
- Content: totals, category bars, groups and latest expenses.
- Empty: a new account sees "You are not in any group yet. Create a shared flat or a trip, or open the invite link a friend sent you." with two buttons ([empty](docs/ui/empty.jpg)).
- Failed: creating a group without a name shows "Give the group a name of up to 60 characters" ([error](docs/ui/error.jpg)).
- Success, on the group page: "Saved: MERCADONA S.A., 5,05 €." and the balance updates without a reload ([success](docs/ui/success.jpg)).

How I checked: took each screenshot in the browser at 1280 px on 2026-12-15. The empty state used a fresh account, `empty-demo@splitmate.test`.

## 5. Request waterfall

Home, signed in as the demo account, localhost against Neon:

| Request | Start | End |
|---|---|---|
| `/home` (HTML) | 0 ms | 399 ms |
| `tokens.css`, `app.css`, `app.js`, `home.js` (in parallel) | 413 ms | 445 ms |
| `/api/auth/me` | 486 ms | 862 ms |
| `/api/dashboard` | 486 ms | 2257 ms |
| `/api/groups` (side bar) | 486 ms | 2255 ms |

That is 8 requests. The three API calls wait only for `home.js` and run in parallel. The page is complete at about 2.3 s.

Before a fix today, `/api/groups` waited for the dashboard and Home finished at 3539 ms. Moving `renderSidebar()` to the start of `home.js` saved 1.3 s. Most of the time is Neon: each query takes about 0.3-0.4 s from here, and the dashboard runs several.

How I checked: `performance.getEntriesByType('resource')` in the browser console after loading `/home`, before and after the change.

## 6. Security basics checked

- **Secrets.** `node checks/ex2.mjs` (32/32, includes the secret search) and `git grep` for the start of each key in tracked files: nothing found. `.env` is git-ignored.
- **HTTPS.** Render serves the site over HTTPS, and `http://splitmate-evsz.onrender.com/login` answers 301 to the https address (checked with curl). On the live site the sign-in cookie carries `Secure`, because `PUBLIC_BASE_URL` starts with https (checked with curl).
- **Unauthenticated callers.** Every write endpoint answers 401.
  How I checked: `DELETE /api/expenses/42` without a cookie → 401 `Sign in first`; `POST /api/groups/8/expenses` without a cookie → 401.
- **Signed-in non-owners.** Rejected separately, with 403.
  How I checked, signed in as marco:
  - Deleting expense 42, which demo paid, in a group marco belongs to → 403 `Only the person who paid can change or delete this expense`.
  - `DELETE /api/groups/5`, a group demo owns → 403 `Only the owner of the group can do this`.
  - These rules live in the services and have tests (AC-2, AC-3, AC-18, AC-24).
- **Session cookie.** After sign-in the header is `Set-Cookie: splitmate_session=(random id); HttpOnly; Max-Age=2592000; Path=/; SameSite=lax`.
  - `HttpOnly`: page JavaScript cannot read the session, so an XSS cannot steal it.
  - `SameSite=Lax`: other sites cannot send it with a form POST (CSRF).
  - `Secure`, on https only: it never travels over plain http.
  - The session is a row in `sessions`, so signing out really ends it.
- **Google sign-in.** `state` and PKCE S256. An account is linked by e-mail only when Google says it is verified (AC-6).
- **Invite links.** 16 random bytes (`secrets.token_urlsafe`), valid for 7 days. Only the owner can make one (AC-24). After sign-in, the way back accepts only a path on this site; `https://evil.test`, `//evil.test` and `/\evil.test` all land on Home (AC-25).
- **Passwords.** bcrypt in `src/services/auth_service.py`. The seed stores only the hash.
- **SQL.** Values always go in as parameters (`:name`). The f-strings in `src/data/users.py` and `expenses.py` only insert the fixed column list.

## 7. Known gaps, ranked by risk

1. **No rate limit on sign-in.** `POST /api/auth/login` accepts wrong passwords as fast as they come, so a weak password can be guessed.
   Next step: refuse an e-mail for 15 minutes after 10 failed attempts, in `auth_service.login`, with a test.
   How I checked: 30 wrong passwords for `empty-demo@splitmate.test` in a curl loop: 30 × 401, none refused, in 29 s.
2. **The Neon password was shared in a chat with an agent** while setting up `.env`, and has not been rotated. It is a test database with demo data only; risk accepted.
   Next step: reset it in Neon, Roles, before any real user signs up.
   How I checked: it is in the conversation history; Neon has not been changed since.
3. **An invite link cannot be revoked.** Anyone who gets a link can join for 7 days, and the owner can only remove them afterwards.
   Next step: a "Stop this link" button that deletes the row in `invites`.
   How I checked: read `group_service.join_with_invite`; there is no delete path for `invites` except deleting the group.
4. **The model provider is outside my control.** Today `gemini-3.5-flash` went from 3.7 s to 20-33 s per receipt, and every read fell back until I switched to Flash-Lite.
   Next step: watch the fallback rate; keep `MODEL_NAME` easy to change, as it is now.
   How I checked: timed `receipt.read_receipt` on the same receipt with both models (section 8).
5. **Cold start and a slow database.** Render's free plan sleeps after about 15 minutes, so the first request takes 30-60 s, and Home takes about 2.3 s against Neon.
   Next step: open the site before the defence; if it matters, merge the dashboard queries.
   How I checked: the waterfall in section 5. The cold start is Render's documented free-plan behaviour, not yet measured live.
6. **`checks/ex3.mjs` fails "the test suite passes" on Windows.** It cannot start `npm` there; on GitHub CI the same `npm test` passes.
   Next step: run the self-check in a codespace or on Linux.
   How I checked: `node checks/ex3.mjs` locally (17/18) and the green `test` job on GitHub Actions for the last push.

## 8. Model feature

- **Model.** `gemini-3.5-flash-lite` with vision, called only from `src/services/receipt.py`, with an 8 s timeout.
- **What leaves the app.** Only the receipt image. No name, e-mail or group. The image is not stored or logged.
- **Cost.** One real receipt used 1180 input tokens and 53 output tokens (`usageMetadata` of the response). At Google's list price on 2026-12-15 ($0.30 per million input tokens, $2.50 per million output tokens) that is about $0.0005 per receipt, or about 2000 receipts per dollar. The free tier covers testing.
- **Output checks.** The amount must be positive, the date must parse and not be in the future, and the category must be in the fixed list (otherwise `other`). Bad fields are left empty (AC-20, AC-21). Everything filled is labelled "suggested", and nothing is saved until the user presses Save.
- **When the provider is down.** With no key, a timeout or a 429, the form stays empty with "Could not read the receipt, type it in", and the user types the expense by hand ([failed](docs/ui/model-failed.jpg)).
  How I checked:
  - With `GEMINI_API_KEY` empty, `read_receipt` returned the note and no suggestion.
  - With `gemini-3.5-flash` taking 20-33 s, the page showed the note after 8 s.
  - With `gemini-3.5-flash-lite` the same receipt gave 5,05 €, 2026-12-12, "MERCADONA S.A.", food in 1.1-1.4 s ([suggested](docs/ui/model-suggested.jpg)).

## 9. MCP

- **Tools.** `mcp-server/server.py` exposes 7: `find_lecture` and `list_categories` (from Exercise 1), `my_groups`, `group_balance`, `list_expenses`, `add_expense` and `read_receipt`. Each calls the same service function as the matching HTTP route.
- **Who may call them and what a token grants.** The server runs locally over stdio, for one person's MCP client. It acts as the user whose session id is in `MCP_TOKEN`: an ordinary 30-day session that sees and changes exactly what that user can on the web, and nothing more. It never acts as an admin.
- **Not deployed, on purpose.** Over stdio it needs no network port, and the token never leaves the machine.

How I checked:
- `node mcp-server/check.mjs -- .venv/Scripts/python mcp-server/server.py` → 12/12.
- With the demo token, `my_groups` returned the four demo groups with balances +57,50, +66,70, −377,87 and +18,10.
- `group_balance` for Piso Benimaclet returned demo +66,70, lucia −73,88, marco +7,18 (sum 0).
- `add_expense` with shares that do not add up is refused with the same sentence as the API (AC-8).
