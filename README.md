<p align="center">
  <img src="docs/assets/hero.svg" alt="Campus Events – event registration that scales across servers, survives failures and never overbooks" width="100%">
</p>

<p align="center">
  <a href="https://github.com/fnizar/CSC3074-Cloud-Computing-Final-Project/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/fnizar/CSC3074-Cloud-Computing-Final-Project/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-1E3A8A"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-1E3A8A?logo=python&logoColor=white">
  <img alt="Runs on AWS" src="https://img.shields.io/badge/runs%20on-AWS-F59E0B?logo=amazonwebservices&logoColor=white">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/features.md">Features</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/deployment.md">Deployment</a> ·
  <a href="docs/README.md">Docs</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

<br>

**Campus Events** is an open-source event registration platform for universities. Students
browse events on a campus map, register in one click and get a QR ticket. Organisers create
events, track interest and check people in at the door.

The interesting part is underneath. Registration opens at 9 am and hundreds of students
arrive at once, so the app runs on a fleet of servers across two data centres that grows
and shrinks with demand. Any server can fail mid-rush without losing a single registration,
and the database guarantees that nobody is ever given a place that doesn't exist.

<p align="center">
  <img src="docs/assets/showcase.png" alt="An event page: poster, places left, register button, campus map, organiser details, share and interested buttons" width="92%">
</p>

## Highlights

<table>
  <tr>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-scale.svg" width="40" alt=""><br>
      <b>Scales on demand</b><br>
      <sub>A load balancer spreads traffic over 2–4 servers in two Availability Zones. Auto Scaling adds servers when CPU climbs and removes them when it's quiet.</sub>
    </td>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-shield.svg" width="40" alt=""><br>
      <b>Survives failure</b><br>
      <sub>Servers keep no state of their own, so a failed one is replaced automatically while the others keep serving. Files live in S3, data in RDS.</sub>
    </td>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-lock.svg" width="40" alt=""><br>
      <b>Never overbooks</b><br>
      <sub>One conditional database transaction per registration. 50 simultaneous requests for 10 places → exactly 10 accepted. <a href="docs/architecture.md#never-overbooking">How it works</a></sub>
    </td>
  </tr>
  <tr>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-map.svg" width="40" alt=""><br>
      <b>Campus map</b><br>
      <sub>Every event is pinned to its building on a map drawn from one JSON file. No map service or API key, and easy to adapt to any campus.</sub>
    </td>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-share.svg" width="40" alt=""><br>
      <b>Built to be shared</b><br>
      <sub>QR tickets, Add to calendar, a native share sheet with rich link previews, organiser contacts and an Interested count.</sub>
    </td>
    <td width="33%" valign="top">
      <img src="docs/assets/icon-ship.svg" width="40" alt=""><br>
      <b>One-command releases</b><br>
      <sub><code>scripts/ship.sh</code> builds, uploads and rolls out a release with zero downtime, replacing servers one at a time (Learner Lab blocks instance refreshes, so it does the rolling update itself). Database migrations run themselves, one server at a time.</sub>
    </td>
  </tr>
</table>

## Quick start

You need Python 3.12 and Docker. No AWS account is required: locally, files are stored on
disk and QR tickets are generated straight away.

```bash
cp .env.example .env
docker compose up -d                      # MySQL 8 on port 3307
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
flask --app app:create_app db upgrade
flask --app app:create_app create-admin
flask --app app:create_app seed-demo      # optional: 8 events, 60 students
flask --app app:create_app run            # → http://127.0.0.1:5000
```

Run the tests with `python -m pytest`. AWS services are mocked, so the whole suite runs
offline. More in the [development guide](docs/development.md).

## Architecture

<p align="center">
  <img src="docs/diagrams/architecture-aws.png" alt="AWS architecture diagram" width="100%">
</p>

| Layer | Service | Role |
|---|---|---|
| Traffic | Application Load Balancer | Health-checked routing across two Availability Zones |
| Compute | EC2 + Auto Scaling | Stateless Flask web tier (2–4 servers) and a queue-driven worker tier |
| Data | RDS for MySQL | Users, events and registrations; TLS with certificate checks |
| Files | S3 | Posters, QR tickets and exports, served through 5-minute presigned links |
| Background | SQS + dead-letter queue | QR tickets generated off the request path |
| Operations | CloudWatch, SNS, Parameter Store, CloudFormation | Metrics, alarms, logs, secrets and repeatable infrastructure |

Full write-up: [architecture](docs/architecture.md) · [deployment](docs/deployment.md)

## Built with

[Flask](https://flask.palletsprojects.com) · [SQLAlchemy](https://www.sqlalchemy.org) ·
[Alembic](https://alembic.sqlalchemy.org) · [MySQL 8](https://dev.mysql.com) ·
[Gunicorn](https://gunicorn.org) + [Nginx](https://nginx.org) · [boto3](https://github.com/boto/boto3) ·
[moto](https://github.com/getmoto/moto) · [Locust](https://locust.io) ·
[AWS CloudFormation](https://aws.amazon.com/cloudformation/)

## Documentation

| | |
|---|---|
| [Features and screenshots](docs/features.md) | Everything students and admins can do |
| [Architecture](docs/architecture.md) | AWS design, request flow, overbooking protection, security |
| [Development guide](docs/development.md) | Local setup, demo data, database, tests, load tests |
| [Deployment](docs/deployment.md) | Releases with `ship.sh`, safe migrations, CI |
| [Campus map](docs/campus-map.md) | Set the app up for your own campus |

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), which covers local
setup, tests and the rules that keep releases safe (for example, migrations must be
additive). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md) and report security issues
privately as described in [SECURITY.md](SECURITY.md).

## Team

| | Role |
|---|---|
| **Nuha Nizar** | Application and data: Flask app, database design, S3/SQS integration, testing, release tooling |
| **Jaimelynn Wong** | Cloud architecture and security: AWS infrastructure, networking, scaling, monitoring |

Originally built for CSC3074 Cloud Computing at Sunway University.

## License

[MIT](LICENSE) © Nuha Nizar and Jaimelynn Wong
