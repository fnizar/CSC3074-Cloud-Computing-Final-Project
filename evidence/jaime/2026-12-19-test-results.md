# AWS test session, 19 December 2026 (Jaimelynn)

All times are Malaysia time (UTC+8) unless marked UTC. Screenshots are in this folder;
`docs/evidence-log.md` has one row per file.

## Step 0: newest version

```
== servers replaced using: scale-up (new server first, then the old one removed)
{"database":"reachable","instance":"i-0b03ea9d68e575e12","status":"ok","zone":"us-east-1a"}
Shipped: version 982dac2 is live at http://cer-alb-1871062833.us-east-1.elb.amazonaws.com
```

Footer: `Served by instance i-0b52ae57288ae4c54 in us-east-1b · version 982dac2`, matching
`git log -1 --format=%h` (982dac2).

## Results

### T1: normal flow (16:55–17:09)

- Registered for Load test event 1 as the demo student demo-1 (Aisha Rahman). The QR ticket (#000264)
  showed in My registrations within 10 seconds.
- Cancelled, then registered again.
- Admin attendee list and CSV export work. The export button redirects to the file it writes in S3
  (`exports/10/20261219-090844.csv`).
- S3 `tickets/264.png` was written by the worker at 16:55:50. Both `cer-tickets` and `cer-tickets-dlq`
  showed 0 messages.

### T3: data survives losing a server (16:57)

- Instance A was `i-0b52ae57288ae4c54` (us-east-1b), terminated at 16:57:25.
- The site was checked every 5 seconds for 2 minutes after that (24 checks). There were 2 errors: a 502
  at 16:57:30 and a 5-second timeout at 16:57:42. Every check from 16:57:47 onwards was fine, so the
  site had errors for about 15–20 seconds.
- The replacement `i-0dcacf42a7ce926cd` started launching at 16:58:47. Both targets were healthy at 17:00:44.
- After the termination, My registrations still showed ticket #000264. The page was served by
  `i-0b03ea9d68e575e12` (us-east-1a), and the student stayed logged in.
- Alarm emails from this test: `cer-healthy-hosts-low` went to ALARM at 17:01:59 and back to OK at
  17:03:59; `cer-alb-5xx` went to ALARM with 44 5xx errors in the 16:58 minute. See T11-02.

### T6: failover under light load (20 Locust users, 6 minutes per run)

| Run | Instance terminated | Time terminated | Time marked unhealthy | Time replacement healthy | Requests | Failures |
|---|---|---|---|---|---|---|
| 1 | i-0b03ea9d68e575e12 (us-east-1a) | 17:02:40 | 17:03:09 | 17:06:35 | 3373 | 66 (2.0%) |
| 2 | i-0dcacf42a7ce926cd (us-east-1b) | 17:08:57 | 17:09:14 | 17:13:07 | 2963 | 63 (2.1%) |
| 3 | i-003e8dd8f56949402 (us-east-1a) | 17:49:19 | 17:49:43 | 17:52:14 | 1275 | 33 (2.6%) |

- The failures were 502s in the first ~7 seconds after the termination, then 504 gateway timeouts for
  about 15 more seconds. These were requests already sent to the instance that was shutting down,
  before the load balancer marked it unhealthy (17–29 s after the termination).
- After that, no request failed, while only one instance served traffic until the replacement was healthy.
- The alarms emailed again during run 3: `cer-alb-5xx` (33 errors in the 17:45 period, email 17:52:29),
  `cer-healthy-hosts-low` ALARM at 17:53:59 and OK at 17:55:59 (T6-run3-04 to 06).
- Run 3 started late (17:48) because the laptop lost its internet connection from about 17:14 to 17:48.

### T4, T5, T11: scale out, scale in, alarm (200 Locust users, 10 minutes, 17:54:31–18:04:31)

- Locust: 34,989 requests, 1 failure (0.003%). Median 1.2 s, 95th percentile 4.3 s, 99th percentile 10 s,
  about 58 requests per second.
- The one failure was a DNS lookup error on the laptop (`getaddrinfo failed` at 18:02:51), not AWS. The
  laptop's connection dropped again during this run; that also explains the 90 s maximum response time.
- Average web CPU (1-minute points): 32% → 59% → 53% → 58% → 85% → 79% → 38% → 37% → 37% → 55%, then 1%
  once the load stopped.
- Scale-out: the group scaled out to 3 instances at most. The new instance `i-0b289d3ea6481e4ad` launched
  at 17:59:58 (UTC 09:59:58), 5 min 27 s after the test started. CPU dropped from 85% to about 37% once
  it was in service.
- Scale-in: `i-083d63b7461d80e58` was terminated at 18:20:53, 16 min 22 s after the load ended. The group
  was back to desired 2, in service 2 at 18:24.
- T11: `cer-web-cpu-high` did **not** fire. It needs the average CPU above 70% for 5 one-minute periods in
  a row, but CPU was above 70% for only 2 minutes, because scale-out brought it down. So there is no
  T11-01 screenshot. The alarm-to-email path was shown instead by `cer-alb-5xx` and
  `cer-healthy-hosts-low` during T3 (T11-02 emails).
- T7-05: no load-test event went over its capacity. Each had at most 1 registered of 1000 places, with
  183–187 sign-ups including cancelled, because the Locust users register and then cancel. This check
  therefore does not stress the capacity limit; the local T7 experiment covers that.

### Clean-up (18:26)

- `flask clean-load-test`: removed 200 load-test students, 927 of their registrations and 5 load-test events.
- Learner Lab credit at the end: US$39 of US$50 used (22-credit-end.png).

### T7: two servers selling the same seat (laptop, 19:39–19:40)

Local MySQL 8.0.46, capacity 10, 50 registrations released at the same instant from 50 threads,
each with its own database connection.

| Run | Mode | Accepted | Rows in DB | seats_taken counter | Result |
|---|---|---|---|---|---|
| 1 | naive | 11 | 11 | 2 | OVERBOOKED |
| 2 | naive | 50 | 50 | 8 | OVERBOOKED |
| 3 | naive | 41 | 41 | 9 | OVERBOOKED |
| 1 | safe | 10 | 10 | 10 | CORRECT |
| 2 | safe | 10 | 10 | 10 | CORRECT |
| 3 | safe | 10 | 10 | 10 | CORRECT |

- Naive mode overbooked every time, by 1 to 40 places, and its seat counter no longer matched the rows
  (lost updates). Safe mode accepted exactly the capacity every time, with the counter matching the rows.
- Docker could not be used: virtualization is switched off in this laptop's firmware, so Docker Desktop
  cannot start. The same MySQL 8.0 was run instead from the official Windows zip (mysql-8.0.46-winx64.zip,
  MD5 checked against dev.mysql.com) on 127.0.0.1:3307 with the `.env.example` settings, then stopped and
  deleted. The experiment script and settings are unchanged.

## Things that went wrong or were done differently

1. **ship.sh stalls when the group adds a server.** The target-tracking scale-in (web) and the
   `cer-worker-queue-low` alarm (worker) set the desired count straight back down when the CPU or the
   queue is idle, so the extra server never launches. This time it was worked around by suspending
   `AlarmNotification` on both groups during the ship (about 16:18–16:46) and resuming it straight afterwards.
   Suggested fix: suspend and resume `AlarmNotification` inside ship.sh, the same way it already does
   for `AZRebalance`.
2. **The runbook's seed command failed on the server.** It could not connect to the database:
   `. /etc/cer/app.env` did not export the settings, so it tried 127.0.0.1. This form worked:
   `cd /opt/cer && sudo -E -u cer env $(cat /etc/cer/app.env | xargs) FLASK_APP=app:create_app venv/bin/flask seed-load-test ...`
   (same for `clean-load-test`). It was run through SSM Run Command, not an interactive Session Manager window.
3. **AWS console screenshots were replaced by AWS CLI output images.** The console could not be opened in
   the browser used for the session. The same information (Auto Scaling activity, instances, target
   health, alarms, SQS, S3) was captured from the AWS CLI and rendered to PNG, with a capture time on each
   and account IDs, ARNs and emails masked. Dashboard screenshots are CloudWatch graph images of the same
   metrics (web CPU, healthy targets, instances in service, ALB 5xx), from `get-metric-widget-image`.
4. **T1 and T3 used the existing demo student demo-1** (Aisha Rahman), not a new `t1-test@example.com`
   sign-up, so no sign-up screenshot (T1-01). T3-03 has a yellow strip at the bottom that repeats the
   page footer (instance ID and zone), so the footer and the registration show in one screenshot.
5. **The cancel button uses a browser confirm dialog.** It was accepted to complete the T1 cancel step.
6. **The alarm email address had to be added.** The `cer-alerts` topic only had the placeholder
   `alerts@example.com` (pending confirmation). Jaimelynn's address was subscribed and confirmed for this session.
7. **The laptop's internet dropped twice** (about 17:14–17:48, and briefly around 18:02–18:10). This
   delayed T6 run 3 and slowed the screenshot timing in T4, but did not affect AWS.
8. **The poster preview on the create-event form is blocked by the Content Security Policy.** Choosing a
   poster shows a broken image, and the browser console reports that loading the `blob:` image violates
   `img-src 'self' data: https://*.amazonaws.com`. The upload itself still works and the poster shows on
   the event page. Fix: add `blob:` to `img-src`. Found while recording the admin walkthrough (19:45).
