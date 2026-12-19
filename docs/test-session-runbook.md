# Test session runbook (AWS tests T1, T3, T4/T5/T11, T6, T7)

One sitting, about 2 hours, with Jaime's Learner Lab running. Nuha works from her
laptop and a browser; Jaime works in the AWS console. Do the tests **in this order**
(T6 before the heavy load test, because scaling out changes the servers).

## Rules for the whole session

- `REGISTRATION_MODE` stays `safe` on AWS. Never change it there.
- **Black out the account ID** (12-digit number, ARNs, Learner Lab user name, email) in every
  screenshot before it goes into the repo or the report.
- Never paste keys, passwords or session tokens into chat, docs or screenshots.
- Save screenshots as `evidence/jaime/NN-name.png` (Jaime's console) or
  `evidence/nuha/NN-name.png` (Nuha's browser/laptop) and add a row to `docs/evidence-log.md`.
- If a step fails or says AccessDenied: stop, screenshot the error, tell Nuha. Do not
  retry in a different way.
- Write down the **time** (HH:MM:SS) of every action. The report needs timings.

## Before starting (Jaime, 10 minutes)

1. Confirm the new version is live: open the load balancer address, scroll to the footer,
   check the version matches the latest `git log -1 --format=%h` on main.
2. Create the load-test accounts (Session Manager on one web instance, same way as
   `create-admin` in `handoff-jaime.md`):

   ```bash
   sudo -u cer bash -c 'set -a; . /etc/cer/app.env; cd /opt/cer; FLASK_APP="app:create_app" venv/bin/flask seed-load-test --students 200 --events 5 --capacity 1000 --password <pick a password>'
   ```

   Tell Nuha the password through your private chat only (not the repo).
3. Open these tabs and keep them open: EC2 > Instances, EC2 > Auto Scaling groups >
   `cer-web-asg` (Activity tab), EC2 > Target groups > `cer-web-tg` (Targets tab),
   CloudWatch > Alarms, SNS > Topics > `cer-alerts` (Subscriptions tab: your email must say
   **Confirmed**), CloudWatch > Dashboards (the `cer` dashboard).
4. Screenshot: ASG `cer-web-asg` showing min 2 / desired 2 / max 4 and two InService
   instances in different zones. Name: `22-asg-before-tests.png`.

## T1 – Functional flow (Nuha, browser, 15 minutes)

Nuha with a test account (`t1-test@example.com`): sign up, log in, register for an
event, see the ticket (QR), cancel, register again. Then log in as admin: see the
attendee list and export the CSV.

Jaime then shows the same data on her side:

- S3 > the bucket > `tickets/` shows the new ticket PNG, and `posters/` shows the event poster.
  Screenshot the object list. Name: `23-s3-objects-t1.png`.
- SQS > `cer-tickets`: messages available 0, in flight 0 (the worker kept up); `cer-tickets-dlq` is empty.
  Screenshot: `24-sqs-after-t1.png`.

## T3 – Data survives losing a server (Jaime + Nuha, 10 minutes)

1. Nuha: log in, register for an event, note the event name and time. Reload the page and
   note the footer instance ID (call it **A**).
2. Jaime: EC2 > Instances > select instance **A** > Instance state > **Terminate**.
   Screenshot just before and just after. (Note the time.)
3. Nuha: keep reloading the site every 5 seconds. Expected: at most a few errors, then pages
   load from the other server. Log in again if needed. "My registrations" still shows the
   registration. Screenshot with the new footer instance ID. Name: `T3-after.png`.
4. Jaime: ASG Activity tab shows the launch of a replacement instance. Wait until it is
   InService and healthy in `cer-web-tg`. Screenshot the Activity tab and Targets tab.

Pass = registration still there, site never fully down, replacement launched on its own.

## T6 – Failover, 3 runs under light load (Nuha + Jaime, 30 minutes)

Nuha starts light load on her laptop (20 users, 15 minutes):

```powershell
.venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://<ALB address> --lt-password <password> --headless --users 20 --spawn-rate 5 --run-time 15m --csv loadtest/results/t6
```

Repeat three times, with 3 minutes between runs, each time terminating a **different**
web instance (alternate zones if possible). For each run Jaime records:

| Run | Time terminated | Time ALB marked it unhealthy/draining | Time replacement InService + healthy | Errors Nuha saw |
|---|---|---|---|---|

Screenshots per run: Targets tab right after termination, and after recovery. Nuha
saves `loadtest/results/t6_*.csv` (it contains the failure count per second).

## T4 + T5 + T11 – Scale out, scale in, alarm and email (Nuha runs, Jaime watches, 40 minutes)

1. Jaime: before starting, screenshot CloudWatch alarms (all OK) and the dashboard.
2. Nuha starts the heavy test (10 minutes, 200 users):

   ```powershell
   .venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://<ALB address> --lt-password <password> --headless --users 200 --spawn-rate 10 --run-time 10m --csv loadtest/results/run1
   ```

   Nuha also keeps the Locust web graphs: add `--html loadtest/results/run1.html`.
3. Jaime, every 2 minutes while it runs, screenshot: ASG Activity (new instances launching),
   EC2 instance list (3 or 4 running), the alarm `cer-web-cpu-high` going **In alarm**,
   the dashboard CPU graph rising. The alarm email arrives at her inbox: screenshot the
   email (blur her address). Name: `T11-alarm-email.png`.
4. After Locust ends: leave everything alone for about 15 minutes. Jaime screenshots the
   scale-in (ASG Activity "terminating" back to 2 instances, alarm back to **OK**). This is T5.
5. Nuha: copy the numbers from `run1_stats.csv` into the results table (median, 95th
   percentile, requests per second, failure count) in `docs/` and the report.

If the group never scales out: check the ASG policy target is 50 % CPU. Do not lower it
in the middle of the test; note it and tell Nuha.

## T7 – Concurrency: naive vs safe (Nuha, laptop, 15 minutes)

Run on the laptop against the local MySQL (docker), not on AWS:

```powershell
docker compose up -d
.venv\Scripts\python -m flask --app app:create_app db upgrade
.venv\Scripts\python scripts/concurrency_experiment.py --mode naive
.venv\Scripts\python scripts/concurrency_experiment.py --mode safe
```

Expected: naive accepts more than the capacity (wrong), safe accepts exactly the
capacity. Run each 3 times and screenshot the terminal output. Then the AWS side is the
200-user rush already covered by T4 (register/cancel events have capacity 1000, so also
check the capacity is never exceeded: admin attendee count ≤ capacity).

## After the tests (Jaime, 10 minutes)

1. Clean up test data: `... flask clean-load-test` (same Session Manager command form as above).
2. Screenshot Learner Lab credit used (top of the lab page) and the cost explorer if available.
   Name: `25-credit-end.png`. Compare with `00-credit-start.png`.
3. Do **not** run teardown until after marking.

## What to send back to Nuha

- All screenshots (blurred) and the timing table for T6.
- Locust CSV files (Nuha already has them).
- Anything that surprised you: errors, slow scale-out, alarm delays. These go in the report
  as honest findings; they are not failures.
