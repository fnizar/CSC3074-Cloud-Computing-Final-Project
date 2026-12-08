# Secrets and privacy scan (Phase 7)

Date: 7 December 2026. Scope: **every file version in the whole Git history** (42
commits, 314 file versions, all branches), plus every commit message and author line.
Nothing was changed and no history was rewritten.

## Result: no real secrets found

| Check | How | Result |
|---|---|---|
| detect-secrets 1.5.0 on the current files | `detect-secrets scan` | 24 hits, **all false positives** (see below) |
| detect-secrets on every past file version | each version from `git rev-list --objects --all` scanned | same hits only, nothing new from older versions |
| 12-digit AWS account ID | regex over `git log -p --all` | **none** (templates only say `ACCOUNT_ID` / `<account>`) |
| `AKIA` / `ASIA` access keys | regex | **none** |
| Learner Lab session tokens, secret access keys, GitHub/Slack/API tokens | regex | **none** |
| Private keys (`BEGIN … PRIVATE KEY`) | regex | **none** |
| `.pem`, `.key`, `.env`, `instance/`, `build/`, database files ever committed | list of every path in history | **none** |
| Real AWS resource IDs (VPC, subnet, security group, instance, AMI, RDS endpoint, SQS URL) | regex | **none**: only placeholders and private ranges such as `10.0.1.0` |
| Phone numbers | regex | only fake ones such as `+60 3-1234 5678` |

### The 24 detect-secrets hits (all safe)

- **Test passwords** in `tests/`: `password123`, `adminpass123`, `test-secret`,
  `attacker-key`. These only exist inside the in-memory test database.
- **CI throwaway values** in `.github/workflows/ci.yml`: `ci-only-password`,
  `ci-only-root-password`, `ci-only-secret-key`. The database lives for one CI run.
- **Demo password** `demo12345` in `app/demo.py`. It's public on purpose (see point 3 below).
- **"Basic auth"** `https://user:pass@instagram.com/club` in `tests/test_organiser.py`.
  This is the test proving such links are **refused**.
- **"Hex high entropy"**: the Alembic revision IDs (e.g. `c3e5a7b9d024`), not secrets.

## Things for you to decide (none of them is a leak)

1. **Real email addresses in the repo**: only the two authors'.
   - Nuha's Gmail address is in the commit author lines, `CLAUDE.md` line 19 and
     `docs/nuha-checklist.md` line 13.
   - Jaime's Gmail address is only in Jaime's 4 commit author lines.
   - Author lines can't be removed without rewriting history.
   - The two file mentions can simply be edited out in a normal commit, if you'd like.
   - For future commits you could switch to your GitHub "noreply" address
     (GitHub → Settings → Emails).
2. **Jaime's commits are signed "ksozraumm"**, not her name. That's fine, but she may
   want her real name on them before the repo is public. Fixing old commits would mean
   rewriting history, so it's probably best left as it is.
3. **Local and demo passwords written in the repo**:
   - The local admin's `cloud2026` (in `CLAUDE.md` and `docs/claude-code-spec.md`).
   - `demo12345` for the demo students.
   - `localdevpass` / `localrootpass` in `.env.example` for the local Docker database.

   These are fine for a laptop. But **do not use them anywhere real**:
   - The AWS admin account must have a different password.
   - If you ever ran `flask seed-demo` on AWS, anyone reading the repo could log in as a
     demo student there. Run `flask clean-demo` on AWS before the demo or before making
     the repo public.
   - If `cloud2026` is a password you use for anything personal, change that one.
4. **`amy@1example.com`** is a made-up test login. However, `1example.com` (unlike
   `example.com`) is a real domain someone could own. Changing it to `example.com` in the
   docs is a harmless normal commit.
5. **AI files in the repo**:
   - `CLAUDE.md` and the two spec files are public once the repo is public.
   - That matches your AI-use disclosure, but it's your call whether to keep them in the
     public repo.

## Decisions (8 December 2026, Nuha)

1. **Emails:** removed Nuha's Gmail address from `CLAUDE.md` and
   `docs/nuha-checklist.md`. Commit author lines are left as they are (no history rewrite).
2. **Jaime's commit name:** left as it is (no history rewrite).
3. **Local and demo passwords:** left in the repo on purpose. They only work on a laptop.
   `SECURITY.md` lists them as public test values.
4. **`amy@1example.com`:** changed to `amy@example.com` in `CLAUDE.md` and
   `docs/claude-code-spec.md`. No seed code used it.
5. **AI files:** `CLAUDE.md` and the spec files stay; they are part of the AI-use
   disclosure.

**When the repo goes public:** only **after the coursework is marked and the AWS stacks
are torn down** (`scripts/teardown.sh --everything`), and only with Jaime's agreement. By then there
is no live server where the demo or local passwords could be tried. Before switching it
to public:
- turn on GitHub private vulnerability reporting (Settings → Code security)
- run this scan again on the latest `main`.

## If something had been found

The usual options:
- Delete the secret and **rotate it** (make a new key or password). Rotation is what
  actually makes you safe.
- Optionally, rewrite history with `git filter-repo` and force-push. Everyone then has
  to re-clone.

Nothing here needs either step.
