# Jaime's AWS evidence (5 December 2026)

Screenshots from the first full build in the Learner Lab, taken by Jaime and copied from the project Overview document (AWS setup details tab). The account ID, Learner Lab user names, email addresses and resource names that contain the account ID are blacked out. The load balancer address and public IP shown belong to a session that has since been torn down.

| File | What it shows | Test |
|---|---|---|
| [00-credit-start.png](00-credit-start.png) | Learner Lab credit at the start: US$10.1 of US$50 used | Cost log |
| [01-vpc-resource-map.png](01-vpc-resource-map.png) | cer-vpc resource map: 4 subnets across us-east-1a and us-east-1b, public and private route tables, internet gateway, S3 gateway endpoint | Setup |
| [02-sg-alb.png](02-sg-alb.png) | cer-alb-sg: one inbound rule, HTTP 80 from the internet | T8 |
| [02-sg-web.png](02-sg-web.png) | cer-web-sg: HTTP 80 from cer-alb-sg only | T8 |
| [02-sg-worker.png](02-sg-worker.png) | cer-worker-sg: no inbound rules | T8 |
| [02-sg-db.png](02-sg-db.png) | cer-db-sg: MySQL 3306 from the web and worker groups only | T8 |
| [03-rds-config.png](03-rds-config.png) | RDS cer-db: available, db.t3.micro, MySQL 8.0, encrypted, 20 GiB gp3 | Setup |
| [04-s3-public-access.png](04-s3-public-access.png) | S3 bucket: Block all public access on; bucket policy denies insecure transport | T8 |
| [04-s3-versioning-encryption-1.png](04-s3-versioning-encryption-1.png) | S3 bucket: versioning enabled | T10 |
| [04-s3-versioning-encryption-2.png](04-s3-versioning-encryption-2.png) | S3 bucket: default encryption SSE-S3 | Setup |
| [05-sqs-redrive.png](05-sqs-redrive.png) | SQS cer-tickets: encrypted, dead-letter queue cer-tickets-dlq after 3 receives | T9 |
| [06-parameter-store.png](06-parameter-store.png) | Parameter Store /cer: 7 parameters, passwords and secret key as SecureString (values never shown) | Setup |
| [07-target-health.png](07-target-health.png) | Target group cer-web-tg: 2 healthy targets, one in each AZ | T2 |
| [08-health-check.png](08-health-check.png) | /health through the load balancer: status ok, database reachable, instance and zone | T2 |
| [09-db-tls-and-migration-1.png](09-db-tls-and-migration-1.png) | Database setup on a web server: TLS bundle configured, migration ran, admin account created | T1 |
| [09-db-tls-and-12-rds-rows.png](09-db-tls-and-12-rds-rows.png) | Database connection uses TLS (Ssl_cipher TLS_AES_256_GCM_SHA384); event and registration rows after the first registration | T1 |
| [10-footer-instance-a.png](10-footer-instance-a.png) | Page footer: served by a web server in us-east-1a | T2 |
| [10-footer-instance-b.png](10-footer-instance-b.png) | Page footer: same page served by a web server in us-east-1b | T2 |
| [11-s3-poster.png](11-s3-poster.png) | Uploaded event poster stored under posters/ in S3 | T1 |
| [13-ticket-qr.png](13-ticket-qr.png) | QR ticket made by the worker, shown under My registrations | T1 |
| [14-s3-tickets.png](14-s3-tickets.png) | QR ticket image stored under tickets/ in S3 | T1 |
| [15-sns-confirmed-1.png](15-sns-confirmed-1.png) | SNS email subscription to cer-alerts confirmed | T11 |
| [15-sns-confirmed-2.png](15-sns-confirmed-2.png) | Topic cer-alerts: one subscription confirmed, one still pending | T11 |
| [16-alarms.png](16-alarms.png) | CloudWatch alarms: 9 alarms, including the target-tracking scaling alarms | T11 |
| [17-dashboard.png](17-dashboard.png) | CloudWatch dashboard cer-dashboard: load balancer, instances, RDS and SQS widgets with data | Monitoring |
| [18-log-streams.png](18-log-streams.png) | CloudWatch Logs /cer/web: app and nginx log streams from each web server | Monitoring |
| [19-t8-direct-ip.png](19-t8-direct-ip.png) | A web server's public IP times out; the load balancer answers | T8 |
| [19-t8-expired-link.png](19-t8-expired-link.png) | A poster link opened after 5 minutes: AccessDenied, Request has expired | T8 |
| [19-t8-imdsv2.png](19-t8-imdsv2.png) | IMDSv2 required on every running web and worker instance | T8 |
| [20-cli-checks.png](20-cli-checks.png) | CLI checks: RDS not public and encrypted; bucket blocks all public access | T8 |
