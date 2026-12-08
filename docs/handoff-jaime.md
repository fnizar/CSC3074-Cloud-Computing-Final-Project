# Hand-off: application → AWS (Nuha → Jaime)

Everything the EC2 instances need from the application side, and what changed
from the plan in the team guide.

## 0. Shipping a new version (added 6 Dec) – the only thing you need to do

Once the stacks exist, a new version goes live with **one command**:

1. Open the Learner Lab and start it; copy the AWS CLI credentials into `~/.aws/credentials`.
2. In Git Bash, from the repo root:

   ```bash
   scripts/ship.sh
   ```

That's all. The script:
- checks you are on a clean `main`, then pulls
- builds the release zip
- runs `scripts/deploy.sh app worker` (uploads the zip to `deploy/` and updates `ReleaseKey`)
- replaces the servers **one at a time**, `cer-web-asg` first, then `cer-worker-asg`, and prints
  progress every 30 s:
  1. suspends **AZ rebalancing** on the group (`suspend-processes --scaling-processes
     AZRebalance`) and notes the instance IDs running now (the old ones)
  2. for each old one: raises the desired capacity by 1 (`set-desired-capacity`, within the
     group's max), waits until the new server is `InService` (and `healthy` in `cer-web-tg`
     for the web group), then removes an old server **in the same AZ as the new one** with
     `terminate-instance-in-auto-scaling-group --should-decrement-desired-capacity` and waits
     until the group is back to its normal size with every server healthy.
     If no old server is left in the new one's AZ, it terminates an old one *without*
     lowering the size (so its replacement starts in that AZ), then sets the size back
     (Auto Scaling removes a server from the fuller AZ), so the AZs stay even.
     An old server that Auto Scaling has already removed by itself is skipped
     ("already replaced by Auto Scaling").
  3. resumes AZ rebalancing (`resume-processes`) when the group is done, **and also if the
     script fails or is stopped** (a `trap`), then waits until the AZs are even
  3. **fallback:** if Learner Lab also refuses `set-desired-capacity` or
     `terminate-instance-in-auto-scaling-group` (AccessDenied), it terminates one old server at
     a time instead (with `ec2 terminate-instances` if the Auto Scaling call is refused) and
     waits until Auto Scaling's replacement is healthy before the next one. The web group then
     runs on one server for a few minutes each time; the site stays up.

  It prints `== method: scale-up` or `== method: terminate-only (...)` when it decides, and
  `== servers replaced using: ...` at the end. Please send Nuha that line too.
- prints `/health` from the load balancer and checks the footer shows the new version.

**First real run (8 Dec, 8aa6844):** scale-up worked, but the script stopped on the 2nd
web server with "No managed instance found for instance ID i-033e…". The first new server
had started in us-east-1a and the script then removed the old server in 1b, leaving both in
1a; Auto Scaling's AZ rebalancing started a server in 1b and terminated the other old one
by itself (activity log 06:34), so the script tried to remove a server that was already gone.
Fixed by the three changes above. If AZ rebalancing was already suspended before `ship.sh`
runs, it leaves it suspended. If the script ever stops while AZ rebalancing is suspended and
cannot resume it, it prints the `resume-processes` command to run.

It takes about 15–25 minutes. Send Nuha the `/health` line, the "servers replaced using" line
and the "Shipped: version …" line at the end.

**Why not an instance refresh?** The first version of `ship.sh` used
`aws autoscaling start-instance-refresh`, but Learner Lab's service control policy denies
`autoscaling:StartInstanceRefresh` (found when shipping 584fd5e on 8 Dec), so the script now
does the rolling replacement itself.

**No database step any more.** Each new web server runs `flask safe-upgrade` before it starts
(`ExecStartPre` in `deploy/cer-web.service`). It takes a MySQL lock (`GET_LOCK('cer_migrate')`), so
only one server migrates at a time, then applies any new migrations. If a migration fails, that
server's web service does not start, its `/health` fails, and the load balancer keeps using the
old servers, so the site stays up. In that case `ship.sh` stops after 45 minutes and says so
(old servers are only removed after their replacement is ready);
look at `journalctl -u cer-web` on the new instance (Session Manager) and tell Nuha. The
message also shows the command to put the group back to its normal desired capacity.
Migrations are always additive (new tables or new nullable columns), so old and new servers
can run side by side during the replacement. The worker never migrates.

**Why GitHub can't deploy by itself:** Learner Lab credentials expire every few hours and the
lab can't create IAM users or GitHub OIDC roles, so GitHub cannot hold working AWS credentials.
GitHub Actions only tests and builds every push; `ship.sh`, run inside a lab session, is the
deploy step.

## 1. Build and upload a release (manual way; `ship.sh` does this for you)

```bash
python scripts/build_release.py                      # → build/app-<git hash>.zip
aws s3 cp build/app-<git hash>.zip s3://cer-<account ID>/deploy/
```

Use this `ReleaseKey` in the cer-app and cer-worker stacks: `deploy/app-<git hash>.zip`.
The footer of every page shows the version, so you can check which release an instance runs.

**Change from the plan:** the build script is `scripts/build_release.py` (Python, works on
Windows and Linux) instead of `build_release.sh`.

## 2. What is inside the zip (unzips to /opt/cer)

| Path | Purpose |
|---|---|
| `app/` | Flask web app (`app:create_app()`) |
| `worker/` | Ticket worker (`python -m worker.worker`) |
| `migrations/` | Database migrations (`flask db upgrade`) |
| `deploy/load_env.sh` | Parameter Store → `/etc/cer/app.env` (executable, Linux line endings) |
| `deploy/cer-web.service` | Runs `flask safe-upgrade` (database migrations, with a lock), then Gunicorn on 127.0.0.1:8000, 3 workers |
| `deploy/cer-worker.service` | Ticket worker |
| `deploy/nginx-cer.conf` | Nginx port 80 → Gunicorn, 6 MB upload limit |
| `deploy/cloudwatch.json` | Ships `/var/log/cer/app.log` and the Nginx access log to `/cer/web` |
| `requirements.txt` | Includes gunicorn |
| `VERSION` | Git hash shown in the footer |

The user data in the "AWS setup details" tab works as written with this zip.

## 3. Settings the app reads (from Parameter Store via load_env.sh)

| Parameter | Environment variable | Required |
|---|---|---|
| /cer/db/host | DB_HOST | yes |
| /cer/db/name | DB_NAME | yes |
| /cer/db/user | DB_USER | yes |
| /cer/db/password (SecureString) | DB_PASSWORD | yes |
| /cer/app/secret_key (SecureString) | APP_SECRET_KEY | yes – same on every instance, or logins break between instances |
| /cer/s3/bucket | S3_BUCKET | yes – without it files are saved on the instance's disk |
| /cer/sqs/queue_url | SQS_QUEUE_URL | yes – without it tickets are made inside the web request |
| (written by load_env.sh) | AWS_REGION | yes |
| (written by load_env.sh) | DB_SSL_CA | automatic – path of the Amazon RDS certificate bundle that `load_env.sh` downloads to `/etc/cer/rds-global-bundle.pem`; turns on TLS with certificate checks for the RDS connection |

`DB_PORT` defaults to 3306. The services also set `LOG_FILE=/var/log/cer/app.log`
and (web only) `BEHIND_PROXY=1`.

**Never set `REGISTRATION_MODE` on AWS** – the default `safe` is required. `naive` is
only for the concurrency experiment on a laptop.

## 4. One-time commands (from one web instance, via Session Manager)

The database tables are now created and updated automatically when a web server starts
(`flask safe-upgrade`, see section 0), so `flask db upgrade` is no longer needed. Only the
first admin account is still made by hand, once:

```bash
sudo -u cer bash -c 'set -a; . /etc/cer/app.env; cd /opt/cer; FLASK_APP="app:create_app" venv/bin/flask create-admin --name "Cloud Admin" --email <admin email> --password <strong password>'
```

`/etc/cer/app.env` is only readable by root, so if the `sudo -u cer` form cannot read it,
run the same command as root with `bash -c` instead.

## 5. Health check behaviour

`GET /health` → **200** `{"status":"ok","database":"reachable","instance":..., "zone":...}`
when the database answers, **503** when it does not (the reason is written to the app log).
Successful health checks are not logged, to keep the logs readable.

## 6. Changes from the plan that affect AWS

1. **Posters upload through the app**, not straight from the browser to S3.
   → The bucket **does not need a CORS rule**.
2. **IAM (for the least-privilege policy document):** instances need
   - `s3:PutObject`, `s3:GetObject` on `posters/*`, `tickets/*`, `exports/*`
   - `s3:DeleteObject` on `posters/*` only (removes a replaced or deleted event's poster; versioning keeps a recoverable copy)
   - `s3:GetObject` on `deploy/*`
   - `sqs:SendMessage` (web), `sqs:ReceiveMessage`, `sqs:DeleteMessage` (worker) on `cer-tickets`
   - `ssm:GetParametersByPath` on `/cer/*`, `kms:Decrypt` via SSM
3. **Presigned links use Signature Version 4** and expire after **300 seconds**.
4. **Instance metadata:** the footer reads the instance ID and AZ with **IMDSv2** (token first),
   so `IMDSv2 required` in the launch template is fine.
5. **Logs:** one line per request with `instance=<id>`, written to `/var/log/cer/app.log`.
   The `cer` user must own `/var/log/cer` (the user data already does `chown`).

## 6b. TLS to RDS and encrypted EBS (added 5 Dec)

- **TLS to RDS:** on start-up `load_env.sh` downloads Amazon's public RDS certificate bundle
  from `https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem` (instances reach it
  through the internet gateway) and sets `DB_SSL_CA`. The app then refuses any database
  connection that is not encrypted and checks the certificate and host name. If the download
  fails, a warning is written to the journal and the app connects without TLS, so the site
  stays up. Nothing to configure on RDS: MySQL 8 on RDS accepts TLS by default.
  Check on an instance: `grep DB_SSL_CA /etc/cer/app.env`.
- **Encrypted EBS (please add):** in `cer-web-lt` and `cer-worker-lt`, set the root volume to
  encrypted, so it does not depend on the account's default setting:

  ```yaml
  BlockDeviceMappings:
    - DeviceName: /dev/xvda
      Ebs: { VolumeType: gp3, VolumeSize: 8, Encrypted: true, DeleteOnTermination: true }
  ```
- **IAM policy document:** `ssm:GetParametersByPath` is authorised against the path itself,
  so list both `arn:aws:ssm:us-east-1:<account>:parameter/cer` and `.../parameter/cer/*`.

## 7. Quick checks after a deploy

- `curl http://<alb address>/health` → 200 with an instance ID
- Refresh the home page: the footer alternates between two instance IDs in us-east-1a and us-east-1b
- Register for an event → a message appears on `cer-tickets` → a ticket appears in `tickets/` within seconds
