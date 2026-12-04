# Project context for Claude Code

CSC3074 Cloud Computing final group project (Sunway University): **Campus Event
Registration on AWS**. Two-person team:

- **Nuha Nizar** (this repo's owner, the person you are working with) – Application
  Developer & Data Lead: Flask app, database, S3/SQS code, tests, load tests.
- **Jaime (Jme)** – Cloud Architect & Security Lead: builds and runs everything in AWS
  (VPC, ALB, Auto Scaling across two AZs, RDS MySQL, S3, SQS, CloudWatch) from her
  AWS Academy Learner Lab.

Marking cares most about the cloud architecture working (scaling, failover, data
integrity) and about Nuha's own Git commits, deep dive and reflection.

## Rules – always follow

- **Never add `Co-Authored-By` lines or any Claude/AI attribution to commits, PRs,
  code comments or files.** Nuha asked for this explicitly.
- Commits are authored as `Nuha Nizar <nuhanizar4@gmail.com>` (already her git config).
- AI use **is** disclosed in the report instead: add a row to `docs/ai-use-log.md`
  for each work session (date, what Claude did, what Nuha checked).
- Explain steps to Nuha simply, one path at a time, as if for a beginner; she runs
  Windows + PowerShell + VS Code.
- Run `.venv\Scripts\python -m pytest` before every commit; all tests must pass.
- Never commit `.env`, keys, `*.pem`, `instance/` or `build/`.
- `REGISTRATION_MODE` must stay `safe` everywhere except the concurrency experiment.
- Keep `docs/nuha-checklist.md` up to date when something is finished.

## How to run (Windows PowerShell, from the repo root)

```powershell
docker compose up -d                                        # local MySQL on port 3307
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m flask --app app:create_app db upgrade
.venv\Scripts\python -m flask --app app:create_app run      # http://127.0.0.1:5000
.venv\Scripts\python -m pytest
```

Local accounts: admin `admin@cer.local` / `cloud2026`; student `amy@1example.com`.
Without `S3_BUCKET`/`SQS_QUEUE_URL`, files go to `instance/uploads/` and QR tickets
are made straight away, so everything works without AWS.

## Code map

| Path | What it is |
|---|---|
| `app/__init__.py` | `create_app()` factory, error pages, footer data |
| `app/config.py` | All settings from environment variables |
| `app/models.py` | `User`, `Event`, `Registration` (SQLAlchemy 2) |
| `app/auth/` | Sign up / log in / log out, `admin_required` |
| `app/events/` | Event list, detail, admin create/edit/delete, poster upload |
| `app/registrations/service.py` | **Capacity-safe registration** (conditional UPDATE + row lock + unique constraint). Core of Nuha's deep dive – do not weaken it |
| `app/registrations/routes.py` | Register, cancel, My registrations, attendees, CSV export |
| `app/storage.py` | S3 (presigned SigV4 links, 300 s) or local files |
| `app/tickets.py`, `worker/worker.py` | QR tickets via SQS and the worker |
| `app/health.py` | `/health` – the ALB health check (200 / 503) |
| `app/logging_setup.py`, `app/instance_info.py` | Request logs, IMDSv2 instance footer |
| `app/templates/` | Jinja templates (currently Pico CSS from CDN) |
| `migrations/` | Alembic migrations – any model change needs a new migration |
| `scripts/build_release.py` | Release zip for EC2 |
| `scripts/concurrency_experiment.py` | Safe vs naive experiment (test T7) |
| `deploy/` | Server files used by Jaime's EC2 user data – do not rename |
| `docs/handoff-jaime.md` | Contract with the AWS side – update it if anything it lists changes |

## Things that must keep working (AWS contract)

`/health` JSON and status codes; `app:create_app()` for Gunicorn; `python -m worker.worker`;
the environment variable names; the footer showing instance ID, AZ and version (used to
prove load balancing in the demo); all files stateless (no local disk on EC2).

## Current task: visual polish and a few extra features

Nuha wants the app to look and feel like a real website. Design brief:

- **Colour:** build the palette from a complementary pair on the colour wheel, e.g.
  deep blue (primary) and amber/orange (accent), with neutral greys. Define it once as
  CSS variables in `app/static/css/site.css` and use it everywhere. Check text contrast
  meets WCAG AA.
- **Layout:** proper header with logo text and navigation, a hero section on the home
  page, events as a responsive card grid with poster images (placeholder when none),
  a footer that keeps the instance/AZ/version line. Mobile friendly.
- **Clear states:** places-left progress bar, "Almost full" / "Full" / "Registered"
  badges, flash messages styled as dismissible alerts, friendly empty states.
- **Server-rendered Flask + Jinja only.** Plain CSS (Pico can be replaced or extended);
  small vanilla JS is fine; no React/Vue/build step. Keep CSRF tokens in every form.
- Ideas for extra functionality (pick a few that fit; ask Nuha first if a database
  change is needed, because it needs a migration and must be told to Jaime):
  - Search and filter events (text, date range, "has places left")
  - Countdown / "starts in 3 days" labels, past events archive
  - "Add to calendar" (.ics download) for registered students
  - Admin dashboard: totals per event, fill-rate bars
  - QR check-in page for admins (the planned optional extra: scanning a ticket marks
    the registration `checked_in`; the QR could hold a check-in URL)

After each change: run the app, check pages as admin and as a student, run pytest,
update the checklist and AI log, commit with a clear message (no AI attribution), push.
