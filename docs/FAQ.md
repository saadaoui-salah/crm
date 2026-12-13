# FAQ

**1. What is Leadora CRM?**
A self-hosted lead pipeline for a web-development agency: scrape or import
business leads, move them through customizable pipeline stages on a kanban
board, and run templated email campaigns with open tracking. See the
[README](../README.md).

**2. Do I need an account or login?**
No. There is deliberately **no authentication** — the API on
`127.0.0.1:8000` is open to anything that can reach it. Keep it bound to
localhost; never expose it to a network without a protective proxy. Details
in [SECURITY.md](../SECURITY.md).

**3. How do I run it?**
Docker: `git clone … && cd crm && docker compose up` (backend `:8000`,
frontend `:5173`). Manual: `pip install -r backend/requirements.txt` +
`manage.py migrate` + `runserver`, and `npm install` + `npm run dev` in
`frontend/`. Full steps in [GETTING_STARTED.md](GETTING_STARTED.md).

**4. Can I customize the pipeline stages?**
Yes — stages are database rows. Add/rename/recolor/reorder them from the
Pipeline page or via `/api/stages/`; delete a stage only when it is empty.
Seven defaults are seeded (New Inquiry → Lost). See
[LEAD_MANAGEMENT.md](LEAD_MANAGEMENT.md).

**5. Where did the old lead fields go (rating, budget, notes, source…)?**
The v2 refactor removed `google_maps_url`, `rating`, `reviews_count`,
`project_title`, `project_type`, `budget`, `source`, `priority`, `notes`
and `due_date` to keep leads focused on contact/business data; stage is now
a real relation. Migration `0005` remapped existing data. See
[DATABASE.md](DATABASE.md#the-v2-field-refactor-0005).

**6. How does email sending work — and what do I need to configure?**
Campaigns go through the Gmail API (OAuth token) or SMTP
(`EMAIL_SEND_MODE=smtp`); both share the same templates, delay, background
job and tracking pipeline. You need a token file (outside the repo) and,
for real open tracking, a public `EMAIL_TRACKING_BASE_URL`. Start with a
`dry_run` preview. See [EMAIL_SETUP.md](EMAIL_SETUP.md).

**7. Why isn't the open tracking pixel recording anything?**
Almost always `EMAIL_TRACKING_BASE_URL` still points at
`http://127.0.0.1:8000`, which recipients can't reach. Local test sends to
yourself work; real campaigns need a public URL. See
[TROUBLESHOOTING.md](TROUBLESHOOTING.md).

**8. Where do scraper scripts live?**
The Google Maps spider is inside this repo at
`backend/leads/scrapers/google_maps/`. Additional scripts can sit in an
external directory (default `C:\Users\info\coding\sc_projects\scrapers`);
both are executed as subprocesses by the runner and surface on `/scrapers`
with status and log tails. See [SCRAPERS.md](SCRAPERS.md) and
[SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md).

**9. How do I add a new scraper?**
Write a standalone argparse-based script in the scrapers directory that
prints progress to stdout, writes JSON/CSV output and exits 0 on success;
register it with an `args_spec` in the backend registry — it then appears
automatically on `/scrapers`. Step-by-step:
[SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md).

**10. How many emails can I send?**
Gmail allows 500/day on free accounts, 2,000/day on Workspace; a single
bulk call caps at 500 leads and paces sends with `delay_seconds`
(0–3600, default 5). Recommended cadence for cold outreach is 20–30/hour.
See [EMAIL_SETUP.md](EMAIL_SETUP.md#sending-limits-and-compliance).

**11. Is my data safe?**
The database is a local git-ignored `db.sqlite3` file, tokens live outside
the repository, and error messages are scrubbed of secrets. The trade-off
of a local-first tool is that anyone with machine access has full API
access. See [SECURITY.md](../SECURITY.md).

**12. How do I contribute or report a bug?**
Read [CONTRIBUTING.md](../CONTRIBUTING.md), run the tests and the frontend
build before a PR, and use the issue templates. Bugs and ideas go to
[GitHub Issues](https://github.com/saadaoui-salah/crm/issues); security
issues go privately to salahsaadaoui8@gmail.com. See
[SUPPORT.md](../SUPPORT.md).

See also: [TROUBLESHOOTING.md](TROUBLESHOOTING.md) · [API.md](API.md) · [ARCHITECTURE.md](ARCHITECTURE.md)
