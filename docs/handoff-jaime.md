# Hand-off: application → AWS (Nuha → Jaime)

Everything the EC2 instances need from the application side, and what changed
from the plan in the team guide.

## 1. Build and upload a release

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
| `deploy/cer-web.service` | Gunicorn on 127.0.0.1:8000, 3 workers |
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

```bash
sudo -u cer bash -c 'set -a; . /etc/cer/app.env; cd /opt/cer; FLASK_APP="app:create_app" venv/bin/flask db upgrade'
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
