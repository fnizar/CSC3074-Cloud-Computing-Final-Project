# Campus Event Registration on AWS

CSC3074 Cloud Computing – Final Group Project

Students browse campus events, register for a place, cancel, and receive a QR ticket.
Admins create events with posters, set capacity, and export attendee lists.
The application runs on EC2 instances behind an Application Load Balancer across two
Availability Zones, scales with Auto Scaling, stores files in S3 and data in RDS MySQL.

## Features

**Students**
- Browse upcoming events as cards (poster, date, places-left bar, Full / Almost full badges)
- Search by title, venue or description; filter by date range and "only events with places left" (the search stays in the URL, so it can be shared)
- Register and cancel – capacity-safe, so an event can never be overbooked even with many servers
- My registrations: ticket-style cards with a QR code, status (Registered / Checked in) and **Add to calendar** (`.ics` file)
- Past events archive; friendly labels such as "Today", "Tomorrow", "Starts in 3 days"

**Admins**
- Create, edit and delete events with a poster image (preview before upload, stored in S3)
- Dashboard: upcoming events, total registrations, check-ins and average fill rate, with fill-rate bars per event
- Attendee list with summary cards and CSV export (to S3, downloaded through a 5-minute presigned link)
- **QR check-in** at the door: paste or scan the ticket code (camera scanning where the browser supports `BarcodeDetector`); forged, cancelled and repeated tickets are rejected

**Cloud and operations**
- Every page footer shows the EC2 instance ID, Availability Zone and release version (proves load balancing)
- `/health` endpoint for the load balancer; one structured log line per request
- QR tickets made in the background by a worker reading from SQS
- Responsive design (phone, tablet, laptop), keyboard accessible, WCAG AA colour contrast, no external CSS or fonts

### Screenshots

| Home page | Event detail |
|---|---|
| ![Home page with event cards](docs/screenshots/home.png) | ![Event detail page](docs/screenshots/event-detail.png) |
| **Admin dashboard** | **QR check-in** |
| ![Admin dashboard](docs/screenshots/dashboard.png) | ![Successful check-in](docs/screenshots/checkin.png) |

## Team

| Member | Role |
|---|---|
| Jaime Wong | Cloud Architect & Security Lead – AWS infrastructure, networking, security, scaling, monitoring |
| Nuha Nizar | Application Developer & Data Lead – Flask app, database design, S3/SQS integration, testing |

## Tech stack

Python 3.12, Flask, MySQL 8, SQLAlchemy, boto3, Gunicorn, Nginx, plain CSS and vanilla
JavaScript (no front-end framework or build step), Locust for load testing,
AWS (EC2, ALB, Auto Scaling, RDS, S3, SQS, CloudWatch, Parameter Store, CloudFormation)

## Repository structure

| Folder | Contents |
|---|---|
| app/ | Flask web application |
| worker/ | QR ticket worker (reads jobs from SQS) |
| tests/ | Automated tests (pytest) |
| loadtest/ | Load-test script (Locust) |
| infrastructure/ | CloudFormation templates |
| scripts/ | Build, deploy and teardown scripts |
| deploy/ | Files copied onto EC2 instances (systemd, Nginx, CloudWatch) |
| docs/ | Architecture diagrams and design decisions |
| evidence/ | Screenshots and logs for the report (no secrets) |

## Running locally (Windows PowerShell)

Needs Python 3.12 and Docker Desktop.

```powershell
Copy-Item .env.example .env                     # local settings (never committed)
docker compose up -d                            # local MySQL 8 on port 3307
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m flask --app app:create_app db upgrade
.venv\Scripts\python -m flask --app app:create_app create-admin
.venv\Scripts\python -m flask --app app:create_app run      # http://127.0.0.1:5000
```

Without `S3_BUCKET` and `SQS_QUEUE_URL`, files are saved in `instance/uploads/` and QR
tickets are made straight away, so the whole app works without AWS.

Tip: add `--debug` to the `run` command while working on templates or CSS, so changes
show up when you refresh the page.

| Page | Address |
|---|---|
| Events (home, search) | http://127.0.0.1:5000/ |
| Past events | http://127.0.0.1:5000/events/past |
| My registrations | http://127.0.0.1:5000/my/registrations |
| Admin dashboard | http://127.0.0.1:5000/admin |
| QR check-in | http://127.0.0.1:5000/admin/checkin |
| Health check | http://127.0.0.1:5000/health |

## Demo data

```powershell
.venv\Scripts\python -m flask --app app:create_app seed-demo    # 8 events with posters, 60 demo students
.venv\Scripts\python -m flask --app app:create_app clean-demo   # remove it all again
```

Demo student login: `demo-1@example.com` / `demo12345`. Real users and events are never touched.

## Tests

```powershell
.venv\Scripts\python -m pytest
```

S3 and SQS are faked with [moto](https://github.com/getmoto/moto), so tests need no AWS account.

Concurrency experiment (deep dive, test T7):

```powershell
.venv\Scripts\python scripts\concurrency_experiment.py --mode safe
.venv\Scripts\python scripts\concurrency_experiment.py --mode naive
```

## Load testing

A [Locust](https://locust.io) script simulates many students logging in, browsing,
searching and registering. Full instructions: [loadtest/README.md](loadtest/README.md).

```powershell
.venv\Scripts\python -m flask --app app:create_app seed-load-test --students 200 --events 5 --capacity 1000
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://127.0.0.1:5000 --headless --users 20 --spawn-rate 5 --run-time 60s --csv loadtest/results/local
.venv\Scripts\python -m flask --app app:create_app clean-load-test
```

Against AWS, use `--host http://<ALB address>`. Logging in uses scrypt password hashing,
which is CPU-heavy, so ramping up users pushes the web instances past the 50 % CPU
scaling target.

## Deploying

`python scripts/build_release.py` builds the release zip. See
[docs/handoff-jaime.md](docs/handoff-jaime.md) for how it runs on EC2.

## Security

No passwords, keys or credentials are stored in this repository.
All secrets come from environment variables locally and from AWS Systems Manager
Parameter Store on AWS.
