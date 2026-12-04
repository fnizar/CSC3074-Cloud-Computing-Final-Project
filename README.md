# Campus Event Registration on AWS

CSC3074 Cloud Computing – Final Group Project

Students browse campus events, register for a place, cancel, and receive a QR ticket.
Admins create events with posters, set capacity, and export attendee lists.
The application runs on EC2 instances behind an Application Load Balancer across two
Availability Zones, scales with Auto Scaling, stores files in S3 and data in RDS MySQL.

## Team

| Member | Role |
|---|---|
| Jaime Wong | Cloud Architect & Security Lead – AWS infrastructure, networking, security, scaling, monitoring |
| Nuha Nizar | Application Developer & Data Lead – Flask app, database design, S3/SQS integration, testing |

## Tech stack

Python 3.12, Flask, MySQL 8, SQLAlchemy, boto3, Gunicorn, Nginx,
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

## Deploying

`python scripts/build_release.py` builds the release zip. See
[docs/handoff-jaime.md](docs/handoff-jaime.md) for how it runs on EC2.

## Security

No passwords, keys or credentials are stored in this repository.
All secrets come from environment variables locally and from AWS Systems Manager
Parameter Store on AWS.
