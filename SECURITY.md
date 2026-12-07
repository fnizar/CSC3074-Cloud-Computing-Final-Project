# Security policy

## Reporting a problem

**Please do not open a public issue for a security problem.**

Report it privately instead: on GitHub, open this repository's **Security** tab and choose
**Report a vulnerability**. Only the maintainers can see the report.

Please include:

- what the problem is and which page, setting or file it affects
- the steps to reproduce it
- what an attacker could do with it.

We aim to reply within a week. Please give us a reasonable time to fix it before you
talk about it publicly; we are happy to credit you in the fix.

## Supported versions

Only the latest version on the `main` branch is supported.

## What is in scope

The Flask app (`app/`, `worker/`), the deployment files (`deploy/`, `scripts/`) and the
CloudFormation templates (`infrastructure/`).

## Things that are not secrets

These values in the repository are **public on purpose** and only work on a local laptop
or in the test suite. Never use them on a real server:

- the local Docker database passwords in `.env.example`
- the demo student password in `app/demo.py` (`flask seed-demo`)
- the throwaway CI passwords in `.github/workflows/ci.yml`
- the passwords and keys inside `tests/`.

Real secrets live in a git-ignored `.env` file locally and in AWS SSM Parameter Store
(SecureString) on AWS.
