# Spec for Claude Code – finish and polish the Campus Event Registration app

Owner: Nuha Nizar (Application Developer & Data Lead). Read `CLAUDE.md` first: its
rules apply to everything here (no AI attribution in commits, commits as Nuha, tests
before every commit, beginner-friendly explanations, Windows + PowerShell).

Also read before starting:
- `docs/nuha-checklist.md` – what is done and what is left
- `docs/handoff-jaime.md` – the contract with the AWS side (must not break)

## First prompt (Nuha pastes this into Claude Code)

```
I'm Nuha. This is my CSC3074 Cloud Computing group project (Campus Event Registration on AWS). I've attached claude-code-spec.md – it's the full plan for what you need to do.

Before starting:
1. Run git pull so you have the latest code.
2. Read CLAUDE.md, docs/claude-code-spec.md, docs/nuha-checklist.md and docs/handoff-jaime.md.
3. Check Docker's MySQL is running (docker compose ps) and run the tests (.venv\Scripts\python -m pytest) so we know everything passes before you change anything.

Then do Phase A (design system) only.

Rules:
- Never add Co-Authored-By or any AI attribution to commits or files.
- Explain each step to me simply, like I'm a beginner. I'm on Windows with PowerShell.
- Run the tests before every commit.
- When Phase A is finished, stop and tell me exactly what to open in the browser to check it. Don't start Phase B until I say so.
```

After each phase Nuha replies, e.g. "looks good, do Phase B", or says what to change.

## How to work

1. Do the phases **in order**. One phase = one or more small commits.
2. At the end of every phase: run the app, check the pages as **admin**
   (`admin@cer.local` / `cloud2026`) and as a **student** (`amy@1example.com`), run
   `.venv\Scripts\python -m pytest`, update `docs/nuha-checklist.md` and add a row to
   `docs/ai-use-log.md`, commit, push, then **stop and tell Nuha what to look at** in the
   browser before starting the next phase.
3. **Ask Nuha before** anything that changes the database schema, adds an environment
   variable, adds a dependency that runs on EC2, or changes anything listed in
   `docs/handoff-jaime.md`. None of the phases below need any of these.
4. Never weaken `app/registrations/service.py` (capacity-safe registration). New
   features must call it, not reimplement it.
5. Server-rendered Flask + Jinja only. Plain CSS, small vanilla JS. No React/Vue, no
   Node build step. Every form keeps its CSRF token.

---

## Phase A – Design system

Goal: one stylesheet that makes the site look like a real product.

- Create `app/static/css/site.css` and **remove Pico** from `base.html`.
- **Palette from a complementary pair** on the colour wheel, defined once as CSS
  variables in `:root`:
  - Primary deep blue (around `#1E3A8A`, with a lighter `#2F55C8` and a tint `#E8EEFB`)
  - Accent amber/orange (around `#F59E0B`, darker `#B45309` for text on light backgrounds)
  - Neutrals: page `#F7F8FB`, surface `#FFFFFF`, border `#E3E7EF`, text `#111827`,
    muted text `#4B5563`
  - Status: success green, danger red, info = primary
  - Every text/background pair must meet **WCAG AA** (4.5:1 for body text). Put a short
    comment in the CSS listing the pairs and their contrast ratios.
- Typography: system font stack (no external font downloads), clear type scale
  (h1–h4, body 16px, small).
- Components (CSS classes, documented with a comment block at the top of the file):
  buttons (primary, accent, outline, danger, small), cards, badges (`Full`,
  `Almost full`, `Registered`, `Checked in`, `Cancelled`, `Past`), dismissible alerts,
  form fields with error state, tables, progress bar, empty-state block, page header.
- Visible keyboard focus styles; respects `prefers-reduced-motion`.

**Done when:** every existing page uses the new stylesheet and nothing looks broken;
all tests pass.

## Phase B – Layout

- `base.html`:
  - Header: logo text "Campus Events" (with a small inline SVG mark), nav links
    (Events, My registrations, and for admins: Dashboard, New event, Check-in), user
    name with role badge, log out button. On small screens the nav collapses into a
    menu button (vanilla JS, accessible with `aria-expanded`).
  - Flash messages as dismissible alerts, coloured by category (`success`, `error`,
    `info`).
  - Footer: short "About" line, links, and **keep the existing line**
    "Served by instance … in … · version …" exactly (it proves load balancing in the
    demo and is checked by a test).
- Responsive: looks right at 375px (phone), 768px (tablet) and 1280px (laptop).

**Done when:** header, alerts and footer work on all pages at all three widths.

## Phase C – Pages

- **Home (`/`)**: hero section (headline, one sentence, "Browse events" button; for
  logged-out visitors also "Sign up"), then the search/filter bar (Phase D1), then a
  responsive **card grid** of upcoming events. Each card: poster image (a neat
  placeholder with the event's initials when there is no poster), date chip, title,
  venue, "starts in N days" label (D2), places-left **progress bar**, status badge
  (Full / Almost full when ≥ 80% taken / Registered for the current student), and a
  "View details" button.
- **Event detail**: two-column layout on wide screens (poster left, details right),
  big Register / Cancel button, places-left bar, badges, "Add to calendar" button when
  registered (D3), admin actions (Attendees, Edit, Delete) grouped in a panel.
- **Sign up / Log in**: centred card forms with clear error messages.
- **Create / Edit event**: two-column form on wide screens, poster preview of the
  chosen file before upload (vanilla JS), helpful hints under fields.
- **My registrations**: ticket cards that look like event tickets (event, date,
  venue, status badge, QR code, Add to calendar, Cancel).
- **Attendees**: summary cards (registered, checked in, cancelled, places left),
  styled table, Export CSV button.
- **Error pages** (403, 404, 413, 500): friendly illustration-free layout with a
  button back to events.
- **Empty states** everywhere a list can be empty.

**Done when:** every page matches the design system; tests pass.

## Phase D – Extra features (no database changes needed)

### D1. Search and filter events
- On `/`, a GET form with: text search (title, venue, description), date from, date
  to, and a checkbox "Only events with places left".
- Implemented with SQLAlchemy filters on the existing columns; parameters stay in the
  URL so a search can be shared. Empty or invalid dates are ignored, not errors.
- Show "N events found" and a "Clear filters" link.

### D2. Time labels and past events
- Human labels: "Today", "Tomorrow", "Starts in 3 days", "Started" (helper function
  with tests).
- `/events/past`: archive of past events (newest first), read-only, linked from the
  footer or home page.

### D3. Add to calendar
- `GET /events/<id>/calendar.ics` for a logged-in student who is registered (or any
  admin): returns a valid iCalendar file (`text/calendar`), with UID, DTSTAMP,
  DTSTART, DTEND (assume 2 hours), SUMMARY, LOCATION, DESCRIPTION. Write it by hand
  (no new dependency). Escape commas, semicolons and newlines as the iCalendar spec
  requires.

### D4. Admin dashboard
- `GET /admin` (admin only): totals (upcoming events, total registrations, check-ins,
  average fill rate), and a table of upcoming events with fill-rate bars, places left,
  and links to Attendees / Edit. Pure server-side, CSS bars (no chart library).
- Queries use aggregates (`COUNT`, `SUM`) rather than loading every row.

### D5. QR check-in (the planned optional extra)
- The QR content stays as it is (`CER-TICKET:<signed id>`) – **no new settings**.
- `GET /admin/checkin` (admin only): page with
  - a text box to paste/type the ticket code, and
  - a "Scan with camera" button that uses the browser's `BarcodeDetector` API when
    available (vanilla JS, `getUserMedia`); if the browser does not support it, the
    button is hidden and the text box still works.
- `POST /admin/checkin`: verify the signed code with `read_ticket_code()`; then
  - invalid/forged code → red alert "This is not a valid ticket"
  - registration cancelled → red alert
  - already `checked_in` → amber alert "Already checked in at …" (do not change)
  - otherwise set status to `checked_in` → green alert with the student's name and event
- Changing `registered` → `checked_in` must not change `seats_taken` (the place is
  still taken). Cancel must stay impossible after check-in (already true in the
  service). Use a row lock (`with_for_update`) so two scanners cannot both check in.
- Attendees page shows the checked-in count; My registrations shows "Checked in".

**Done when:** each feature has tests (see Phase E) and works in the browser.

## Phase E – Tests

Keep all existing tests passing. Add tests for:
- Search/filter: text match, date range, places-left filter, bad dates ignored
- Time-label helper: today / tomorrow / N days / started
- Past events page shows only past events
- `.ics`: content type, required fields, escaping, only registered students or admins
- Dashboard: admin only (student 403), totals correct
- Check-in: valid → checked_in; second scan → "already"; forged code rejected;
  cancelled rejected; `seats_taken` unchanged; student gets 403
- Layout: footer still contains "Served by instance"; nav shows admin links only to admins

## Phase F – Load-test script (Locust)

- Add `locust` to `requirements-dev.txt` (not `requirements.txt`).
- Add a CLI command `flask seed-load-test --students 200 --events 5 --capacity 1000`
  that creates students `loadtest-<n>@example.com` with one shared password from the
  option `--password` (default `loadtest123`) and a few future events. Safe to run twice.
  Also `flask clean-load-test` to delete them.
- `loadtest/locustfile.py`:
  - `StudentUser`: logs in once (CSRF token taken from the login form), then weighted
    tasks: browse home (5), open an event (3), search (2), register for a random event
    then cancel (1), My registrations (1).
  - Login itself is CPU-heavy (scrypt password hashing), which is what pushes web
    CPU above the 50% scaling target; document that in a comment.
  - Host comes from `--host` (local `http://127.0.0.1:5000`, AWS `http://<ALB address>`).
  - Report requests that fail.
- `loadtest/README.md`: one simple path to run it locally and against AWS, headless
  example with `--users`, `--spawn-rate`, `--run-time` and `--csv results/run1`, and
  which numbers to copy into the report (users, requests/s, median, 95th percentile,
  error rate per step). `loadtest/results/` is git-ignored except a `.gitkeep`.

**Done when:** a 60-second local run with 20 users completes with no errors.

## Phase G – Documentation and evidence

- README: add a "Features" section with a short list and 3–4 screenshots placeholders
  (`docs/screenshots/…`), update "Running locally" if anything changed, add the
  load-test section.
- `docs/nuha-checklist.md`: tick everything finished.
- `docs/ai-use-log.md`: one row per session.
- `docs/handoff-jaime.md`: only if something in it changed (it should not).
- Remind Nuha to save these screenshots in `evidence/nuha/` (Claude cannot take them):
  concurrency experiment safe + naive, home page, event detail, check-in success,
  dashboard, Locust summary.

## Phase H – Final verification

Run and report the results to Nuha:
1. `.venv\Scripts\python -m pytest` – all pass (state the count)
2. `.venv\Scripts\python scripts\concurrency_experiment.py --mode safe` → CORRECT
3. `.venv\Scripts\python scripts\build_release.py` – builds; zip contains `app/static/`
4. App running: every page loads as admin and as student; `/health` returns 200
5. `git status` clean; no `.env`, `instance/`, `build/` or secrets committed
6. Footer line unchanged; no AI attribution anywhere in commits or files

## Out of scope (do not do)

- Anything inside AWS (that is Jaime's)
- Renaming or moving files in `deploy/`, changing `/health`, environment variable names,
  or the worker entry point
- Database schema changes (ask Nuha first if one becomes necessary)
- Changing the registration algorithm
- Writing Nuha's report, deep dive or reflection text (she writes those; Claude can
  review drafts when asked)
