# Contributing

Thanks for helping! This guide covers running the app, testing it and the few rules
that keep the AWS deployment safe.

## Run it locally

You need **Python 3.12** and **Docker Desktop**. No AWS account is needed. The commands
are for Windows PowerShell; on macOS or Linux use `.venv/bin/python` instead of
`.venv\Scripts\python`.

```powershell
Copy-Item .env.example .env                                   # local settings (never commit .env)
docker compose up -d                                          # MySQL 8 on port 3307
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m flask --app app:create_app db upgrade
.venv\Scripts\python -m flask --app app:create_app create-admin
.venv\Scripts\python -m flask --app app:create_app seed-demo   # optional demo data
.venv\Scripts\python -m flask --app app:create_app run --debug # http://127.0.0.1:5000
```

Without `S3_BUCKET` and `SQS_QUEUE_URL`, files are saved in `instance/uploads/` and QR
tickets are made straight away. Every setting is listed in [`.env.example`](.env.example).

## Test it

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python scripts\concurrency_experiment.py --mode safe   # must print CORRECT
```

The tests use an in-memory database and fake S3/SQS, so they need no Docker and no AWS.
**All tests must pass before you open a pull request**, and every new feature or bug fix
needs a test. CI runs the same checks on every pull request.

## Rules

1. **Database changes are additive only.** Every model change needs a new Alembic
   migration:

   ```powershell
   .venv\Scripts\python -m flask --app app:create_app db migrate -m "short description"
   ```

   A migration may add tables, add nullable columns or add columns with a default. It must
   **not** rename or drop tables or columns, or make an existing column stricter. During a
   rolling deploy, old and new servers share the same database, so the old code must keep
   working with the new schema. Each server runs `flask safe-upgrade` at start-up, so
   there is no manual database step.
2. **Do not weaken capacity-safe registration** in `app/registrations/service.py` (the
   conditional `UPDATE`, the row lock and the unique constraint). `REGISTRATION_MODE`
   stays `safe` everywhere except the concurrency experiment.
3. **Keep the servers stateless.** No files, sessions or caches on the server's own disk:
   data goes to the database and files go to S3 (through `app/storage.py`).
4. **Keep the AWS contract**: `/health` and its status codes, `app:create_app()`,
   `python -m worker.worker`, the environment variable names and the footer with the
   instance ID, zone and version. New settings must be optional with safe defaults.
5. **No secrets in Git**: never commit `.env`, keys, `*.pem`, `instance/` or `build/`.
6. **No new outside calls or third-party scripts** in pages: maps, share and icons are
   built from the project's own code and files.
7. Pages must work on a phone and with the keyboard (visible focus, labels on every
   control).

## Pull requests

- Keep each pull request to one change, with a clear title and a short description of
  what changed and how you checked it.
- Fill in the checklist in the pull request template.
- Security problems: please **do not** open an issue; follow [SECURITY.md](SECURITY.md).

By contributing you agree that your work is released under the [MIT License](LICENSE) and
that you will follow the [Code of Conduct](CODE_OF_CONDUCT.md).
