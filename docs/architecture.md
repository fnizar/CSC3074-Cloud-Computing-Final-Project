# Architecture

<p align="center"><img src="diagrams/architecture-aws.png" alt="AWS architecture: load balancer, web Auto Scaling group in two Availability Zones, RDS MySQL, SQS worker tier, S3, Parameter Store and CloudWatch" width="100%"></p>

## Request flow

```mermaid
flowchart LR
    U["👩‍🎓 Students & admins"] -->|HTTP| ALB["Application<br/>Load Balancer"]
    subgraph VPC["VPC · us-east-1"]
        direction LR
        ALB --> A["EC2 web · AZ a"]
        ALB --> B["EC2 web · AZ b"]
        A & B -->|"one SQL transaction"| RDS[("RDS MySQL<br/>private subnet")]
        A & B -->|"ticket job"| Q[["SQS queue"]]
        Q --> W["EC2 worker"]
    end
    W -->|"QR ticket"| S3[("S3 bucket<br/>private")]
    A & B -->|"posters, exports"| S3
    S3 -. "5-minute presigned link" .-> U
    CW["CloudWatch<br/>metrics · alarms · logs"] -. watches .- VPC
```

1. A request reaches the **load balancer**, which sends it to a healthy web server in either Availability Zone.
2. The web server records the registration in **RDS** in a single transaction (see below).
3. Only after that commits, it drops a **ticket job** on the **SQS** queue and replies straight away.
4. A **worker** server draws the QR code and saves it in a **private S3 bucket**.
5. The student sees the ticket through a **presigned link** that expires after five minutes.

Web servers keep nothing on their own disk – sessions are signed cookies, files live in S3
and data lives in RDS – so any server can answer any request, and a server can be replaced
at any moment. **Auto Scaling** keeps 2 to 4 web servers running at about 50 % CPU, and
replaces any server that fails its health check.

## Never overbooking

With several servers taking registrations at the same moment, the obvious code –
*count the registrations, then insert one if there is room* – lets two servers both see
"1 place left" and both sell it. Our version asks the database to check and take the
place in **one step**:

```sql
UPDATE events SET seats_taken = seats_taken + 1
 WHERE id = :event_id AND seats_taken < capacity;   -- 0 rows changed → "Event full"
INSERT INTO registrations (event_id, user_id) ...;  -- unique (event_id, user_id) → no duplicates
COMMIT;                                              -- only now: queue the QR ticket
```

MySQL locks the event's row during the `UPDATE`, so competing requests queue up and each one
re-checks the condition. The result, measured with
[`scripts/concurrency_experiment.py`](../scripts/concurrency_experiment.py):

<p align="center">
  <img src="screenshots/concurrency.png" alt="50 simultaneous registrations for 10 places: safe version accepts exactly 10, naive version accepts 50" width="80%">
</p>

## Security

- Only the load balancer is reachable from the internet; web servers accept traffic from it
  alone, and the database sits in private subnets.
- No passwords or keys in this repository – secrets come from SSM Parameter Store (SecureString)
  on AWS and from a git-ignored `.env` locally.
- Servers use an IAM instance role (temporary credentials), never stored access keys.
- The connection to RDS is encrypted with TLS and the server certificate is verified.
- The S3 bucket is private; users only get presigned links that expire after five minutes.
- Every response carries browser security headers (`app/security_headers.py`): a Content-Security-Policy that only allows the site itself plus S3 images, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, a Referrer-Policy and a Permissions-Policy.
- Passwords are hashed with scrypt; every form has CSRF protection; QR tickets are signed so
  they cannot be forged; CSV exports neutralise spreadsheet formulas.

---

[← Back to the README](../README.md) · [All docs](README.md)
