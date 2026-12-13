# Leadora – Project Profile (verified)

> Inspected from the repository at `C:\Users\info\coding\crm` on 2026-12-13,
> branch `main`, commit `f35659f`. Remote: https://github.com/saadaoui-salah/leadora
> Nothing in this file is inferred from the product name or from marketing copy
> alone; every claim below traces to the README, the `docs/` folder or the source.

## 1. Verified product description

Leadora is an **open-source, self-hosted lead generation CRM** built around three
jobs in one application:

1. **Collect** business prospects (scraper runs produce the data; the CRM runs and
   monitors the scraper scripts).
2. **Organize** them in a filterable lead pool and a drag-and-drop kanban pipeline.
3. **Reach out** with templated email campaigns, open tracking and a branded
   signature.

Its own README describes it as "an open-source lead generation CRM that helps
businesses discover prospects, organize leads, and automate email outreach from
one platform." Positioned for freelancers, web-development agencies, digital
marketing agencies, lead-generation professionals and small businesses that want
prospecting data on their own machine instead of another SaaS subscription.

**What it is not:** it is not itself a web scraper. The CRM runs scraper scripts
that live in an external directory, as subprocesses, and shows their status and
log tail. Google Maps scraping lives in the external scrapers project, not in
this repository (`README.md`, `docs/SCRAPERS.md`).

## 2. Implemented features (verified)

### Lead management
- Contact fields: `contact_name`, `job_title`, `email`, `phone`, `contact_type`
  (owner/founder/manager/employee).
- Business fields: `business_name`, `company_name`, `website`,
  `business_category`, `description`, `company_size`, `business_address`,
  `city`, `state_region`, `country`, `postal_code`.
- Lead pool (`GET /api/leads/pool/`) with server-side pagination and filters:
  category, has-email / has-website / has-phone, free-text search.
- Distinct category list, bulk move into a stage, full CRUD.
- Per-lead email state: sent, seen, open count, last template, last error.

### Kanban pipeline
- Stages are database rows (`Stage` model), not hard-coded columns: create,
  rename, recolor, reorder and delete from the UI.
- Drag and drop between columns with dnd-kit, optimistic UI, rollback on API
  failure; per-column pagination.
- Seven stages seeded by migration `0005`: New Inquiry, Contacted, Qualified,
  Proposal Sent, Negotiation, Won, Lost.
- A stage that holds leads cannot be deleted (`PROTECT` + API 400).

### Scraper runner
- Registry of scraper definitions (currently the Google Maps entry) rendered as
  run forms on `/scrapers` from each `args_spec`.
- Executes scripts from `SCRAPERS_DIR` as subprocesses; validates arguments;
  one running process per scraper.
- Run history in `ScraperRun` rows: status `running|finished|failed|stopped`,
  exit code, timestamps, rolling log tail; stop control from the UI.
- Google Maps Scrapy spider arguments exposed in the registry: `query`,
  `location`, `max_places`, `max_pages`, `download_images`, `enrich_contacts`.

### Email outreach
- Reusable templates with placeholders `[Company Name]`, `[First Name]`,
  `[Website]`, `[Email]`, `[Phone]`, `[Business Category]`, `[Address]`.
- Bulk send from a selection or the whole pool, with eligibility checks
  (missing/invalid/duplicate addresses, already sent, already seen) and
  dry-run previews (summary + up to 3 rendered previews).
- Configurable delay between sends (0–3600 s), in-memory background job,
  progress polling (`sent` / `failed` / `total` / `errors`).
- Open tracking through a per-lead tracking pixel (`email_seen`,
  `email_open_count`), surfaced as badges on pipeline cards.
- Two transports: Gmail API via OAuth2 (default) or SMTP.

### Email signatures
- Dark responsive HTML signature card with an animated portrait.
- Settings API for name, role, company, email; HTML preview endpoint;
  portrait/logo uploads from the Signatures page; strict asset whitelist.

### Platform
- REST API with Django REST Framework; JSON only.
- React SPA routes: `/pipeline`, `/scrapers`, `/emails`, `/leads`,
  `/signatures`, `/templates`.
- Docker Compose setup; GitHub Actions CI for backend and frontend.
- MIT license, `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SECURITY.md`,
  `SUPPORT.md`, issue and PR templates.

## 3. Planned features (README roadmap – ideas, not commitments)

- [ ] Authentication and multi-user accounts
- [ ] PostgreSQL support in addition to SQLite
- [ ] CSV import and export for leads
- [ ] Scheduled campaigns and multi-step follow-up sequences
- [ ] More scraper integrations (business directories, other sources)
- [ ] Automation rules per pipeline stage
- [ ] Application screenshots and a demo video

Do not present any of these as available. In particular: no CSV import/export
exists in the UI today; campaigns are not scheduled; there is no auth.

## 4. Technology stack (verified from manifests)

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12+, Django 6.0.6, Django REST Framework 3.17.1, django-cors-headers 4.9.0, google-api-python-client 2.198.0, Pillow 12.2.0, gunicorn 26.0.0 |
| Database | SQLite (`backend/db.sqlite3`, 20 s busy timeout) |
| Frontend | React 19.3, Vite 8.4, TypeScript ~7.0, Tailwind CSS 4.3, Radix UI, shadcn-style components, react-router-dom 7.18, dnd-kit, lucide-react, sonner |
| Fonts / brand | Plus Jakarta Sans, Leadora palette `#0B2F24`, `#16A34A`, `#A7F3D0`, `#F8FAF7` |
| Email | Gmail API (OAuth2) or SMTP; per-lead tracking pixel; HTML signature card |
| Infra | Docker Compose, GitHub Actions (backend + frontend CI) |

## 5. Architecture (verified)

Two processes share one SQLite file:

```
React 19 SPA (Vite :5173) --fetch JSON--> Django 6 + DRF (:8000 /api)
                                             |-- SQLite db.sqlite3
                                             |-- background threads
                                                   |-- bulk email jobs (delay + progress)
                                                   |-- scraper subprocess monitor
                                             |-- Gmail API / SMTP
                                             |-- external scraper scripts (SCRAPERS_DIR)
```

Backend app layout (`backend/leads/`): `models.py` (Stage, Lead, EmailTemplate,
EmailSignature, ScraperRun), `serializers.py`, `views*.py`, `email_campaigns.py`
(rendering, validation, Gmail client), `send_jobs.py` (bulk send worker),
`scraper_registry.py`, `scraper_runner.py`, `signature.py`, migrations `0001`–`0006`.

Data model: `Stage 1–N Lead` (FK, `PROTECT`); `EmailTemplate` is standalone;
campaigns are ad-hoc lead selections recorded on the lead
(`email_last_template`), not a Campaign table.

## 6. Installation (verified)

- Docker: `docker compose up --build` (backend :8000, frontend :5173;
  migrations run on boot; SQLite persisted on the host).
- Manual: `pip install -r requirements.txt` + `python manage.py migrate` +
  `runserver 127.0.0.1:8000 --noreload`; `npm install` + `npm run dev -- --port 5173`.
- Verification: `python manage.py test` (backend suite) and `npm run build`.
- No `.env.example` is committed; configuration is via environment variables.

## 7. Target users (as stated in the repo)

- Freelancers and web-development agencies.
- Digital marketing agencies and lead-generation professionals.
- Small businesses that want their prospecting data local.
- Developers and open-source contributors who want to extend scrapers or the UI.

## 8. Limitations and honest caveats

- **No authentication.** Every API view is open; the project explicitly says to
  bind to localhost and never expose it without a protective proxy.
- **SQLite only** today.
- **Windows-flavoured defaults**: the default `SCRAPERS_DIR` and Gmail token path
  are Windows paths; other platforms must set environment variables.
- **Scraper scripts are external.** A fresh clone has no scraper scripts; only the
  runner and the registry ship here.
- **No CSV import/export**; leads enter through the API or the scraper output
  being loaded into the pool.
- **Campaigns are not scheduled** and there are no multi-step sequences; the
  stage pipeline is the follow-up state machine.
- **No screenshots are checked into the repository yet.** The README lists
  planned screenshot filenames only. Do not fabricate them.
- **Open tracking needs a public `EMAIL_TRACKING_BASE_URL`**; the default
  localhost value only works for test sends to yourself.
- **Single-user product**: no teams, roles or permissions.

## 9. Facts safe to repeat in content

- MIT-licensed, self-hosted, local-first, Django + React + SQLite.
- Dynamic kanban stages; filterable lead pool; scraper runner; templated bulk
  email with dry-run and open tracking; signature editor.
- Roadmap items must be labelled as planned.

## 10. Facts that must never be invented

Performance numbers, number of users, stars, testimonials, customer results,
benchmarks, AI features, integrations that do not exist, security guarantees,
"enterprise-ready" claims, or a hosted SaaS offering. None of these are
documented in the repository.
