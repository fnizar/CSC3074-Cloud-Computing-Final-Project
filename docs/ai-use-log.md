# AI use log

The brief allows AI tools if their use is disclosed. This log feeds the AI disclosure
sections of the group report and the individual reports.

| Date | Tool | What it was used for | What I checked or changed |
|---|---|---|---|
| 2026-12-04 | Claude (Anthropic) | Drafted the Week 11 architecture document and diagrams from the team plan | Team to review every section and fill in missing details |
| 2026-12-04 | Claude (Anthropic) | Guided local setup; wrote the Flask skeleton, health check, database models and migration, sign up/log in, events, capacity-safe registration, tests and the concurrency experiment script | Ran the tests (20 passed), tried every page in the browser, checked the database contents |
| 2026-12-04 | Claude (Anthropic) | Phase A of the polish spec: wrote the design system stylesheet (`site.css`) with a WCAG-checked colour palette, removed Pico CSS and moved every template onto the new classes | Ran the tests (40 passed), checked each page in the browser as admin and student |
| 2026-12-05 | Claude (Anthropic) | Phases B–H of the polish spec (worked overnight on its own while I slept): responsive header and mobile menu; redesigned every page; search/filter, time labels, past events, add-to-calendar (.ics), admin dashboard and QR check-in; 44 new tests (84 total); Locust load-test script with seed/clean commands; README updates. It checked pages in the browser as admin and as a load-test student and ran a 60 s / 20-user Locust test (0 failures) | To do: review the commits, try every page myself as admin and student, take the screenshots, run the concurrency experiment and the AWS load test |
| 2026-12-05 | Claude (Anthropic) | Audited Nuha's part against the Overview doc and rubric; added `seed-demo` / `clean-demo` demo data with generated posters | Nuha to run seed-demo and check every page |
| 2026-12-05 | Claude (Anthropic) | Rewrote the README with screenshots taken from the running app, a banner, an architecture diagram and the concurrency chart; made demo posters 16:9 | Nuha to review the README preview before it is pushed |
| 2026-12-05 | Claude (Anthropic) | Reviewed the Final Architecture Proposal against the brief and rubric; added TLS with certificate checks for the RDS connection; applied the proposal fixes and redrew Figure 1 with AWS icons | Nuha and Jaime to review the proposal before submitting |
| 2026-12-06 | Claude (Anthropic) | Revised the Final Architecture Proposal to the lecturer's clarifications: itemized cost estimate within US$0–10 using the measured session cost, IAM role added to Figure 1, Risks section removed, AI disclosure restored | Nuha and Jaime to check the cost figures and swap in the new Figure 1 |
| 2026-12-06 | Claude (Anthropic) | Wrote docs/claude-code-spec-v2.md (campus map, organiser contact, share, likes, open-source prep, one-command shipping) and pointed CLAUDE.md at it | Nuha to review the spec before running Claude Code |
