# Jaime: everything that is left to do

Jaime, you do all of this. Nuha will not do any of it. Do the steps in order, one at a time. Keep your AWS lab running the whole time.

When you finish, Nuha writes the report from what you send her.

## Rules

1. Never change `REGISTRATION_MODE` on AWS. It stays `safe`.
2. Before you save or send any screenshot, black out the account ID, ARNs, Learner Lab user name and any email address.
3. Never paste a password or key into chat, a document, or a screenshot.
4. If a command or console page says AccessDenied, take a screenshot of the error and stop. Tell Nuha. Do not try another way.
5. Write down the clock time (HH:MM:SS) of every action. The report needs times.
6. Do not run teardown. That happens after marking.

## Where to save screenshots

Save every screenshot as a PNG with the name given in the step. Put a copy in:

- the repo folder `evidence/jaime/`, and add one row per file to `docs/evidence-log.md`
- the Google Drive folder "Jaime screenshots" (inside Figures)

Commit as yourself. Do not add any "Co-Authored-By" line or any AI mention in commit messages or files.

## Step 0: get the newest version running

1. Open PowerShell in the repo folder.
2. Run `git pull`.
3. Run `bash scripts/ship.sh`. Wait until the last line starts with "Shipped".
4. Copy these three lines and send them to Nuha: the line with "servers replaced using", the `/health` line, and the "Shipped" line.
5. Open the load balancer address in a browser. Scroll to the footer. The version must match `git log -1 --format=%h`. Take a screenshot: `20-footer-new-version.png`.

## Step 1: one-time setup

### On your AWS side

1. In the console, open EC2, Instances. Pick one web server, click Connect, choose Session Manager, Connect.
2. In that window run this. Replace `<password>` with a password you choose and remember:

   ```
   cd /opt/cer && sudo -E -u cer env $(cat /etc/cer/app.env | xargs) FLASK_APP=app:create_app venv/bin/flask seed-load-test --students 200 --events 5 --capacity 1000 --password <password>
   ```

3. Keep these browser tabs open for the whole session:
   - EC2, Instances
   - EC2, Auto Scaling groups, `cer-web-asg`, Activity tab
   - EC2, Target groups, `cer-web-tg`, Targets tab
   - CloudWatch, Alarms
   - CloudWatch, Dashboards, the `cer` dashboard
   - SNS, Topics, `cer-alerts`, Subscriptions tab (your email must say Confirmed)
4. Take a screenshot of `cer-web-asg` showing min 2, desired 2, max 4 and two instances in service in two different zones: `21-asg-before.png`.

### On your laptop (for the Locust runs and test T7)

1. Make sure Docker Desktop is running.
2. In PowerShell, in the repo folder:

   ```
   .venv\Scripts\python -m pip install -r requirements-dev.txt
   docker compose up -d
   .venv\Scripts\python -m flask --app app:create_app db upgrade
   ```

3. Find your load balancer address (EC2, Load Balancers, `cer-alb`, DNS name). In the commands below it is written `<ALB>`. Use it with `http://` in front.

## Step 2 (test T1): the normal website flow

Do this in a browser, through `http://<ALB>`.

1. Sign up with a test account: `t1-test@example.com` and a password you choose. Screenshot the sign-up result: `T1-01-signup.png`.
2. Log in. Open an upcoming event. Click register. Screenshot the confirmation: `T1-02-registered.png`.
3. Open "My registrations". Wait about 10 seconds and reload until the ticket QR code shows. Screenshot: `T1-03-ticket-qr.png`.
4. Cancel the registration. Screenshot: `T1-04-cancelled.png`. Register again.
5. Log out. Log in as the admin. Open the event's attendee list. Screenshot: `T1-05-admin-attendees.png`. Click the CSV export and open the file. Screenshot: `T1-06-csv.png`.
6. In the console, open S3, your bucket, folder `tickets/`. Screenshot the new ticket file: `T1-07-s3-ticket.png`. Also screenshot folder `posters/`: `T1-08-s3-posters.png`.
7. Open SQS, `cer-tickets`. It should show 0 messages. Also open `cer-tickets-dlq`, it should show 0. Screenshot both: `T1-09-sqs.png`.

## Step 3 (test T3): data is still there after a server is lost

1. In the browser, log in as `t1-test@example.com`. Open "My registrations". Look at the footer and write down the instance ID. Call it A. Screenshot: `T3-01-before.png`.
2. In the console, EC2, Instances. Tick instance A. Instance state, Terminate. Write down the time. Screenshot just before you confirm: `T3-02-terminate.png`. Then confirm.
3. Straight away reload the website every 5 seconds for about 2 minutes. Write down if you see any error and for how long. Log in again if it asks.
4. Open "My registrations" again. The registration must still be there. The footer must now show a different instance ID. Screenshot: `T3-03-after.png`.
5. Open the `cer-web-asg` Activity tab. Screenshot the new instance launching: `T3-04-asg-activity.png`.
6. Open `cer-web-tg`, Targets. Wait until both targets say healthy. Screenshot: `T3-05-targets-healthy.png`.

## Step 4 (test T6): failover, three times

Do this three times. Wait until both targets are healthy between runs.

1. In PowerShell start light load. Leave it running:

   ```
   .venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://<ALB> --lt-password <password> --headless --users 20 --spawn-rate 5 --run-time 6m --csv loadtest/results/t6_run1
   ```

   For runs 2 and 3 change the end to `t6_run2` and `t6_run3`.
2. Wait 1 minute. In the console terminate one web instance (use a different one each run, and a different zone if you can). Write down the time. Screenshot: `T6-run1-01-terminate.png`.
3. Screenshot `cer-web-tg` Targets as soon as it shows the instance draining or unhealthy: `T6-run1-02-targets.png`.
4. Wait until the replacement is healthy. Write down that time. Screenshot: `T6-run1-03-recovered.png`.
5. Let Locust finish. Write down the failure count it prints at the end.
6. Fill this table for each run and keep it:

   | Run | Time terminated | Time marked unhealthy | Time replacement healthy | Failures |
   |---|---|---|---|---|

## Step 5 (tests T4, T5, T11): scale out, scale in, alarm

1. Before you start, screenshot CloudWatch Alarms with everything on OK: `T4-01-alarms-ok.png`. Also screenshot the dashboard: `T4-02-dashboard-before.png`.
2. In PowerShell start the heavy test. It runs for 10 minutes:

   ```
   .venv\Scripts\python -m locust -f loadtest/locustfile.py --host http://<ALB> --lt-password <password> --headless --users 200 --spawn-rate 10 --run-time 10m --csv loadtest/results/run1 --html loadtest/results/run1.html
   ```

3. While it runs, every 2 minutes screenshot these (write the time on each):
   - Auto Scaling Activity tab showing new instances launching: `T4-03-asg-activity-<n>.png`
   - EC2 instance list showing 3 or 4 running: `T4-04-instances-<n>.png`
   - Alarm `cer-web-cpu-high` when it says In alarm: `T11-01-alarm.png`
   - The dashboard with CPU going up: `T4-05-dashboard-<n>.png`
4. When the alarm fires, an email arrives in your inbox. Screenshot the email (hide your address): `T11-02-alarm-email.png`.
5. When Locust ends, copy down what it prints: requests, failures, median and 95th percentile time.
6. Do nothing for about 15 minutes. The group should shrink back to 2 instances. Screenshot the Activity tab showing instances being terminated: `T5-01-scale-in.png`. Screenshot the alarm back on OK: `T5-02-alarm-ok.png`. Screenshot the instance list with 2 left: `T5-03-instances-after.png`.
7. If the group never scaled out, screenshot the Auto Scaling group's scaling policy page and the CPU graph and tell Nuha. Do not change the policy.

## Step 6 (test T7): two servers selling the same seat

This runs on your laptop only, never on AWS. It needs Docker from Step 1.

1. Run these two commands three times each. Screenshot the output of each run:

   ```
   .venv\Scripts\python scripts/concurrency_experiment.py --mode naive
   .venv\Scripts\python scripts/concurrency_experiment.py --mode safe
   ```

   Names: `T7-naive-1.png`, `T7-naive-2.png`, `T7-naive-3.png`, `T7-safe-1.png`, `T7-safe-2.png`, `T7-safe-3.png`.
2. What you should see: the naive run accepts more people than the capacity (this is the bug). The safe run accepts exactly the capacity.
3. Then check AWS held up under the Step 5 test: log in as admin, open one of the "Load test event" events, and check the number of attendees is not more than 1000. Screenshot: `T7-05-aws-capacity.png`.

## Step 7: clean up

1. In the same Session Manager window as Step 1, run:

   ```
   cd /opt/cer && sudo -E -u cer env $(cat /etc/cer/app.env | xargs) FLASK_APP=app:create_app venv/bin/flask clean-load-test
   ```

2. Open the Learner Lab page. Screenshot the credit used: `22-credit-end.png`.
3. On your laptop run `docker compose down`.
4. Keep the AWS lab up until Nuha says the report is done.

## Step 8: send to Nuha

1. All the screenshots (account ID blacked out), in the repo `evidence/jaime/` and in the Drive folder "Jaime screenshots".
2. The files in `loadtest/results/` (all `.csv` files and `run1.html`). Commit them.
3. The T6 table with times for the three runs.
4. The numbers from Step 5: requests, failures, median, 95th percentile, how many instances it scaled out to, time from start to first new instance, time from end to scale-in.
5. The T3 notes: how long the site had errors, if any.
6. The Step 0 lines.
7. A short list of anything that went wrong or surprised you. Honest problems go in the report as findings. They are not a failure.
