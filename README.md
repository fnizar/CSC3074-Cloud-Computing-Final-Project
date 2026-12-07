<p align="center">
  <img src="docs/screenshots/banner.png" alt="Campus Events – a campus event registration app running on AWS" width="100%">
</p>

<p align="center">
  <b>Register for campus events in one click – on infrastructure that scales, survives failures and never overbooks.</b><br>
  <sub>CSC3074 Cloud Computing · Final Group Project</sub>
</p>

<p align="center">
  <a href="https://github.com/fnizar/CSC3074-Cloud-Computing-Final-Project/actions/workflows/ci.yml"><img alt="CI status" src="https://github.com/fnizar/CSC3074-Cloud-Computing-Final-Project/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-1E3A8A?logo=python&logoColor=white">
  <img alt="Flask 3" src="https://img.shields.io/badge/Flask-3-1E3A8A?logo=flask&logoColor=white">
  <img alt="MySQL 8" src="https://img.shields.io/badge/MySQL-8-1E3A8A?logo=mysql&logoColor=white">
  <img alt="AWS" src="https://img.shields.io/badge/AWS-EC2%20·%20ALB%20·%20RDS%20·%20S3%20·%20SQS-F59E0B?logo=amazonwebservices&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-171%20passing-15803D">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-1E3A8A"></a>
</p>

<p align="center">
  <a href="#-features">Features</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-the-hard-part-never-overbooking">Never overbooking</a> ·
  <a href="#-run-it-locally">Run it locally</a> ·
  <a href="#-testing">Testing</a> ·
  <a href="#-team">Team</a> ·
  <a href="#-contributing-and-license">Contributing</a>
</p>

---

## At a glance

| 🌍 **2** | 📈 **2 → 4** | 🎟️ **0** | ✅ **171** |
|:---:|:---:|:---:|:---:|
| Availability Zones the web tier runs in | web servers, added automatically under load | overbookings, even with 50 clicks at once | automated tests, no AWS account needed |

When a popular event opens at 9 am, hundreds of students arrive at once. This app is built
for that moment: the load balancer spreads the rush across servers in two data centres,
Auto Scaling adds servers when CPU climbs, a server can die mid-rush without losing a single
registration, and the database guarantees nobody gets a place that does not exist.

## ✨ Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>🎓 For students</h4>
      <ul>
        <li>Browse events as cards with posters, places-left bars and <i>Full</i> / <i>Almost full</i> badges</li>
        <li>Search by keyword, filter by date or "only events with places left"</li>
        <li>Register and cancel in one click – capacity-safe across many servers</li>
        <li>Ticket-style <b>QR codes</b>, plus <b>Add to calendar</b> (<code>.ics</code>)</li>
        <li>"Tomorrow", "Starts in 3 days" labels and a past-events archive</li>
        <li><b>Campus map</b>: each event page pins its building, and <code>/map</code> lists what's on in every building</li>
        <li><b>Organiser card</b> with email, phone and social links (checked: <code>https://</code> on the right site only)</li>
        <li><b>Share</b> button (phone share sheet, or Copy link / WhatsApp / Telegram / Email) and rich <b>link previews</b> with the poster</li>
        <li>❤️ <b>Interested</b> button with counts, and a <i>Most popular</i> sort</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>🛠️ For admins</h4>
      <ul>
        <li>Create and edit events with poster upload (checked to be a real image)</li>
        <li><b>Dashboard</b>: registrations, check-ins, likes and fill rate per event</li>
        <li>Attendee lists with <b>CSV export</b> through a 5-minute link</li>
        <li><b>QR check-in</b> at the door – forged, cancelled and repeat tickets rejected</li>
      </ul>
      <h4>☁️ For the cloud</h4>
      <ul>
        <li>Every page shows which server and zone answered – load balancing you can see</li>
        <li><code>/health</code> for the load balancer, one log line per request</li>
        <li>QR tickets made in the background through a queue</li>
      </ul>
    </td>
  </tr>
</table>

### Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/event-detail.png" alt="Event detail page with poster, places-left bar and registration status"></td>
    <td width="50%"><img src="docs/screenshots/tickets.png" alt="My registrations: ticket cards with QR codes"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Event page</b> – poster, places left, one-click register and Add to calendar</sub></td>
    <td align="center"><sub><b>My registrations</b> – every ticket carries a signed QR code</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/dashboard.png" alt="Admin dashboard with fill-rate bars"></td>
    <td width="50%"><img src="docs/screenshots/checkin.png" alt="QR check-in page showing a successful check-in"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Admin dashboard</b> – how every upcoming event is filling up</sub></td>
    <td align="center"><sub><b>Check-in</b> – scan or paste a ticket at the door</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/attendees.png" alt="Attendee list with summary cards and CSV export"></td>
    <td width="50%"><img src="docs/screenshots/event-form.png" alt="Create event form with poster preview"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Attendees</b> – summary cards and CSV export</sub></td>
    <td align="center"><sub><b>New event</b> – the poster previews before upload</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/screenshots/campus-map.png" alt="Campus map with the Computing Centre highlighted and upcoming-event counts on each building"></td>
    <td width="50%" valign="top"><img src="docs/screenshots/organiser-share.png" alt="Event page with the Interested count, Share button and organiser card with social links"></td>
  </tr>
  <tr>
    <td align="center"><sub><b>Campus map</b> – what's on in every building, drawn from one JSON file</sub></td>
    <td align="center"><sub><b>Organiser card, share and likes</b> – contact details only for logged-in students</sub></td>
  </tr>
  <tr>
    <td colspan="2"><img src="docs/screenshots/popular.png" alt="Events sorted by Most popular, each card showing a heart with its Interested count"></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><sub><b>Most popular</b> – every card carries an Interested heart and count</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.png" alt="The app on a phone: home page, menu and tickets" width="85%"><br>
  <sub>Fully responsive: the same app on a phone</sub>
</p>

### 🗺️ Campus map

The map is drawn by the app itself as inline SVG from one file,
[`app/static/campus/campus.json`](app/static/campus/campus.json): no map service, no API key
and no scripts. It is an original, simplified sample plan (not the official campus map), with
8 placeholder buildings, paths and landmarks on a 1000 × 700 grid.

#### Use it for your own campus

The bundled plan is sample data only. To set up your own campus:

1. Copy `app/static/campus/campus.json` to a new file, for example `my-campus.json`.
2. Edit it:
   - `name` is shown on the map page and `short_name` on the home page ("My campus · what's on").
   - Each building has an `id` (short, e.g. `"A"`). Events store it, so don't change one
     that is in use.
   - Each building also has a `name`, a `shape` (corner points `[x, y]`, with `0,0`
     top-left and `1000,700` bottom-right) and `label_at` (where its letter goes).
   - `areas` are lawns and water, `paths` are walkways and `landmarks` are dots such as the
     main entrance.
3. Set `CAMPUS_CONFIG=my-campus.json` in `.env` (or edit the bundled file directly), then
   restart the app.

If the file has a mistake, pages show an error and the app log names the problem (for
example a repeated building id), so open `/map` after every edit.

Admins choose the building from a dropdown on the event form, plus an optional room and a
one-line "Getting there". Events without a building (all events made before this feature)
simply show no map.

## 🧭 How it works

```mermaid
flowchart LR
    U["👩‍🎓 Students & admins"] -->|HTTP| ALB["Application<br/>Load Balancer"]
    subgraph VPC["VPC · us-east-1"]
        direction LR
        ALB --> A["EC2 web · AZ a"]
        ALB --> B["EC2 web · AZ b"]
        A & B -->|"one SQL transaction"| RDS[("RDS MySQL<br/>private subnet")]
        A & B -->|"ticket job"| Q[["SQS queue"]]
        Q --> W["EC2 worker"]
    end
    W -->|"QR ticket"| S3[("S3 bucket<br/>private")]
    A & B -->|"posters, exports"| S3
    S3 -. "5-minute presigned link" .-> U
    CW["CloudWatch<br/>metrics · alarms · logs"] -. watches .- VPC
```

1. A request reaches the **load balancer**, which sends it to a healthy web server in either Availability Zone.
2. The web server records the registration in **RDS** in a single transaction (see below).
3. Only after that commits, it drops a **ticket job** on the **SQS** queue and replies straight away.
4. A **worker** server draws the QR code and saves it in a **private S3 bucket**.
5. The student sees the ticket through a **presigned link** that expires after five minutes.

Web servers keep nothing on their own disk – sessions are signed cookies, files live in S3
and data lives in RDS – so any server can answer any request, and a server can be replaced
at any moment. **Auto Scaling** keeps 2 to 4 web servers running at about 50 % CPU, and
replaces any server that fails its health check.

## 🔒 The hard part: never overbooking

With several servers taking registrations at the same moment, the obvious code –
*count the registrations, then insert one if there is room* – lets two servers both see
"1 place left" and both sell it. Our version asks the database to check and take the
place in **one step**:

```sql
UPDATE events SET seats_taken = seats_taken + 1
 WHERE id = :event_id AND seats_taken < capacity;   -- 0 rows changed → "Event full"
INSERT INTO registrations (event_id, user_id) ...;  -- unique (event_id, user_id) → no duplicates
COMMIT;                                              -- only now: queue the QR ticket
```

MySQL locks the event's row during the `UPDATE`, so competing requests queue up and each one
re-checks the condition. The result, measured with
[`scripts/concurrency_experiment.py`](scripts/concurrency_experiment.py):

<p align="center">
  <img src="docs/screenshots/concurrency.png" alt="50 simultaneous registrations for 10 places: safe version accepts exactly 10, naive version accepts 50" width="80%">
</p>

## 🚀 Run it locally

You need **Python 3.12** and **Docker Desktop**. No AWS account is needed: without
`S3_BUCKET` and `SQS_QUEUE_URL`, files are saved locally and QR tickets are made straight away.
Every setting, with its default, is listed in [`.env.example`](.env.example).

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

## 🧪 Testing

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
Step-by-step guide: [`loadtest/README.md`](loadtest/README.md).

```powershell
.venv\Scripts\python -m flask --app app:create_app seed-load-test --students 200
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://127.0.0.1:5000 --headless --users 20 --spawn-rate 5 --run-time 60s
```

## ☁️ Deploying to AWS

### Shipping a new version

Once the AWS stacks exist, a new version goes live with one command, run in Git Bash inside a
Learner Lab session (after pasting the session's credentials into `~/.aws/credentials`):

```bash
scripts/ship.sh
```

It checks you are on a clean `main`, builds the release zip, uploads it and updates the app
and worker stacks (`scripts/deploy.sh app worker`), replaces the servers with an **instance
refresh** (half of them keep serving the whole time), and finally prints `/health` and the
version the load balancer now serves.

There is **no manual database step**: each new web server runs `flask safe-upgrade` before it
starts. It takes a MySQL named lock so only one server migrates at a time, and if a migration
fails that server never starts, so the load balancer keeps using the old ones. Migrations are
always additive, so old and new servers can share the database during the refresh.

The EC2 launch template downloads the release, loads its settings from SSM Parameter Store
and starts Gunicorn behind Nginx – no manual steps, so Auto Scaling can launch new servers
on its own. Everything the AWS side needs is in [`docs/handoff-jaime.md`](docs/handoff-jaime.md).

### Continuous integration

Every push and pull request to `main` runs [GitHub Actions](.github/workflows/ci.yml): the
full test suite, `flask safe-upgrade` twice against a real MySQL 8 container, the
concurrency experiment (it must report CORRECT), and the release build. The release zip is
attached to each run as a downloadable artifact.

**Why CI does not deploy:** Learner Lab credentials expire every few hours and Learner Lab
cannot create IAM users or GitHub OIDC roles, so GitHub cannot hold working AWS credentials;
`scripts/ship.sh`, run inside a lab session, is the deploy step.

## 🗂️ Project structure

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

## 🔐 Security

- Only the load balancer is reachable from the internet; web servers accept traffic from it
  alone, and the database sits in private subnets.
- No passwords or keys in this repository – secrets come from SSM Parameter Store (SecureString)
  on AWS and from a git-ignored `.env` locally.
- Servers use an IAM instance role (temporary credentials), never stored access keys.
- The connection to RDS is encrypted with TLS and the server certificate is verified.
- The S3 bucket is private; users only get presigned links that expire after five minutes.
- Passwords are hashed with scrypt; every form has CSRF protection; QR tickets are signed so
  they cannot be forged; CSV exports neutralise spreadsheet formulas.

## 👥 Team

| | Role | Owns |
|---|---|---|
| **Jaime Wong** | Cloud Architect & Security Lead | AWS infrastructure, networking, security, scaling, monitoring |
| **Nuha Nizar** | Application Developer & Data Lead | Flask app, database design, S3/SQS integration, testing |

## 🤝 Contributing and license

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to run and test
the app, and the rules that keep deployments safe (for example, database changes must be
additive). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md), and report security
problems privately as described in [SECURITY.md](SECURITY.md).

Released under the [MIT License](LICENSE).

## 🙏 Credits

Built by **Nuha Nizar** and **Jaimelynn Wong** for CSC3074 Cloud Computing at Sunway
University. The campus plan, demo posters and icons are drawn by the project itself. Built on
[Flask](https://flask.palletsprojects.com), [SQLAlchemy](https://www.sqlalchemy.org),
[Alembic](https://alembic.sqlalchemy.org), [boto3](https://github.com/boto/boto3),
[Pillow](https://python-pillow.org), [qrcode](https://github.com/lincolnloop/python-qrcode),
[moto](https://github.com/getmoto/moto) and [Locust](https://locust.io).
