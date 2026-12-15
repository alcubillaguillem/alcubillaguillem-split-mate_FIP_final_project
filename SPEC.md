# SplitMate · Shared expenses for Erasmus students

## Project option
Own project, approved by the lecturer: SplitMate. Erasmus students who share a flat or a trip record what each of them paid; the app splits each expense and shows who owes whom.

## Goals
- A student signs in, sees the groups they belong to (a flat or a trip) and, for each one, how much they owe or are owed.
- A member adds an expense to one of their groups: who paid, the amount, the date, the category and how it is split between members; the balances of every member update at once.
- The owner of a group invites members by e-mail, removes members and deletes the group.
- A member reads a receipt photo with the model, which pre-fills amount, date, merchant and category for them to check before saving.

## Non-goals
- No real payments or bank integration: the app only says who owes whom; settling up happens outside the app.
- No currency conversion: every group has one currency, chosen when it is created.
- No e-mail, push or in-app notifications: members open the app to see changes.
- No native mobile app: one web UI that also works on a phone screen and can be added to the home screen (a web manifest, no service worker, no offline mode).
- No chat or comments between members, on groups or on expenses.
- No recurring expenses (monthly rent is entered each month by hand).
- No "simplify debts" algorithm in v1: the app shows each member's balance, not a minimal list of transfers.
- No search, filters or charts beyond the category bars on Home: a group's expenses are one list, newest first.
- No storing of receipt images: the photo is sent to the model once and then discarded.

## Constraints
- Python 3.12 with FastAPI and SQLAlchemy, PostgreSQL on Neon (connection string in `DATABASE_URL`), and plain HTML, CSS and JavaScript in the UI.
- Money is stored as integer cents, never as floating point: 10.00 € is `1000`.
- Passwords are stored only as a bcrypt hash, never as readable text.
- Every schema change is a numbered SQL migration file (`001_init.sql`, `002_seed.sql`, ...). A migration that has run is never edited.
- Business rules live in the service layer; routes and MCP tools only call services.
- No secret is committed: `.env.example` holds placeholders only, and `node checks/ex2.mjs` finds no secret in the repository.
- Automated tests never call the model and never delete rows from the development database.

## The model feature
- Model: Gemini Flash with vision (exact model name in `MODEL_NAME`), called from `src/services/receipt.py` and nowhere else.
- Input: the receipt photo a member uploads, and nothing about any user. The image is the only data that leaves the app.
- Output: a suggested amount, date, merchant and category, shown in the expense form for the member to correct. The amount must be a positive number, the date must parse and not be in the future, and the category must be one of the fixed list; anything else is left empty, and an unknown category becomes `other`.
- When it fails: no key, a timeout of 8 seconds or a 429 all leave the form empty with the note "Could not read the receipt, type it in". Nothing is saved until the member presses save. The image is never stored or logged, because a receipt can show the last digits of a card.

## Auth
- Local: e-mail and password (at least 8 characters), stored as a bcrypt hash. A session is a row in `sessions`; the browser holds only its random id in an HttpOnly cookie, so signing out deletes the row and the session really ends.
- Provider: Sign in with Google, the authorization-code flow on the server with `state` and PKCE.
- Linking: a Google sign-in is matched on Google's account id; the first time, it is linked to the account with the same e-mail only if Google marks that e-mail as verified. An unverified address is never linked to an existing account, so one person stays one account.

## MCP tools
The server acts as one user: `MCP_TOKEN` is that user's ordinary session id, never a shared secret and never an admin. Every tool calls the same service function as the HTTP route.

| Tool | What it does | Who may call it |
| --- | --- | --- |
| `my_groups` | Lists the groups the signed-in user belongs to, with each group's currency and the user's balance in it | the token's owner |
| `group_balance` | Shows every member's balance in one group: what they paid minus their shares | a member of that group |
| `list_expenses` | Lists the expenses of one group, newest first, with payer, amount, date and category | a member of that group |
| `add_expense` | Adds an expense to a group with its shares, refusing shares that do not add up to the total | a member of that group |
| `read_receipt` | Reads a receipt image and returns the suggested amount, date, merchant and category without saving anything | the token's owner |

## UI
Plain HTML, CSS and JavaScript served by FastAPI, with every colour, size and radius as a design token (CSS custom property) in one file, `src/static/css/tokens.css`. Direction "Forest": dark, calm and precise. The approved mock-ups are on the design canvas https://claude.ai/artifact/4NHN1Rhk7TTgZbHSPjb3Fe (direction D).

**Palette.** Every text colour passes 4.5:1 on the background it sits on.

| Token | Value | Used for |
| --- | --- | --- |
| `--bg` | `#0F1F17` | page background |
| `--surface` | `#1E3A2E` | cards, side bar, inputs' panel |
| `--selected` | `#3E5A3F` | active group, active tab, member chips |
| `--line` | `#6B7F67` | borders and icons only, never text (3.95:1) |
| `--text` | `#C7CBB8` | body text (10.3:1 on `--bg`) |
| `--text-strong` | `#EEF0E6` | titles and amounts |
| `--text-muted` | `#9DAA97` | secondary text (7.0:1 on `--bg`, 5.1:1 on `--surface`) |
| `--neutral` | `#3D4337` | chips and icons of debts |
| `--owed` | `#C9DA6A` | "you are owed", primary buttons (11.2:1) |
| `--owe` | `#E39A6B` | "you owe" (7.4:1) |

A balance is never told apart by colour alone: it always carries its sign and a label ("+42,50 you are owed", "−22,00 you owe"), and the two colours differ in lightness as well as hue.

**Type.** Space Grotesk for titles and big amounts, Inter for everything else, with tabular figures so amounts line up. One type scale: 12, 13, 15, 17, 20, 26, 44 px. One spacing scale: 4, 8, 12, 16, 24, 32 px. Radii: 14 px for inputs and icons, 20–28 px for cards, full pill for buttons, tabs and chips.

**Icons.** App icon: a coin split into two halves (bone and lime on forest green), also the favicon. Interface icons: one outline set, 24 × 24, 1.75 px stroke with round ends: groups, expense, read receipt, add, balance, sign out. Every icon-only button has an `aria-label`.

**Mobile (below 768 px)**: one column and one main action. Group detail: a top bar (back, group name, menu), the balance card with the user's balance in large type and who owes them, pill tabs Expenses / Balances / Members, expenses as cards grouped by week, and two buttons fixed at the bottom: "Add expense" and a camera button that opens the receipt reader. Touch targets are at least 44 px.

**Desktop (768 px and wider)**: everything at once. A side bar with my groups and my balance in each, New group and Sign out. The group page shows the title with two figures (my balance, spent this month), the expense list newest first with each member's balance as chips, and the New expense form always open on the right, with the receipt drop zone; fields the model filled are outlined in lime and labelled "suggested".

**Navigation**: Home, Flats and Trips. On a phone they are a bar fixed at the bottom of Home and the group lists; on desktop they are the first links of the side bar.

**Screens**: sign in, register, Home (totals, my share this month as bars, my groups, latest expenses), my groups with two tabs Flats / Trips (with create group, where the kind is chosen), join a group (from an invite link), group detail (expenses, balances, members; the owner shares an invite link, invites by e-mail and removes there) (expenses, balances, members; the owner invites and removes there), and add expense (with the receipt reader). Each screen handles its four states: loading (skeleton cards), empty (a sentence saying what to do next), error (one readable sentence, never raw JSON) and success (the change shows without reloading).

**Dark only in v1**: the palette is dark by design; a light theme (`#C7CBB8` background, `#1E3A2E` text) is a later decision. The checklist is in `docs/UI.md`.

## Architecture
<!-- Exercise 3. One request traced through every layer, naming the file for each one,
     plus one place where your own code does not match this layering. -->
Traced request: a member adds an expense, `POST /api/groups/1/expenses`.

1. Browser: `src/static/js/expense-form.js` sends the form as JSON through `api()` in `src/static/js/app.js`, with the session cookie.
2. Route: `src/routes/group_routes.py` (`add_expense`) gets the caller from `current_user` in `src/deps.py` (no valid session: 401) and passes the body on, with no rule of its own.
3. Service: `src/services/expense_service.py` (`add_expense`) checks membership through `require_member` in `src/services/group_service.py` (403), validates amount, date and category, splits equally with the leftover cent to the payer, and refuses shares that do not add up (422).
4. Data: `src/data/expenses.py` (`create`) inserts into `expenses` and `expense_shares` in one transaction; this is the only place the database is touched.
5. Back to the client: 201 with the saved expense as JSON (`id`, `description`, `amount_cents`, `spent_on`, `category`, `payer_email`, ...). A domain error from `src/errors.py` becomes `{"error": "<sentence>"}` with its status in `src/main.py`.
6. Browser again: `mountExpenseForm` in `expense-form.js` shows "Saved" and calls `onSaved`, which is `refresh()` in `src/static/js/group.js`. It fetches the group and its expenses again; the state lives in the module variable `group` and in the DOM, and `renderExpenses` and `renderBalances` draw the list and the balance card in `src/static/group.html`.

The MCP tool `add_expense` in `mcp-server/server.py` enters at step 3 and calls the same `expense_service.add_expense`.

Where the code does not match this layering: `GET /health` in `src/routes/pages.py` calls `database.ping()` in `src/data/database.py` directly, skipping the service layer. I left it: it only checks that the database answers and holds no business rule. In the same way, `src/routes/auth_routes.py` calls `src/google_client.py` to talk to Google; only the decision about the account (link, create or refuse) is in `src/services/auth_service.py`.

## Acceptance criteria
- [AC-1] A member who adds an expense whose shares do not add up to the total gets 422 with "The shares must add up to the total", and no new row appears in `expenses` or `expense_shares`.
- [AC-2] A signed-in user who is not a member of a group and adds an expense to it gets 403, and no new row appears in `expenses`.
- [AC-3] A member who edits or deletes an expense paid by another member gets 403 and the expense is unchanged; the same request with no session gets 401.
- [AC-4] A member whose balance in a group is not zero and who presses "Leave group" gets 409 with "Settle your balance first", and their row in `memberships` is still there.
- [AC-5] The group screen shows each member's balance (paid minus shares), and the balances of one group always add up to 0.
- [AC-6] Signing in with Google with a verified e-mail that already has a password account signs into that account, and no second row appears in `users`.
- [AC-7] With no model key set, uploading a receipt leaves the expense form empty and shows "Could not read the receipt, type it in"; no row appears in `expenses` until the member presses save.
- [AC-8] The MCP tool `add_expense` refuses shares that do not add up to the total with the same sentence the API returns, and adds no row.

### Slice 1: sign-in and my groups list
- [AC-9] A visitor who opens `/groups` without signing in lands on `/login`; `GET /api/groups` with no session returns 401.
- [AC-10] After signing in with a seeded account, `/groups` shows only the groups that account belongs to, each with its name and number of members.
- [AC-11] A wrong password on `/login` shows "Wrong email or password", and no new row appears in `sessions`.
- [AC-12] Deleting that user's row in `memberships` for one group and reloading `/groups` removes that group from the screen.

### Slice 2: adding expenses and balances
- [AC-13] A member adds an expense split equally between the members they tick; it appears at the top of the group's expense list, and each ticked member's share is the amount divided by their number, with the leftover cent going to the payer.
- [AC-14] An amount of 0 or less, a date in the future or a category outside the fixed list gets 422, and nothing changes in `expenses`.
- [AC-15] The payer who deletes their own expense sees it disappear from the list, and every balance of the group goes back to what it was before it was added.

### Slice 3: groups and members
- [AC-16] A signed-in user creates a group with a name and a currency, becomes its owner and sees it in My groups.
- [AC-17] The owner invites a registered user by e-mail and that user then sees the group in My groups; an e-mail with no account gets 404 and nothing is added to `memberships`.
- [AC-18] A member who is not the owner and tries to invite, remove a member or delete the group gets 403, and nothing changes.
- [AC-19] The owner who removes a member sees them disappear from the member list, and their row in `memberships` is deleted; a member with a non-zero balance cannot be removed (409).
- [AC-22] A member who gave money back outside the app records a repayment to another member: it is stored as an expense with one share, for the member paid back, and both balances move by that amount, so a balance can reach 0 and the member can leave (AC-4).

### Slice 4: the receipt reader
- [AC-20] A good model answer fills amount, date, merchant and category; an answer that is not valid JSON fills nothing, and a date that does not parse or is in the future is left empty while the other valid fields are still filled.
- [AC-21] An unknown category in the model's answer becomes `other`.

### Slice 5: flats and trips, Home and invite links
- [AC-23] Every group is a flat or a trip, chosen when it is created; any other kind is 422 and creates nothing. My groups has two tabs, Flats and Trips, each listing only my groups of that kind.
- [AC-24] The owner of a group creates an invite link (`/join/<token>`, a random token that works for 7 days). A signed-in user who opens it and presses Join becomes a member; opening it again when already a member adds nothing. A member who is not the owner gets 403; an unknown or expired token is 404 and adds nobody.
- [AC-25] Someone who opens an invite link without a session goes to sign in (or register, or Google) and comes back to the link afterwards; only a path on this site is accepted as the way back, anything else lands on Home.
- [AC-26] Home, the page after sign-in, shows per currency what I am owed, what I owe and the net across all my groups, my share spent this month per category, each group with my balance, and the 5 newest expenses of my groups; nothing from a group I am not in.

## Traceability
<!-- Filled in from Exercise 3 onward: each AC id, and the test that names it. -->
| Criterion | Test |
| --- | --- |
| AC-1 | `tests/test_slice2.py::test_AC_1_shares_that_do_not_add_up_are_refused_and_nothing_is_saved` |
| AC-2 | `tests/test_slice2.py::test_AC_2_a_non_member_cannot_add_an_expense` |
| AC-3 | `tests/test_slice2.py::test_AC_3_only_the_payer_can_edit_or_delete_and_no_session_is_401` |
| AC-4 | `tests/test_slice3.py::test_AC_4_leaving_with_a_balance_is_409_and_the_membership_stays` |
| AC-5 | `tests/test_slice2.py::test_AC_5_balances_are_paid_minus_shares_and_add_up_to_zero` |
| AC-6 | `tests/test_google.py::test_AC_6_a_verified_google_email_reaches_the_existing_account_and_adds_no_user` |
| AC-7 | `tests/test_slice4.py::test_AC_7_without_a_model_key_the_form_is_empty_with_a_note_and_nothing_is_saved` |
| AC-8 | `tests/test_mcp.py::test_AC_8_add_expense_refuses_bad_shares_with_the_same_sentence_and_saves_nothing` |
| AC-9 | `tests/test_slice1.py::test_AC_9_without_a_session_groups_redirects_to_login_and_the_api_is_401` |
| AC-10 | `tests/test_slice1.py::test_AC_10_a_seeded_account_sees_only_its_own_groups_with_member_counts` |
| AC-11 | `tests/test_slice1.py::test_AC_11_a_wrong_password_is_refused_and_creates_no_session` |
| AC-12 | `tests/test_slice1.py::test_AC_12_deleting_a_membership_row_removes_the_group_from_my_list` |
| AC-13 | `tests/test_slice2.py::test_AC_13_equal_split_newest_first_and_the_leftover_cent_goes_to_the_payer` |
| AC-14 | `tests/test_slice2.py::test_AC_14_bad_amount_future_date_or_unknown_category_is_422` |
| AC-15 | `tests/test_slice2.py::test_AC_15_the_payer_deletes_an_expense_and_the_balances_go_back` |
| AC-16 | `tests/test_slice3.py::test_AC_16_a_new_group_makes_me_its_owner_and_shows_in_my_groups` |
| AC-17 | `tests/test_slice3.py::test_AC_17_the_owner_invites_a_registered_user_who_then_sees_the_group` |
| AC-18 | `tests/test_slice3.py::test_AC_18_a_member_who_is_not_the_owner_gets_403` |
| AC-19 | `tests/test_slice3.py::test_AC_19_the_owner_removes_a_settled_member` |
| AC-20 | `tests/test_slice4.py::test_AC_20_a_good_answer_fills_the_four_fields` |
| AC-21 | `tests/test_slice4.py::test_AC_21_an_unknown_category_becomes_other` |
| AC-22 | `tests/test_slice2.py::test_AC_22_a_repayment_moves_both_balances_towards_zero` |
| AC-23 | `tests/test_slice5.py::test_AC_23_a_group_is_a_flat_or_a_trip_and_each_tab_lists_its_own`, `test_AC_23_any_other_kind_is_422_and_nothing_is_created` |
| AC-24 | `tests/test_slice5.py::test_AC_24_the_owner_shares_a_link_and_whoever_opens_it_joins`, `test_AC_24_only_the_owner_creates_a_link`, `test_AC_24_an_unknown_or_expired_link_is_404_and_adds_nobody` |
| AC-25 | `tests/test_slice5.py::test_AC_25_opening_a_link_without_a_session_goes_to_sign_in_and_comes_back` |
| AC-26 | `tests/test_slice5.py::test_AC_26_home_adds_up_my_groups_and_shows_only_my_expenses`, `test_AC_26_home_without_groups_and_without_a_session` |

## Spec vs result
<!-- After the agent builds the slice: which criteria passed, which it missed or reinterpreted, and what you changed in this spec because of it. -->
Built in one pass for the first four slices (68 tests), then slice 5 (78 tests in total) (one or more per AC id), CI green on test, coverage and mcp.

- **Passed as written:** AC-1 to AC-21. Each has a test named after it (see Traceability).
- **Checked by hand:** against Neon on 2026-12-14 (migrations ran, `/health` ok, sign-in as lucia, `/groups` lists her two groups); the UI clicked through at 375 px and 1366 px (add expense, balances, members, 409 on removing a member who owes).
- **Missed by the spec, added:** AC-4 had no way out. Without a way to record money given back, a balance never reaches 0, so nobody could leave a group. AC-22 (record a repayment) was added to this spec because of it.
- **Reinterpreted:**
  - Desktop: the "New expense" form sits beside the list only from 1100 px. Between 768 and 1100 px it goes under the list, because at 800 px the list was squeezed to a few characters.
  - MCP `read_receipt` takes the path of an image file on the computer, since an MCP client has no upload form.
  - `MCP_TOKEN` comes from `scripts/mcp_token.py`, which signs in once and prints an ordinary session id.
- **Rules the agent added that the spec did not ask for:** inviting someone already in the group gets 409; the owner cannot remove themselves (422) or leave (409), only delete the group.
- **Not verified yet:** the receipt reader and Google sign-in have only run against fakes in tests, not against the real Gemini and Google, because the keys are not set.
- **Tooling:** `pgserver` (the local PostgreSQL for tests) ships for Python 3.9 to 3.12 only; CI's `npm test` used Python 3.14 and failed, so `scripts/run_tests.py` now builds its environment with a supported Python.
- **Review on 2026-12-15:** added what the UI section asked for and was missing (each member's balance as chips on desktop, a drop zone for the receipt photo, who owes on the balance card, sign out on the mobile group page); tabs and the Delete link raised to 44 px; balances on the active group in the side bar drawn in `--text-strong`, because lime and orange are below 4.5:1 on `--selected`.
- **Slice 5 on 2026-12-15 (AC-23 to AC-26):** the bug that stopped Guillem creating a group was in the page, not the API: the script read `name.value`, and in a browser `name` is `window.name` (a string), so the name was always sent empty and the API answered 422. The fields now have their own ids (`group-name`, `group-currency`). Added migrations 004 (kind and invites), 005 (the demo trip is a trip) and 006 (demo expenses for the seed groups; tests do not load it). The web app can be installed on a phone (`manifest.webmanifest`, icons 192 and 512 px); no service worker. Pages and static files now send `Cache-Control: no-cache`, because the browser kept showing the old pages after an update. Checked by hand against Neon at 1366 px and 375 px: create a flat, the two tabs, Home, an invite link opened by marco after signing in, who lands in the group.
- **Demo account (2026-12-15):** migration 007 adds `demo@splitmate.test` (password `splitmate-demo`) in two flats and two trips with 39 expenses over three months, every category and two repayments, so Home shows real totals and bars. Asset links carry a version (`app.css?v=9`): Guillem's browser kept the old CSS and showed the Flats / Trips tabs as plain links.
- **Model (2026-12-15):** `gemini-2.5-flash` answered 404 for this key; `gemini-3.5-flash` worked in the morning (3.7 s) but later took 20-33 s, past the 8 s timeout, so every receipt fell back. `MODEL_NAME` is now `gemini-3.5-flash-lite`: the same four fields on the test receipt in 1.1-1.4 s.
- **Changed in this spec because of the build:** the code lives in `src/`, not `app/`, because CI measures coverage on `src`; AC-22 added; Traceability filled in.
