# Deployment

## Shipping a new version

Once the AWS stacks exist, a new version goes live with one command, run in Git Bash inside a
Learner Lab session (after pasting the session's credentials into `~/.aws/credentials`):

```bash
scripts/ship.sh
```

It checks you are on a clean `main`, builds the release zip, uploads it and updates the app
and worker stacks (`scripts/deploy.sh app worker`), replaces the servers **one at a time**,
and finally prints `/health` and the version the load balancer now serves.

### How the servers are replaced

Learner Lab's service control policy denies `autoscaling:StartInstanceRefresh`, so `ship.sh`
does its own rolling replacement, `cer-web-asg` first, then `cer-worker-asg`:

1. It suspends the group's **AZ rebalancing** (`suspend-processes --scaling-processes
   AZRebalance`), so Auto Scaling does not move servers between AZs on its own while they are
   replaced, and records the instance IDs running now (the old ones).
2. For each old instance, one at a time:
   - raises the group's desired capacity by one (`set-desired-capacity`, within the group's max)
   - waits until the new instance is `InService`, and for the web group also `healthy` in the
     `cer-web-tg` target group
   - terminates an old instance **in the same AZ as the new one** with
     `terminate-instance-in-auto-scaling-group --should-decrement-desired-capacity`, so the two
     AZs keep the same number of servers
   - waits until the group is back to its normal size with every instance healthy.

   If no old instance is left in the new one's AZ, it terminates an old one without lowering
   the size (Auto Scaling starts the replacement in that old instance's AZ), then sets the size
   back (Auto Scaling removes one from the fuller AZ). An old instance that Auto Scaling has
   already removed by itself is skipped. The web group never has fewer than its normal number
   of healthy servers.
3. When the group is done it resumes AZ rebalancing and waits until the AZs are even. A
   `trap` also resumes it if the script fails or is stopped; if it cannot, it prints the
   `resume-processes` command to run.
4. **Fallback:** if `set-desired-capacity` or `terminate-instance-in-auto-scaling-group` is
   also denied (AccessDenied), it terminates one old instance at a time without changing the
   desired capacity (using `ec2 terminate-instances` if the Auto Scaling call is refused),
   waits until Auto Scaling's replacement is healthy, then does the next. The group runs one
   server short for a few minutes each time. The same happens for a group already at its max.

Why: on the first real run (8 Dec) the first new web server started in us-east-1a and the
script removed the old one in 1b. Auto Scaling's AZ rebalancing then replaced the other old
server by itself, and the script stopped with "No managed instance found" when it tried to
remove it.

The script prints which method it used (`== servers replaced using: ...`). If a new server
never becomes healthy, it stops after 45 minutes (`REFRESH_TIMEOUT`) without removing any
more old servers.

There is **no manual database step**: each new web server runs `flask safe-upgrade` before it
starts. It takes a MySQL named lock so only one server migrates at a time, and if a migration
fails that server never starts, so the load balancer keeps using the old ones. Migrations are
always additive, so old and new servers can share the database during the replacement.

The EC2 launch template downloads the release, loads its settings from SSM Parameter Store
and starts Gunicorn behind Nginx – no manual steps, so Auto Scaling can launch new servers
on its own. Everything the AWS side needs is in [`handoff-jaime.md`](handoff-jaime.md).

## Continuous integration

Every push and pull request to `main` runs [GitHub Actions](../.github/workflows/ci.yml): the
full test suite, `flask safe-upgrade` twice against a real MySQL 8 container, the
concurrency experiment (it must report CORRECT), and the release build. The release zip is
attached to each run as a downloadable artifact.

**Why CI does not deploy:** Learner Lab credentials expire every few hours and Learner Lab
cannot create IAM users or GitHub OIDC roles, so GitHub cannot hold working AWS credentials;
`scripts/ship.sh`, run inside a lab session, is the deploy step.

---

[← Back to the README](../README.md) · [All docs](README.md)
