# Load testing with Locust

[Locust](https://locust.io) pretends to be many students using the site at once.
Each simulated student logs in once, then browses: home page (most often), event
pages, searches, sometimes registers and cancels, and opens My registrations.

Locust is a **development** tool: it is in `requirements-dev.txt`, never on EC2. You run
it from your own laptop.

## 1. Install (once)

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

## 2. Create the load-test accounts

The script logs in as `loadtest-1@example.com` … `loadtest-200@example.com`, all with
one shared password. Create them on the **same database the app uses**:

```powershell
.venv\Scripts\python -m flask --app app:create_app seed-load-test --students 200 --events 5 --capacity 1000 --password loadtest123
```

- It also creates 5 future events called "Load test event 1…5" with 1000 places.
  Register/cancel only ever uses these events, so real events are not touched.
- Safe to run twice (it skips what already exists).
- **On AWS**, Jaime runs the same command once from a web instance (Session Manager),
  the same way as `flask create-admin` in `docs/handoff-jaime.md`. Pick a different
  password there and use it in `--lt-password` below.

When you are finished, remove everything it made:

```powershell
.venv\Scripts\python -m flask --app app:create_app clean-load-test
```

## 3a. Run locally (quick check)

Start the app in one PowerShell window (`flask run`), then in a second window:

```powershell
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://127.0.0.1:5000 --headless --users 20 --spawn-rate 5 --run-time 60s --csv loadtest/results/local
```

You should see `failures: 0 (0.00 %)` at the end. (The local development server is
slow; real numbers come from AWS.)

## 3b. Run against AWS (the real test for the report)

Use the load balancer's DNS name (from Jaime, or the EC2 console → Load Balancers):

```powershell
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://<ALB address> --lt-password <password used on AWS> --headless --users 200 --spawn-rate 10 --run-time 10m --csv loadtest/results/run1
```

- `--users` – how many students at the same time
- `--spawn-rate` – how many new students start per second (each one logs in)
- `--run-time` – how long the test runs
- `--csv loadtest/results/run1` – saves the numbers to `run1_stats.csv`, `run1_stats_history.csv` and `run1_failures.csv`

Run it in steps (for example 50, 100, 200, 400 users) and save each with its own `--csv`
name. Watch the CloudWatch CPU graph and the Auto Scaling group's activity while it runs.

**Why CPU goes up:** logging in checks the password with scrypt, which is slow on purpose
(so stolen password hashes are hard to crack). Every new simulated student logs in, so a
fast `--spawn-rate` pushes web CPU above the 50 % scaling target and Auto Scaling adds
instances. The footer of each page shows which instance answered.

Without `--headless` Locust opens a web dashboard at http://localhost:8089 with live
charts – handy for a screenshot.

## 4. Which numbers go in the report

From the "Aggregated" line of `run1_stats.csv` (or the final table in the terminal), for
**each step** (each user count):

| Column in the CSV | Put in the report as |
|---|---|
| (your `--users` value) | Users |
| `Requests/s` | Requests per second |
| `Median Response Time` | Median response time (ms) |
| `95%` | 95th-percentile response time (ms) |
| `Failure Count` ÷ `Request Count` | Error rate (%) |

Also note how many instances were running at each step (Auto Scaling activity history)
and the peak CPU from CloudWatch. `run1_failures.csv` lists any request that failed and why.

The `loadtest/results/` folder is ignored by Git (except `.gitkeep`), so result files stay
on your laptop – copy the numbers you need into the report.
