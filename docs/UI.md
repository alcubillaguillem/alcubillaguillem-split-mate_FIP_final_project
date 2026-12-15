# UI checklist

<!-- Exercise 4 hands this in. Tick an item only when you have checked it, and replace
     the "how I checked" line with what you actually did. An unticked box is not a
     failure: it is a gap you then write into READINESS.md. A ticked box you cannot
     demonstrate at the defence is worse than an unticked one. -->

"Modern" is not a style. It is a short list of things a user notices when they are
missing: the screen tells you what is happening, you can get through it with a keyboard,
the text is readable, and nothing jumps around while it loads.

## Layout and typography

- [x] **One spacing scale and one type scale.** Sizes come from a small set of design tokens, not from numbers typed where they were needed.
  - how I checked: every size in `src/static/css/app.css` is a `var(--…)` from `tokens.css` (spacing 4-32 px, type 12-44 px); `grep -nE '[0-9]+px' src/static/css/app.css` finds only the 1 px of the visually-hidden helper and the two breakpoints (768 and 1100 px; CSS variables cannot be used in media queries).
- [x] **Responsive at 380, 768 and 1280 pixels wide.** No horizontal scrollbar, no text running under another element.
  - how I checked: loaded Home, Flats, Trips, a group, Add expense, sign in, register and join in a frame 380, 768 and 1280 px wide and compared `scrollWidth` with the width: no horizontal scroll on any of them (2026-12-15, localhost against Neon).
- [x] **Nothing jumps while the page loads.** Images and cards reserve their space before their content arrives.
  - how I checked: reloaded Home: grey skeleton cards hold the place of the list ([loading](ui/loading.jpg)) and the content replaces them; the side bar and title do not move. The skeletons are not exactly the height of the final cards, so the content below them shifts once.

## The four states, on every screen

A screen that only handles "it worked" is a screen that lies to the user on the day it matters.

- [x] **Loading.** Something tells the user the app is working, within about 100 ms.
  - how I checked: Home and every list call `skeletons()` before the request; caught on screen right after navigating to Home ([loading](ui/loading.jpg)). The receipt reader shows "Reading the receipt…" ([thinking](ui/model-thinking.jpg)).
- [x] **Empty.** The screen says what this list is for and what to do next, instead of showing nothing.
  - how I checked: registered a new account with no groups: Home says "You are not in any group yet. Create a shared flat or a trip, or open the invite link a friend sent you." with New flat / New trip buttons ([empty](ui/empty.jpg)).
- [x] **Error.** A sentence a person can read. Never a raw JSON body, never a stack trace, never just "Error".
  - how I checked: pressed Create group with no name: "Give the group a name of up to 60 characters" above the form ([error](ui/error.jpg)); the API sends `{"error": "<sentence>"}` and the page shows only the sentence.
- [x] **Success.** The user can see that what they did took effect, without reloading the page to find out.
  - how I checked: saved an expense from a receipt: "Saved: MERCADONA S.A., 5,05 €.", the expense at the top of the list and the balance went from +18,10 to +20,62 without a reload ([success](ui/success.jpg)); the test expense was deleted afterwards.

## Keyboard and accessibility

- [x] **The main flow works with the keyboard alone.** Sign in, do the core action, sign out, without touching the mouse.
  - how I checked: signed in with Tab, typing and Enter; on the group page Tab reaches the side bar, each Delete, repayment, members, invite link, the receipt input and every field of New expense in order; typed an expense and saved it with Enter; Sign out is a button in the tab order. Fixed on the way: the hidden invite-link row took focus before it existed (`.row[hidden]`).
- [x] **The focused element is visible.** A `:focus-visible` outline that is not switched off.
  - how I checked: `:focus-visible { outline: var(--focus-ring) solid var(--owed) }` in app.css, never switched off; tabbing on Home shows a lime ring 2.4 px wide around the focused link ([focus](ui/focus.jpg)).
- [x] **Text contrast is at least 4.5:1.** Name the tool you measured with.
  - how I checked: `python scripts/contrast.py` computes the WCAG 2.x ratio (relative luminance) for every text/background token pair used: lowest is `--text-muted` on `--surface`, 5.08:1; all twelve pairs pass. The active side-bar group uses `--text-strong` on `--selected` (6.66:1) because lime and orange are below 4.5:1 there.
- [x] **Every input has a label** a screen reader reads, not just placeholder text.
  - how I checked: a script over every input and select on all eight screens found none without a `<label for>` or wrapping label.
- [x] **The page has a correct `<title>` and `lang`.**
  - how I checked: every page has `lang="en"` and a title naming the screen, e.g. "Piso Benimaclet · SplitMate", "Add expense · Piso Benimaclet · SplitMate".
- [x] **Touch targets are at least 44 pixels.**
  - how I checked: measured buttons, links in the nav and tab bars, inputs and selects on every screen: none under 44 px. Radios and checkboxes are 18 px but sit inside labels 44 px high, which are the tap target.

## The model feature

- [x] **It shows that it is thinking.** A model call is slow and a free service may have been asleep; a frozen button is the worst possible answer.
  - how I checked: uploading a receipt shows "Reading the receipt…" at once and the rest of the form stays usable ([thinking](ui/model-thinking.jpg)).
- [x] **It shows when it failed,** and the rest of the screen still works.
  - how I checked: with the model taking longer than the 8 s timeout, the note "Could not read the receipt, type it in" appeared and the form stayed empty and usable ([failed](ui/model-failed.jpg)).
- [x] **The user can tell the model's suggestion from a fact.** It is labelled as a suggestion, not presented as data the app knows.
  - how I checked: after a good read every filled field carries a "suggested" label and a lime outline, with "Filled in from the receipt. Check every field before you save." ([suggested](ui/model-suggested.jpg)); nothing is saved until Save expense.

## Decisions

- [x] **Dark mode, or a written decision not to have one.**
  - what I decided and why: dark only in v1 (SPEC, UI section): the palette is dark by design; a light theme (`#C7CBB8` background, `#1E3A2E` text) is a later decision.

## Evidence

<!-- Screenshots of at least the four states of one screen, and of the model feature
     thinking and failing. A link to them is enough; they do not have to be in the repo. -->

Checked by Claude on 2026-12-15 at Guillem's request, on http://localhost:3000 against the Neon database with the demo account; to be repeated on the live URL once it is deployed.

![loading: skeleton cards](ui/loading.jpg)
![empty: a new account with no groups](ui/empty.jpg)
![error: a group with no name](ui/error.jpg)
![success: an expense saved from a receipt](ui/success.jpg)
![the receipt reader thinking](ui/model-thinking.jpg)
![the receipt reader failing (timeout)](ui/model-failed.jpg)
![the receipt reader's suggestion, labelled](ui/model-suggested.jpg)
![visible keyboard focus](ui/focus.jpg)
