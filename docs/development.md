# Development guide

## Run it locally

You need **Python 3.12** and **Docker Desktop**. No AWS account is needed: without
`S3_BUCKET` and `SQS_QUEUE_URL`, files are saved locally and QR tickets are made straight away.
Every setting, with its default, is listed in [`.env.example`](../.env.example).

```powershell
Copy-Item .env.example .env                                   # local settings (never committed)
docker compose up -d                                          # MySQL 8 on port 3307
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m flask --app app:create_app db upgrade
.venv\Scripts\python -m flask --app app:create_app create-admin
.venv\Scripts\python -m flask --app app:create_app seed-demo   # optional: 8 events, 60 students
.venv\Scripts\python -m flask --app app:create_app run         # → http://127.0.0.1:5000
```

<details>
<summary><b>Demo logins and useful pages</b></summary>

| Who | Login |
|---|---|
| Demo student | `demo-1@example.com` / `demo12345` (after `seed-demo`) |
| Admin | the account you made with `create-admin` |

| Page | Address |
|---|---|
| Events, search and filters | http://127.0.0.1:5000/ |
| Past events | http://127.0.0.1:5000/events/past |
| My registrations | http://127.0.0.1:5000/my/registrations |
| Admin dashboard | http://127.0.0.1:5000/admin |
| QR check-in | http://127.0.0.1:5000/admin/checkin |
| Health check | http://127.0.0.1:5000/health |

`flask seed-demo` adds 8 events with generated posters – one full, one almost full, two in the
past – and 60 demo students. `flask clean-demo` removes it all; real users and events are never touched.
Add `--debug` to `flask run` while editing templates or CSS.
</details>

<details>
<summary><b>Look inside the database</b></summary>

```powershell
docker exec -it cer-mysql mysql -u cer_admin -plocaldevpass cer
```

```sql
SELECT e.title, e.capacity, e.seats_taken,
       (SELECT COUNT(*) FROM registrations r
         WHERE r.event_id = e.id AND r.status <> 'cancelled') AS actual
FROM events e;   -- seats_taken always equals actual
```
</details>

## Testing

```powershell
.venv\Scripts\python -m pytest                                          # 171 tests
.venv\Scripts\python scripts\concurrency_experiment.py --mode safe      # → CORRECT
.venv\Scripts\python scripts\concurrency_experiment.py --mode naive     # → OVERBOOKED (on purpose)
```

S3 and SQS are faked with [moto](https://github.com/getmoto/moto), so the whole suite runs
offline – including posters, presigned links, CSV exports and the ticket worker.

**Load testing** uses [Locust](https://locust.io) to simulate students logging in, browsing,
searching and registering. Logging in uses scrypt password hashing, which is deliberately
CPU-heavy, so ramping up users pushes the web servers past the 50 % CPU scaling target.
Step-by-step guide: [`loadtest/README.md`](../loadtest/README.md).

```powershell
.venv\Scripts\python -m flask --app app:create_app seed-load-test --students 200
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://127.0.0.1:5000 --headless --users 20 --spawn-rate 5 --run-time 60s
```

## Project structure

```text
app/
├── auth/            sign up, log in, admin-only pages
├── events/          event list, search, detail, create/edit/delete, posters
├── registrations/   capacity-safe register & cancel, tickets, attendees, CSV
├── admin/           dashboard and QR check-in
├── templates/  static/
├── campus.py        campus plan loader (static/campus/campus.json)
├── likes.py         "Interested" likes (unique per student and event)
├── storage.py       S3 with presigned links (or local files)
├── tickets.py       QR tickets through SQS
└── health.py        /health for the load balancer
worker/              ticket worker (reads SQS, writes QR codes to S3)
migrations/          database schema (Alembic)
deploy/              systemd, Nginx and CloudWatch files for EC2
scripts/             release build and concurrency experiment
loadtest/            Locust load test
tests/               171 automated tests
```

---

[← Back to the README](../README.md) · [All docs](README.md)
