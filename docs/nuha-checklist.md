# Nuha – Application & Data Lead checklist

My role: Flask app, database design, S3 and SQS code, testing tools, and my report sections.
Jaime builds and runs everything inside AWS. Tick a box (`[x]`) only when it works **and** the evidence is saved in `evidence/nuha/`.

**Status key:** ✅ done · 🔄 in progress · ⬜ not started

---

## 1. Local setup ✅

- [x] Git, Python 3.12, Docker Desktop, VS Code installed
- [x] Repo cloned; commits show Nuha Nizar and my own email
- [x] README.md and .gitignore
- [x] Local MySQL 8 in Docker (`docker compose up -d`, port 3307)
- [x] `.env` created from `.env.example` (never committed)

## 2. Core application ✅

- [x] Flask app skeleton (`app:create_app`)
- [x] `/health` returns 200 when the database answers, 503 when not, and logs why
- [x] Database tables: users, events, registrations (migration `6418649892e6`); campus map columns on events (migration `a1c3e5b7d901`); organiser contact and links (migration `b2d4f6a8c013`); event likes table (migration `c3e5a7b9d024`)
- [x] Rules in the database: unique email; one registration per student per event; `seats_taken` never above `capacity`
- [x] `flask create-admin` command
- [x] Sign up, log in, log out; hashed passwords; CSRF protection; safe `?next=` redirects
- [x] Events: list upcoming, details, admin create / edit / delete, students blocked (403)
- [x] Register and cancel with the capacity-safe transaction
- [x] My registrations page

## 3. Remaining features ✅ (core done; optional extra left)

- [x] **Event posters** – upload image (checked to be a real image, max 5 MB), store in S3 `posters/`, show through a 5-minute presigned link
- [x] **Instance footer** – every page shows the EC2 instance ID, Availability Zone and release version (IMDSv2; shows "local" on my laptop); `/health` also reports them
- [x] **Attendee list** (admin) – names, emails, status, registration count
- [x] **CSV export** (admin) – written to S3 `exports/`, downloaded through a presigned link; spreadsheet formula injection blocked
- [x] **Ticket queue** – after a registration commits, send a job to SQS (only after commit)
- [x] **Ticket worker** (`worker/worker.py`) – read SQS, make QR code, save `tickets/<id>.png`, set `ticket_key`, delete message only after success
- [x] **QR ticket** (signed ticket code) shown on My registrations through a 5-minute presigned link; "resend ticket" button if the job failed
- [x] Friendly error pages (403, 404, 413, 500 – no stack traces shown)
- [x] Structured request log: one line per request with time, instance ID, IP, method, path, status, duration → `/var/log/cer/app.log`
- [x] Optional extra: **QR check-in page** (`/admin/checkin`) – chosen over the waiting list because it needs no database change

## 3b. Polish and extra features (`docs/claude-code-spec.md`) 🔄

- [x] **Phase A – Design system:** `app/static/css/site.css` replaces Pico (no CDN); blue/amber complementary palette with WCAG AA contrast notes; buttons, cards, badges, dismissible alerts, form error state, tables, progress bar, empty state; keyboard focus and reduced-motion support
- [x] **Phase B – Layout:** header with logo mark, nav with current-page highlight, role badge and log out; menu button on phones/tablets (`aria-expanded`, Escape closes); coloured dismissible flash alerts; footer with about line and links, instance line unchanged; checked at 375 / 768 / 1280 px
- [x] **Phase C – Pages:** hero + event card grid (poster or initials placeholder, date chip, places bar, Full / Almost full / Registered badges); two-column event detail with admin panel; centred log in / sign up cards; two-column event form with poster preview; ticket-style My registrations; attendee summary cards and table; friendly 403/404/413/500 pages; empty states
- [x] **Phase D – Extra features:** search + date/places filters on `/` (shareable URL, bad dates ignored); "Today / Tomorrow / Starts in N days / Started" labels; `/events/past` archive; `/events/<id>/calendar.ics` (hand-written iCalendar, registered students or admins only); `/admin` dashboard (COUNT/SUM/AVG queries, CSS fill bars); `/admin/checkin` QR check-in (signed code check, row lock, camera scan with BarcodeDetector where supported)
- [x] **Phase E – Tests:** 44 new tests (84 in total) for search/filter, time labels, past events, `.ics` (content type, fields, escaping, folding, access), dashboard (403, totals), check-in (valid, already, forged, other key, cancelled, seats unchanged, 403) and layout (footer line, admin-only nav)
- [x] **Phase F – Load test:** `flask seed-load-test` / `flask clean-load-test`; `loadtest/locustfile.py` (login with CSRF, weighted browse/search/register+cancel tasks, failure report); `loadtest/README.md`; local run 20 users × 60 s → 466 requests, 0 failures
- [x] **Phase G – Docs:** README "Features" section, screenshot placeholders (`docs/screenshots/README.md`), local page addresses, load-test section; AI use log updated; `docs/handoff-jaime.md` unchanged (nothing in the AWS contract changed)
- [ ] **Screenshots to take myself** → `evidence/nuha/`: concurrency experiment (safe + naive), home page, event detail, check-in success, dashboard, Locust summary; and the 4 README screenshots → `docs/screenshots/`
- [x] **Phase H – Final verification (2026-12-05):** 84 tests pass; concurrency experiment `--mode safe` → CORRECT (10 of 10, 50 attempts); release zip builds and contains `app/static/`; every page loads as admin and as a student, `/health` 200; `git status` clean, no `.env` / `instance/` / `build/` / keys committed; footer line unchanged; no AI attribution in commits

## 3c. Spec v2 (`docs/claude-code-spec-v2.md`) ✅

- [x] **Phase 1 – One-command shipping:** `flask safe-upgrade` (MySQL `GET_LOCK('cer_migrate', 120)` → Alembic upgrade → release; SQLite skips the lock) runs as `ExecStartPre` in `cer-web.service` (worker never migrates); `scripts/ship.sh` (clean main → build → `deploy.sh app worker` → instance refresh on both ASGs → `/health` + footer version); GitHub Actions CI (tests, safe-upgrade on MySQL 8, concurrency experiment, release zip artifact); CI badge; "Shipping a new version" in README and hand-off. Checked locally: safe-upgrade on MySQL, two at once, and waits while another holds the lock
- [ ] Check the first CI run is green on GitHub and the release artifact downloads
- [x] **Phase 2 – Campus map and venue:** original sample plan `app/static/campus/campus.json` (8 placeholder buildings, paths, entrance, landmarks) loaded by `app/campus.py` (optional `CAMPUS_CONFIG`); migration `a1c3e5b7d901` adds nullable `events.building_id`, `room`, `directions`; admin form building dropdown (unknown ids rejected) + room + "Getting there"; event page map (inline SVG, building highlighted with a pin, others dimmed); `/map` page with clickable buildings and `?building=A` list (works without JavaScript); plain-text building list; demo events placed on the map; 18 new tests
- [ ] Check the map on desktop and phone, then put the real building names and positions into `app/static/campus/campus.json` (README "Campus map" TODO)
- [x] **Phase 3 – Organiser contact and social links:** migration `b2d4f6a8c013` adds nullable organiser name, email, phone and Instagram / Facebook / TikTok / X / LinkedIn / website links; checks in `app/events/links.py` (email format; phone digits, spaces, `+ - ( )`; links `https://` only, social links on their own domain or `www.`, no user/password/port, no `javascript:`/`data:`); "Organiser" card on the event page with hand-drawn SVG icons, `mailto:`/`tel:` links and `rel="noopener noreferrer nofollow"` + new tab; sample organisers on two demo events; 26 new tests. Email and phone are shown only to logged-in users (logged-out visitors see "Log in to see contact details"); name, social links and website stay public
- [ ] Check the Organiser card on an event (e.g. Build on AWS Hackathon) and try a bad link in the admin form
- [x] **Phase 4 – Share button and link previews:** Share button on the event page (next to Add to calendar) and on every event card: Web Share API where the browser has it, otherwise a menu with Copy link (with "Copied" message), WhatsApp, Telegram and Email; without JavaScript the plain link is shown (`static/js/share.js`, no third-party scripts). Open Graph + Twitter card tags on the event page (title, first 160 characters of the description, absolute URL from the request, poster). New `/events/<id>/poster` (302 to a fresh presigned S3 link, or the local file; 404 without a poster). Event pages are now public and read-only so previews work; registering, tickets, `.ics` and attendees still need a login. 13 new tests
- [ ] Share a local event link to myself on WhatsApp Web; the full preview (with poster) only works on a public address, so check again on the AWS load balancer after shipping
- [x] **Phase 5 – "Interested" (like) button:** migration `c3e5a7b9d024` adds the `event_likes` table (UNIQUE event + student, foreign keys cascade); `POST /events/<id>/like` toggles (login + CSRF required; a racing duplicate INSERT is caught as `IntegrityError` and treated as already liked); JSON for the page script, redirect back for plain form posts (works without JavaScript); heart with count on the event page and cards, logged-out visitors see the count and "Log in to like"; "Most popular" sort on the events list; "Interested" column on the dashboard; demo likes in `seed-demo`; 14 new tests
- [ ] Check likes in two browsers with two different student accounts (counts go up and down for both)
- [ ] Phase 6 – Waitlist (skipped for now, my decision on 2026-12-07)
- [x] **Phase 7 – Open-source readiness:** secrets and privacy scan of the whole Git history (`docs/secrets-scan-report.md`: no real secrets; detect-secrets hits are all test/demo values); `LICENSE` (MIT, Nuha Nizar and Jaimelynn Wong), `CONTRIBUTING.md` (run, test, additive migrations only), `SECURITY.md` (private reporting), `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), issue and pull request templates; home page campus label now comes from `campus.json` (`short_name`); `.env.example` lists every setting (with a test that keeps it complete); README: new screenshots (map, organiser card + share + likes, Most popular), "Use it for your own campus", contributing, license and credits
- [ ] **Before making the repo public:** read the scan report and decide on its 5 points; turn on GitHub private vulnerability reporting (Settings → Code security) so SECURITY.md works; Jaime agrees (her CloudFormation templates are in the repo)
- [x] **Phase 8 – Final checks (2026-12-08):** 171 tests pass and CI is green on every push; `concurrency_experiment.py --mode safe` → CORRECT (50 attempts, 10 places, 10 accepted, 10 rows, counter 10); `seed-demo` run again (safe twice); in the browser: created an event with building B, room, directions, organiser email and Instagram/X links → map highlights the Library, organiser card and links (`nofollow`, new tab), Interested 0 → 1, Share menu + Copy link ("Copied!"), register (5 → 4 left), `.ics` download, cancel (back to 5), delete; at phone width (375 px) home, Most popular, map, event pages and My registrations fit with no sideways scrolling, the dashboard table scrolls inside its box. Small fixes first: my Gmail removed from `CLAUDE.md` and this checklist, `amy@1example.com` → `amy@example.com` in the docs, decisions and "public only after marking and AWS teardown" added to the scan report
- [ ] **Still for me:** real building names/positions in `campus.json` (optional); send Jaime the ship message; after `scripts/ship.sh`, check the footer version, `/health`, a link preview and likes on the AWS address; making the repo public only after marking + `teardown.sh --everything` + Jaime agrees

## 4. Hand-off to Jaime for AWS 🔄

- [x] `scripts/build_release.py` → `build/app-<git short hash>.zip` (app/, worker/, migrations/, deploy/, requirements.txt, VERSION) – rehearsed: unzip, install, migrate, Gunicorn serving
- [x] Confirm settings names match Parameter Store: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `APP_SECRET_KEY`, `S3_BUCKET`, `SQS_QUEUE_URL`, `AWS_REGION`
- [x] Gunicorn entry point `app:create_app()` on 127.0.0.1:8000; worker entry `python -m worker.worker`; server files in `deploy/`
- [x] Commands Jaime runs once: `flask create-admin` (in `docs/handoff-jaime.md`); `flask db upgrade` is now automatic (`flask safe-upgrade` on every web start)
- [x] Shipping a new version is one command for Jaime: `scripts/ship.sh` (hand-off section 0)
- [x] `ship.sh` step 4 no longer uses an instance refresh (Learner Lab denies `autoscaling:StartInstanceRefresh`, found by Jaime shipping 584fd5e): it replaces servers one at a time (scale up by one → new server InService and healthy in `cer-web-tg` → terminate the old one with decrement), with a terminate-only fallback if those calls are denied too. Rehearsed with a fake AWS CLI (normal, three AccessDenied cases, group at max, timeout)
- [x] First real `ship.sh` run (8 Dec): scale-up works in Learner Lab; it stopped on the 2nd web server because AZ rebalancing removed an old server by itself. Fixed: AZRebalance suspended during replacement (resumed by a trap even on failure), remove the old server in the new one's AZ, skip servers Auto Scaling already removed
- [x] 19 Dec: latest main (5e4afb6) is running on AWS (footer version checked on both servers)
- [ ] Ask Jaime to send the `servers replaced using` line and the `Shipped` line from that run
- [x] Browser security headers added (CSP, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy); 173 tests; still needs a ship so AWS sends them
- [ ] Alerts: Jaime adds Nuha's email to the `cer-alerts` topic (console, now) and next session passes both emails in `ALERT_EMAILS` when deploying cer-monitoring
- [ ] Send Jaime `docs/handoff-jaime.md`. It covers: posters upload **through the app** (not browser → S3), so the bucket needs **no CORS rule**; instances need `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` on `posters/*`
- [ ] First release deployed by Jaime and checked on the ALB address

## 5. Tests and evidence 🔄

Automated (pytest): 166 passing so far.

- [x] Auth tests (6)
- [x] Event tests (7)
- [x] Registration tests (7), including capacity and duplicates
- [x] Storage tests with moto: posters, CSV exports and presigned URLs
- [x] Worker tests with moto (SQS message → QR in S3 → `ticket_key` set; failed job stays for retry; cancelled skipped)
- [ ] Concurrency experiment run on my laptop, screenshots saved (safe = CORRECT, naive = OVERBOOKED)
- [x] Locust load-test script `loadtest/locustfile.py` (log in, list, open event, search, register + cancel; login is the CPU-heavy step) – local 60 s run with 20 users: 0 failures
- [ ] **T1 Functional** on AWS – full flow + matching RDS rows and S3 objects
- [ ] **T7 Capacity under load** on AWS – naive vs safe through the load balancer
- [ ] **T9 Queue** with Jaime – stop/start worker; failing job lands in the dead-letter queue
- [ ] **Load data for T4/T6** – Locust users, requests/s, median and 95th-percentile response time, error rate at each step
- [ ] Results tables and graphs for the report

## 6. Group report – my sections ⬜

- [ ] Architecture Design: data model and storage parts (draft exists in the Final Architecture doc)
- [ ] Implementation: application structure and key code
- [ ] Evaluation: functional, load and concurrency results (T1, T7, load data)
- [ ] Code Documentation: repo structure, how to run locally (README done), libraries with attribution
- [ ] Challenges and Solutions: 1–2 real problems I hit, with the fix
- [ ] My Individual Contribution Statement with links to my commits
- [ ] AI tool disclosure (from `docs/ai-use-log.md`)

## 7. Individual report – `StudentID_FinalProject_Report.pdf` ⬜

- [ ] **Personal contribution (5%)** – what I built, with numbers (endpoints, tables, tests) and commit links; the bottleneck I found and fixed (overbooking race)
- [ ] **Deep dive (5%)** – concurrency-safe registration: the race, the conditional UPDATE + row lock + unique constraint, experiment numbers, alternatives (SELECT … FOR UPDATE, DynamoDB conditional writes, a queue that registers one at a time)
- [ ] **Reflection (10%)** – how cloud limits shaped my work: developing without AWS access, mocking S3/SQS, bugs that only appear with several instances, performance limits found in testing; viable alternatives
- [ ] Screenshots and code excerpts with captions
- [ ] AI disclosure for my parts

## 8. Presentation ⬜

- [ ] My slides: problem and goals; data design and capacity-safe registration; results
- [ ] Rehearse the demo twice, presenting Jaime's part once
- [ ] Recorded backup run of the demo

---

- [x] Demo data: `flask seed-demo` (8 events incl. full, almost full and past, generated posters, 60 demo students) and `flask clean-demo`

## Notes and decisions

- Without `SQS_QUEUE_URL`, tickets are made straight away inside the web app (laptop only); on AWS the worker makes them.
- Without `S3_BUCKET`, files are saved in `instance/uploads/` on the laptop (ignored by Git); on AWS they go to S3.
- Local database runs in Docker on port **3307**; on AWS the app uses RDS.
- `REGISTRATION_MODE=naive` exists **only** for the experiment. It must never be set on AWS.
- Weekly reflection notes: keep a private note of problems, limits hit and decisions made – the reflection is 10% of the subject.
