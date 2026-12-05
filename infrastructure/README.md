# Infrastructure (CloudFormation)

Six stacks, deployed in this order and deleted in reverse. Each one exports the IDs
the next one imports (`cer-VpcId`, `cer-WebSecurityGroup`, `cer-BucketName`, …).

| Stack | Template | What it creates | Lifetime |
|---|---|---|---|
| cer-network | `network.yaml` | VPC 10.0.0.0/16, public and private subnets in us-east-1a and us-east-1b, internet gateway, route tables, S3 gateway endpoint | Whole project |
| cer-security | `security.yaml` | cer-alb-sg, cer-web-sg, cer-worker-sg, cer-db-sg | Whole project |
| cer-data | `data.yaml` | S3 bucket `cer-<account ID>`, RDS MySQL `cer-db`, SQS `cer-tickets` and `cer-tickets-dlq`, Parameter Store values, log group `/cer/web` | Whole project (RDS stopped between sessions) |
| cer-app | `app.yaml` | Web launch template, load balancer, target group, web Auto Scaling group (2–4, 50% CPU) | Deleted every session |
| cer-worker | `worker.yaml` | Worker launch template and Auto Scaling group (1–3, scales on queue depth) | Deleted every session |
| cer-monitoring | `monitoring.yaml` | SNS topic `cer-alerts`, five alarms, `cer-dashboard` | Deleted every session |

## Use (Git Bash, from the repo root)

```bash
python scripts/build_release.py                         # -> build/app-<hash>.zip
RELEASE_ZIP=build/app-<hash>.zip ALERT_EMAILS=a@x.com,b@y.com scripts/deploy.sh all
scripts/teardown.sh                                     # end of every session
```

- `scripts/deploy.sh data` creates `/cer/db/password` and `/cer/app/secret_key` if they
  are missing and never overwrites them, so every server shares one secret key.
- `scripts/deploy.sh app worker` starts `cer-db` first if it is stopped. Without
  `RELEASE_ZIP` or `RELEASE_KEY`, the stacks keep the release they already run.
- A new release changes the launch templates but not running instances. Replace them with
  `aws autoscaling start-instance-refresh --auto-scaling-group-name cer-web-asg --preferences MinHealthyPercentage=50`
  (and the same for `cer-worker-asg`).
- `scripts/teardown.sh --everything` is for the end of the project only. Empty the
  bucket in the S3 console first.

Learner Lab limits: every instance uses `LabInstanceProfile` (no IAM resources are
created, so no capabilities flag is needed). `docs/iam-policy.json` is the
least-privilege policy we would use in a normal account.
