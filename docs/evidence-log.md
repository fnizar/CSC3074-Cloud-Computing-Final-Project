# Evidence log (Jaime)

One row per piece of evidence saved in `evidence/jaime/`. Remove account IDs,
keys and passwords from screenshots before saving them.

| Date | What was done | Test | File |
|---|---|---|---|
| 2026-12-05 | Learner Lab credit at the start: US$10.1 of US$50 used | Cost log | `evidence/jaime/00-credit-start.png` |
| 2026-12-05 | cer-vpc resource map: 4 subnets across us-east-1a and us-east-1b, public and private route tables, internet gateway, S3 gateway endpoint | Setup | `evidence/jaime/01-vpc-resource-map.png` |
| 2026-12-05 | cer-alb-sg: one inbound rule, HTTP 80 from the internet | T8 | `evidence/jaime/02-sg-alb.png` |
| 2026-12-05 | cer-web-sg: HTTP 80 from cer-alb-sg only | T8 | `evidence/jaime/02-sg-web.png` |
| 2026-12-05 | cer-worker-sg: no inbound rules | T8 | `evidence/jaime/02-sg-worker.png` |
| 2026-12-05 | cer-db-sg: MySQL 3306 from the web and worker groups only | T8 | `evidence/jaime/02-sg-db.png` |
| 2026-12-05 | RDS cer-db: available, db.t3.micro, MySQL 8.0, encrypted, 20 GiB gp3 | Setup | `evidence/jaime/03-rds-config.png` |
| 2026-12-05 | S3 bucket: Block all public access on; bucket policy denies insecure transport | T8 | `evidence/jaime/04-s3-public-access.png` |
| 2026-12-05 | S3 bucket: versioning enabled | T10 | `evidence/jaime/04-s3-versioning-encryption-1.png` |
| 2026-12-05 | S3 bucket: default encryption SSE-S3 | Setup | `evidence/jaime/04-s3-versioning-encryption-2.png` |
| 2026-12-05 | SQS cer-tickets: encrypted, dead-letter queue cer-tickets-dlq after 3 receives | T9 | `evidence/jaime/05-sqs-redrive.png` |
| 2026-12-05 | Parameter Store /cer: 7 parameters, passwords and secret key as SecureString (values never shown) | Setup | `evidence/jaime/06-parameter-store.png` |
| 2026-12-05 | Target group cer-web-tg: 2 healthy targets, one in each AZ | T2 | `evidence/jaime/07-target-health.png` |
| 2026-12-05 | /health through the load balancer: status ok, database reachable, instance and zone | T2 | `evidence/jaime/08-health-check.png` |
| 2026-12-05 | Database setup on a web server: TLS bundle configured, migration ran, admin account created | T1 | `evidence/jaime/09-db-tls-and-migration-1.png` |
| 2026-12-05 | Database connection uses TLS (Ssl_cipher TLS_AES_256_GCM_SHA384); event and registration rows after the first registration | T1 | `evidence/jaime/09-db-tls-and-12-rds-rows.png` |
| 2026-12-05 | Page footer: served by a web server in us-east-1a | T2 | `evidence/jaime/10-footer-instance-a.png` |
| 2026-12-05 | Page footer: same page served by a web server in us-east-1b | T2 | `evidence/jaime/10-footer-instance-b.png` |
| 2026-12-05 | Uploaded event poster stored under posters/ in S3 | T1 | `evidence/jaime/11-s3-poster.png` |
| 2026-12-05 | QR ticket made by the worker, shown under My registrations | T1 | `evidence/jaime/13-ticket-qr.png` |
| 2026-12-05 | QR ticket image stored under tickets/ in S3 | T1 | `evidence/jaime/14-s3-tickets.png` |
| 2026-12-05 | SNS email subscription to cer-alerts confirmed | T11 | `evidence/jaime/15-sns-confirmed-1.png` |
| 2026-12-05 | Topic cer-alerts: one subscription confirmed, one still pending | T11 | `evidence/jaime/15-sns-confirmed-2.png` |
| 2026-12-05 | CloudWatch alarms: 9 alarms, including the target-tracking scaling alarms | T11 | `evidence/jaime/16-alarms.png` |
| 2026-12-05 | CloudWatch dashboard cer-dashboard: load balancer, instances, RDS and SQS widgets with data | Monitoring | `evidence/jaime/17-dashboard.png` |
| 2026-12-05 | CloudWatch Logs /cer/web: app and nginx log streams from each web server | Monitoring | `evidence/jaime/18-log-streams.png` |
| 2026-12-05 | A web server's public IP times out; the load balancer answers | T8 | `evidence/jaime/19-t8-direct-ip.png` |
| 2026-12-05 | A poster link opened after 5 minutes: AccessDenied, Request has expired | T8 | `evidence/jaime/19-t8-expired-link.png` |
| 2026-12-05 | IMDSv2 required on every running web and worker instance | T8 | `evidence/jaime/19-t8-imdsv2.png` |
| 2026-12-05 | CLI checks: RDS not public and encrypted; bucket blocks all public access | T8 | `evidence/jaime/20-cli-checks.png` |
| 2026-12-19 | Home page on the live load balancer: hero, search and filters | T1 | `evidence/nuha/01-home.png` |
| 2026-12-19 | Event list with seat counts, Almost full and Full badges, likes and Share buttons | T1 | `evidence/nuha/02-events-list.png` |
| 2026-12-19 | Footer: page served by instance i-0f73e049061725957 in us-east-1a, version 5e4afb6 | T2 | `evidence/nuha/03-footer-instance-us-east-1a.png` |
| 2026-12-19 | Footer: same page served by instance i-077ebdac2beafbaa8 in us-east-1b, version 5e4afb6 | T2 | `evidence/nuha/03-footer-instance-us-east-1b.png` |
| 2026-12-19 | Event detail: building, directions, seats left, Share, log-in prompt to register or like | T1 | `evidence/nuha/04-event-detail.png` |
| 2026-12-19 | Event page campus map with the building highlighted | T1 | `evidence/nuha/05-event-venue-map.png` |
| 2026-12-19 | Campus map page with upcoming-event counts per building | T1 | `evidence/nuha/06-campus-map.png` |
| 2026-12-19 | /health through the load balancer: status ok, database reachable | T2 | `evidence/nuha/07-health.png` |
| 2026-12-19 | 30 requests to /health through the load balancer: 15 answered by us-east-1a, 15 by us-east-1b (alternating) | T2 | noted here, no file |
| 2026-12-19 | Log-in page (email and password, link to create an account) | T1 | `evidence/nuha/08-login-page.png` |
| 2026-12-19 | Past events archive page | T1 | `evidence/nuha/09-past-events.png` |
| 2026-12-19 | Event detail on a phone-width screen | T1 | `evidence/nuha/10-mobile-event-detail.png` |
| 2026-12-19 | Custom 404 page (wrong address) with the footer showing the serving instance | T1 | `evidence/nuha/11-custom-404-page.png` |
| 2026-12-19 | Event page carries link-preview tags (og:title, og:description, og:image, twitter:card) and /events/2/poster redirects to the poster; response headers show nginx and no CSP, X-Frame-Options or X-Content-Type-Options | Share feature / security note | noted here, no file |
| 2026-12-19 | Footer after shipping 982dac2: served by i-0b52ae57288ae4c54 in us-east-1b, version matches git log | Step 0 | `evidence/jaime/20-footer-new-version.png` |
| 2026-12-19 | cer-web-asg before the tests: min 2, desired 2, max 4, two instances in us-east-1a and us-east-1b (AWS CLI) | T4 | `evidence/jaime/21-asg-before.png` |
| 2026-12-19 | Registered for Load test event 1 as demo-1 | T1 | `evidence/jaime/T1-02-registered.png` |
| 2026-12-19 | QR ticket #000264 shown in My registrations within 10 s | T1 | `evidence/jaime/T1-03-ticket-qr.png` |
| 2026-12-19 | Registration cancelled (registered again afterwards) | T1 | `evidence/jaime/T1-04-cancelled.png` |
| 2026-12-19 | Admin attendee list for Load test event 1 | T1 | `evidence/jaime/T1-05-admin-attendees.png` |
| 2026-12-19 | Attendee CSV export, opened from S3 exports/ | T1 | `evidence/jaime/T1-06-csv.png` |
| 2026-12-19 | S3 tickets/: ticket 264.png written by the worker (AWS CLI) | T1 | `evidence/jaime/T1-07-s3-ticket.png` |
| 2026-12-19 | S3 posters/: event posters (AWS CLI) | T1 | `evidence/jaime/T1-08-s3-posters.png` |
| 2026-12-19 | SQS cer-tickets and cer-tickets-dlq both at 0 messages (AWS CLI) | T1 | `evidence/jaime/T1-09-sqs.png` |
| 2026-12-19 | My registrations before; footer shows instance A i-0b52ae57288ae4c54 (us-east-1b) | T3 | `evidence/jaime/T3-01-before.png` |
| 2026-12-19 | Instance A just before termination at 16:57:25 (AWS CLI) | T3 | `evidence/jaime/T3-02-terminate.png` |
| 2026-12-19 | After termination: registration #000264 still there, served by i-0b03ea9d68e575e12 (us-east-1a); yellow strip repeats the footer | T3 | `evidence/jaime/T3-03-after.png` |
| 2026-12-19 | cer-web-asg activity: instance A terminated, replacement launched (AWS CLI) | T3 | `evidence/jaime/T3-04-asg-activity.png` |
| 2026-12-19 | cer-web-tg: both targets healthy again at 17:00:44 (AWS CLI) | T3 | `evidence/jaime/T3-05-targets-healthy.png` |
| 2026-12-19 | T6 run 1: terminate i-0b03ea9d68e575e12 at 17:02:40 (AWS CLI) | T6 | `evidence/jaime/T6-run1-01-terminate.png` |
| 2026-12-19 | T6 run 1: target out of service at 17:03:09 (AWS CLI) | T6 | `evidence/jaime/T6-run1-02-targets.png` |
| 2026-12-19 | T6 run 1: replacement healthy at 17:06:35 (AWS CLI) | T6 | `evidence/jaime/T6-run1-03-recovered.png` |
| 2026-12-19 | T6 run 2: terminate i-0dcacf42a7ce926cd at 17:08:57 (AWS CLI) | T6 | `evidence/jaime/T6-run2-01-terminate.png` |
| 2026-12-19 | T6 run 2: target out of service at 17:09:14 (AWS CLI) | T6 | `evidence/jaime/T6-run2-02-targets.png` |
| 2026-12-19 | T6 run 2: replacement healthy at 17:13:07 (AWS CLI) | T6 | `evidence/jaime/T6-run2-03-recovered.png` |
| 2026-12-19 | T6 run 3: terminate i-003e8dd8f56949402 at 17:49:19 (AWS CLI) | T6 | `evidence/jaime/T6-run3-01-terminate.png` |
| 2026-12-19 | T6 run 3: target out of service at 17:49:43 (AWS CLI) | T6 | `evidence/jaime/T6-run3-02-targets.png` |
| 2026-12-19 | T6 run 3: replacement healthy at 17:52:14 (AWS CLI) | T6 | `evidence/jaime/T6-run3-03-recovered.png` |
| 2026-12-19 | Alarms before the 200-user test (AWS CLI) | T4 | `evidence/jaime/T4-01-alarms-ok.png` |
| 2026-12-19 | CloudWatch graph before the test: web CPU, healthy targets, instances, ALB 5xx | T4 | `evidence/jaime/T4-02-dashboard-before.png` |
| 2026-12-19 | Auto Scaling activity every 2 minutes during the 200-user test (AWS CLI), 5 files | T4 | `evidence/jaime/T4-03-asg-activity-1.png` to `-5.png` |
| 2026-12-19 | cer-web-asg instances every 2 minutes during the test (AWS CLI); 3 in service from 18:00 | T4 | `evidence/jaime/T4-04-instances-1.png` to `-5.png` |
| 2026-12-19 | CloudWatch graph every 2 minutes during the test; CPU peaks at 85% | T4 | `evidence/jaime/T4-05-dashboard-1.png` to `-5.png` |
| 2026-12-19 | Scale-in: i-083d63b7461d80e58 terminated at 18:20:53, back to 2 (AWS CLI) | T5 | `evidence/jaime/T5-01-scale-in.png` |
| 2026-12-19 | Alarms after the test, cer-web-cpu-high OK (AWS CLI) | T5 | `evidence/jaime/T5-02-alarm-ok.png` |
| 2026-12-19 | cer-web-asg with 2 instances after scale-in (AWS CLI) | T5 | `evidence/jaime/T5-03-instances-after.png` |
| 2026-12-19 | CloudWatch graph of the whole test: CPU rise, third instance, scale-in | T5 | `evidence/jaime/T5-04-dashboard-after.png` |
| 2026-12-19 | Alarm email: cer-alb-5xx in ALARM after the T3 termination (account details hidden) | T11 | `evidence/jaime/T11-02-alarm-email-5xx.png` |
| 2026-12-19 | Alarm email: cer-healthy-hosts-low in ALARM after the T3 termination | T11 | `evidence/jaime/T11-02-alarm-email-hosts-alarm.png` |
| 2026-12-19 | Alarm email: cer-healthy-hosts-low back to OK | T11 | `evidence/jaime/T11-02-alarm-email-hosts-ok.png` |
| 2026-12-19 | Load test event 2 attendees: 1 registered of 1000, 184 sign-ups including cancelled (no event over capacity) | T7 | `evidence/jaime/T7-05-aws-capacity.png` |
| 2026-12-19 | Learner Lab credit at the end of the session: US$39 of US$50 used (user name hidden) | Cost log | `evidence/jaime/22-credit-end.png` |
| 2026-12-19 | Results, timings and findings for the session | All | `evidence/jaime/2026-12-19-test-results.md` |
| 2026-12-19 | T7 naive mode, run 1: 11 accepted for 10 places (overbooked), local MySQL 8.0.46 | T7 | `evidence/jaime/T7-naive-1.png` |
| 2026-12-19 | T7 naive mode, run 2: 50 accepted for 10 places (overbooked) | T7 | `evidence/jaime/T7-naive-2.png` |
| 2026-12-19 | T7 naive mode, run 3: 41 accepted for 10 places (overbooked) | T7 | `evidence/jaime/T7-naive-3.png` |
| 2026-12-19 | T7 safe mode, run 1: exactly 10 accepted for 10 places | T7 | `evidence/jaime/T7-safe-1.png` |
| 2026-12-19 | T7 safe mode, run 2: exactly 10 accepted for 10 places | T7 | `evidence/jaime/T7-safe-2.png` |
| 2026-12-19 | T7 safe mode, run 3: exactly 10 accepted for 10 places | T7 | `evidence/jaime/T7-safe-3.png` |
| 2026-12-19 | T6 run 3: cer-alb-5xx alarm email, 33 5xx errors in the 09:45 UTC period (17:45 MYT) | T6, T11 | `evidence/jaime/T6-run3-04-alarm-email-5xx.png` |
| 2026-12-19 | T6 run 3: cer-healthy-hosts-low ALARM email at 09:53:59 UTC (17:53:59 MYT) | T6, T11 | `evidence/jaime/T6-run3-05-alarm-email-hosts-alarm.png` |
| 2026-12-19 | T6 run 3: cer-healthy-hosts-low back to OK at 09:55:59 UTC (17:55:59 MYT) | T6, T11 | `evidence/jaime/T6-run3-06-alarm-email-hosts-ok.png` |
