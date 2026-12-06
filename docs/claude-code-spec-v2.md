# Claude Code spec v2: "real feel" features, open-source prep and one-command shipping

Owner: Nuha. Read `CLAUDE.md` first; every rule there still applies (no AI attribution
anywhere, commits as Nuha, tests before every commit, `REGISTRATION_MODE` stays `safe`,
never commit secrets). Work **one phase at a time** and **stop after each phase** with a
short summary and the exact URLs Nuha should open to check it in the browser.

## 0. Ground rules for this round

1. **Do not change the AWS contract** (see `CLAUDE.md` and `docs/handoff-jaime.md`):
   - `/health` JSON and status codes, `app:create_app()`, `python -m worker.worker`
   - all existing environment variable names
   - the footer with instance ID, AZ and version
   - no local disk state
   New settings must be **optional with safe defaults**, so the servers need no new
   Parameter Store values.
2. **No new AWS services and no new outbound calls from the servers.** No SES, no
   CloudFront, no maps API keys, no third-party scripts. Map, share and likes are built
   from our own code and assets only.
3. **Do not weaken `app/registrations/service.py`.** The capacity-safe registration is
   Nuha's deep dive. Phase 6 (waitlist) is the only phase that may touch it, and only if
   Nuha says "go" after Phase 5.
4. **Every database change is a new Alembic migration and must be additive** (new tables
   or new nullable columns or columns with defaults; no renames or drops). During a
   rolling deploy old and new servers run side by side on the same database, so the old
   code must keep working with the new schema.
5. Keep the current look (design system from v1). New UI must work on mobile, pass
   keyboard navigation and have visible focus states.
6. Add tests for every feature. All tests pass before each commit.
7. After each phase: update `docs/nuha-checklist.md`, add one row to `docs/ai-use-log.md`,
   commit as Nuha with a plain message (no attribution lines), push to `main`.

---

## Phase 1: One-command shipping (do this first, so Jme does almost nothing)

**Goal:** once Jme's AWS stacks exist, a new version goes live with **one command** and
**no manual database steps**.

### 1a. Automatic, safe migrations at start-up
- Add a CLI command `flask safe-upgrade` (in the app's commands module) that:
  1. takes a MySQL named lock: `SELECT GET_LOCK('cer_migrate', 120)`
  2. runs `flask db upgrade` (Alembic `upgrade head`)
  3. releases the lock: `SELECT RELEASE_LOCK('cer_migrate')`
  4. on SQLite (tests and local runs without MySQL) skips the lock and just upgrades.
  This makes it safe when several new instances start at the same moment.
- In `deploy/cer-web.service` add, after the `load_env.sh` line:
  `ExecStartPre=/opt/cer/venv/bin/flask --app app:create_app safe-upgrade`
  It must run as the `cer` user with the same environment file. If it fails, the service
  must not start; `/health` then fails and the ALB keeps sending traffic to the old
  instances, so a bad migration never takes the site down.
- The worker does **not** run migrations.
- Test: `safe-upgrade` on an empty SQLite database creates all tables; running it twice is
  harmless.

### 1b. `scripts/ship.sh` (run by Jme, in Git Bash, inside a Learner Lab session)
One script that does the whole release:
1. Refuse to run if the working tree is dirty or the branch is not `main`; then `git pull`.
2. Build the release with `python scripts/build_release.py` (prints the zip path).
3. Run `RELEASE_ZIP=<zip> scripts/deploy.sh app worker`. This uploads the zip to
   `deploy/` and updates the stacks' `ReleaseKey`, so the launch templates point at the
   new release.
4. Start an instance refresh on `cer-web-asg` and `cer-worker-asg` with
   `MinHealthyPercentage=50` and `InstanceWarmup=300`. Then poll every 30 s and print
   progress until both finish, or report the failure reason and stop.
5. Print `/health` from the ALB and the version in it, so Jme can confirm the new version
   is live.
- Use the same helpers and style as `scripts/deploy.sh` (`set -euo pipefail`, clear
  `==` progress lines). It must work in Git Bash on Windows (no GNU-only flags).
- Add a "Shipping a new version" section to `docs/handoff-jaime.md`. It should say that
  shipping is now just: open the Learner Lab, paste credentials, run `scripts/ship.sh`.

### 1c. Continuous integration on GitHub (no AWS access needed)
- `.github/workflows/ci.yml`: on every push and pull request to `main`, start a MySQL 8
  service container, install `requirements-dev.txt`, run `python -m pytest`, run
  `python scripts/build_release.py`, and upload the zip as a workflow artifact.
- Add a CI status badge to the README.
- **Why it can't deploy automatically:** Learner Lab credentials expire every few hours
  and Learner Lab cannot create IAM users or GitHub OIDC roles. So GitHub cannot hold
  working AWS credentials, and `ship.sh` run inside a lab session is the deploy step. Put
  this sentence in the README's deployment section.

**Stop. Nuha checks:** the CI run is green on GitHub, the artifact downloads, and
`flask safe-upgrade` works locally.

---

## Phase 2: Campus map and venue

**Goal:** each event shows where it is on a campus map, like the MyCampus app does, using
our **own** drawing.

- **Do not copy** the official Sunway campus map, the MyCampus app's images, logos or
  branding, and do not fetch anything from them. Draw an original, simplified campus plan.
- `app/static/campus/campus.json` describes the campus:
  ```json
  {
    "name": "Sunway University (sample)",
    "note": "Simplified sample plan, not to scale",
    "viewBox": "0 0 1000 700",
    "buildings": [
      {"id": "A", "name": "Building A", "shape": [[x,y],[x,y],...], "label_at": [x,y]}
    ],
    "paths": [[[x,y],[x,y]]],
    "landmarks": [{"name": "Main entrance", "at": [x,y]}]
  }
  ```
  - Start with 6–8 placeholder buildings, paths and an entrance.
  - Put a `TODO(Nuha)` note in the README saying where to edit the real building names
    and rough positions.
  - The file path can be overridden with an optional `CAMPUS_CONFIG` setting (default: the
    bundled file). Other universities can then swap in their own campus, which suits open
    source.
- Render the map as **inline SVG** from that JSON in a Jinja macro. No external map
  tiles. Show it in two places:
  1. **Event detail page:** the event's building is highlighted with a pin and label,
     and the other buildings are dimmed. Add a "Getting there" line from the optional
     `directions` text.
  2. **New `/map` page:** the whole campus, every building clickable. Clicking a
     building lists its upcoming events (server-side filter `?building=A`, so it works
     without JavaScript).
- **Data:** add nullable `events.building_id` (String(20)), `events.room` (String(60))
  and `events.directions` (String(300)).
  - In the admin form the building is a dropdown filled from `campus.json`; room and
    directions are free text.
  - Keep the old `venue` field: it is still shown, and for old events with no building
    the map is simply hidden.
- Accessibility: the SVG has a `<title>`/`<desc>`, and the building list is also
  available as plain text.
- **Tests:** an unknown `building_id` is rejected by the form; the detail page renders
  with and without a building; `/map?building=A` lists only that building's events.

**Stop. Nuha checks:** the map looks right on desktop and phone, and she edits
`campus.json` with real building names.

---

## Phase 3: Organiser contact and social links

- Add nullable fields to `events`:
  - `organiser_name`, `contact_email`, `contact_phone`
  - `instagram_url`, `facebook_url`, `tiktok_url`, `x_url`, `linkedin_url`, `website_url`
- **Validation (security matters, it is public input):**
  - Email: a valid email format.
  - Phone: digits, spaces, `+`, `-`, `(` and `)` only.
  - Social URLs: must be `https://` and on the matching domain (and its `www.`
    subdomain); `website_url` may be any `https://` URL.
  - Reject `javascript:`, `data:` and any other scheme.
- Render as an "Organiser" card on the event detail page, using small inline SVG icons
  drawn by us (no icon CDNs, no brand logo files). All links get
  `rel="noopener noreferrer nofollow"` and `target="_blank"`. Show the email as a
  `mailto:` link and the phone as a `tel:` link.
- **Tests:** a bad scheme is rejected; a wrong domain is rejected; the rel attributes are
  present.

**Stop. Nuha checks** the card on an event.

---

## Phase 4: Share button and link previews

- **Share button** on the event detail page and the event cards:
  - Use the Web Share API (`navigator.share`) when available.
  - Otherwise open a small menu with "Copy link" (Clipboard API, with a visible
    "Copied" message), WhatsApp (`https://wa.me/?text=`), Telegram and email (`mailto:`).
  - Without JavaScript, the share area simply shows the event link.
- **Link previews** (WhatsApp, Telegram, Instagram DMs and so on):
  - Add Open Graph and Twitter card meta tags on the event detail page: `og:title`,
    `og:description` (first 160 characters), `og:url`, `og:type=website`, `og:image`.
  - New route `/events/<id>/poster`: it redirects (302) to a freshly presigned S3 URL,
    so `og:image` is a stable link even though presigned URLs expire after 5 minutes. It
    uses the existing storage module; locally it serves the file.
  - Build absolute URLs from the request (ProxyFix is already set up). Add no new
    setting.
- The existing "Add to calendar (.ics)" button sits next to Share.
- **Tests:** the meta tags are present with correct content; `/events/<id>/poster`
  returns 302 (S3) or 200 (local) and 404 when there is no poster.

**Stop. Nuha checks:** she shares a local event link to herself on WhatsApp Web and sees
the preview. Note that the preview only works on a public URL, so the full check happens
on AWS after shipping.

---

## Phase 5: "Interested" (like) button

- New table `event_likes`: `id`, `event_id` (foreign key), `user_id` (foreign key),
  `created_at`, with **UNIQUE (event_id, user_id)**.
- `POST /events/<id>/like` toggles the like. It requires login and the CSRF token.
  - A second like from the same user can't create a duplicate row, because the unique
    constraint catches it (handle `IntegrityError` and treat it as already liked).
  - The route returns JSON for fetch requests and redirects back for normal form posts,
    so it works without JavaScript.
- Show a heart button with the count on the event detail page and event cards; logged-out
  users see the count and a "log in to like" link.
- Add a "Most popular" sort option on the events list (by like count) and a likes column
  on the admin dashboard.
- **Tests:** like, unlike, double-like gives one row, login and CSRF are required, and
  the counts are correct.

**Stop. Nuha checks** likes in two browsers (two different student accounts).

---

## Phase 6 (only if Nuha says "go"): Waitlist

- When an event is full, students can join a waitlist. When someone cancels, the first
  person on the waitlist is promoted **inside the same transaction** that frees the seat,
  using the same conditional `UPDATE` and row lock as registration.
- It reuses `service.py` patterns. Add tests that prove capacity is never exceeded with a
  waitlist, including a concurrent cancel and join.
- A promoted student gets their ticket job sent after the commit, the same as normal
  registration.
- Skip this phase entirely unless Nuha asks for it.

---

## Phase 7: Open-source readiness

- `LICENSE` (MIT, copyright "Nuha Nizar and Jaimelynn Wong"), `CONTRIBUTING.md` (how to
  run, test, and the "additive migrations only" rule), `SECURITY.md` (how to report a
  problem privately), `CODE_OF_CONDUCT.md` (Contributor Covenant), and issue and pull
  request templates.
- **Secrets and privacy scan of the whole Git history:** run `pip install detect-secrets`
  and `detect-secrets scan`, plus a search of the full history (`git log -p`) for
  - a 12-digit AWS account ID
  - `AKIA` / `ASIA` access-key patterns
  - `.pem` files and passwords
  - real email addresses other than the authors'.
  Report findings to Nuha. **Do not rewrite Git history yourself**; if something is
  found, stop and explain the options.
- Make "Sunway" sample data only:
  - The campus name comes from `campus.json`.
  - The demo seed data uses generic names.
  - The README explains how to set up your own campus.
- README updates:
  - a features list with new screenshots (map, organiser card, share, likes)
  - the "Shipping a new version" and CI sections
  - the credits line.
- Make sure `.env.example` lists every setting, including the new optional
  `CAMPUS_CONFIG`.

**Stop. Nuha reviews** the README and the scan report before making the repo public. Jme
must also agree before the repo is made public, because her CloudFormation templates are
in it.

---

## Phase 8: Final checks

1. `python -m pytest`: all tests pass, and the CI run is green.
2. Local run-through:
   - seed the demo data
   - check the map, organiser card, share, likes and calendar on desktop and mobile
     widths
   - create an event with a building and social links
   - like it, share it, register for it.
3. `python scripts/concurrency_experiment.py --mode safe` still shows zero overbooking.
4. Write a short message for Nuha to send Jme:
   "New version ready on main. In a Learner Lab session, run `scripts/ship.sh`. It
   uploads the release, refreshes the servers and runs the database update by itself.
   Send me the /health output at the end."
5. List anything that needs Nuha's eyes: real building names, screenshots, and making
   the repo public.
