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
