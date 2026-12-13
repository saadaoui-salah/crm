<p align="center">
  <img src="frontend/public/leadora-mark-green.png" alt="Leadora logo" width="96" />
</p>

<h1 align="center">Leadora</h1>

<p align="center"><strong>Find Leads. Manage Prospects. Grow Your Business.</strong></p>

<p align="center">
  Leadora is an open-source lead generation CRM that helps businesses discover
  prospects, organize leads, and automate email outreach from one platform.
</p>

<p align="center">
  <a href="https://github.com/saadaoui-salah/leadora/actions/workflows/backend.yml"><img src="https://github.com/saadaoui-salah/leadora/actions/workflows/backend.yml/badge.svg" alt="Backend CI" /></a>
  <a href="https://github.com/saadaoui-salah/leadora/actions/workflows/frontend.yml"><img src="https://github.com/saadaoui-salah/leadora/actions/workflows/frontend.yml/badge.svg" alt="Frontend CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-yellow.svg" alt="License: MIT" /></a>
  <a href="backend/requirements.txt"><img src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+" /></a>
  <a href="frontend/package.json"><img src="https://img.shields.io/badge/node-22-339933?logo=nodedotjs&logoColor=white" alt="Node 22" /></a>
</p>

<p align="center">
  <a href="#installation">Installation</a> ·
  <a href="docs/GETTING_STARTED.md">Documentation</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

---

## Product preview

<p align="center">
  <img src="docs/assets/screenshots/app-tour.gif" alt="Leadora app tour: pipeline, scrapers, emails, insert leads, signatures and email templates" width="100%" />
</p>

The email signature card itself can be previewed from the repository:
open [`frontend/public/signature-card.html`](frontend/public/signature-card.html).

---

## Why Leadora?

Prospecting for clients usually means a spreadsheet of businesses, a separate
scraper, and a mail client where you lose track of who was contacted. Leadora
puts the whole funnel in one self-hosted app:

- **Collect** prospects from scraper output into a filterable lead pool.
- **Organize** them on a sales pipeline whose stages you control.
- **Reach out** with templated email campaigns, tracked opens and a branded signature.
- **Qualify** leads by category, contact details and email presence before you send.

**Who it is for:** freelancers, web development agencies, digital marketing
agencies, lead generation professionals and small businesses that want their
prospecting data on their own machine instead of another SaaS subscription.

---

## Features

Everything listed under *Available today* is implemented in this repository.

### Available today

#### Lead management
- Contact fields (`contact_name`, `job_title`, `email`, `phone`, `linkedin_url`,
  `contact_type`) and business fields (`business_name`, `company_name`,
  `website`, `business_category`, `description`, `company_size`,
  `business_address`, `city`, `state_region`, `country`, `postal_code`).
- Server-side paginated lead pool (`GET /api/leads/pool/`) with `category`,
  `has_email`, `has_website`, `has_phone` and free-text `search` filters.
- Distinct category list, bulk move into any stage, full CRUD.
- CSV import as a background job (progress polling, per-row error report)
  and CSV export honoring the active filters.
- Per-lead email state: sent, seen, open count, last template, last error.

#### Kanban pipelines
- Stages are database records, not hard-coded columns: create, rename,
  recolor, reorder and delete from the UI.
- Drag and drop between columns (dnd-kit), with per-column pagination.
- Seven stages are seeded on migrate; a stage holding leads cannot be deleted.

#### Google Maps lead collection
- The **Google Maps** Scrapy spider ships inside this repository at
  `backend/scrapers/google_maps/`. Run it directly with
  `python backend/scrapers/google_maps/run.py --query "coffee shops" --location "Austin, TX"`;
  results are written as JSON under `backend/output/google_maps/`.
- The Scrapers page can launch it too, with argument specs (`query`, `location`,
  `max_places`, `max_pages`, image download, contact enrichment), run history,
  status (`running` / `finished` / `failed` / `stopped`), stop control and log tails.
- Additional scraper scripts can still be executed from `SCRAPERS_DIR` as subprocesses.

#### Email outreach automation
- Reusable templates with `[Company Name]`, `[First Name]`, `[Website]`,
  `[Email]`, `[Phone]`, `[Business Category]` and `[Address]` placeholders.
- Bulk send from a selection or the whole pool, with eligibility checks
  (missing/invalid/duplicate addresses, already sent, already seen) and
  dry-run previews.
- Configurable delay between sends (0–3600 s) with a background job and
  progress polling (`sent` / `failed` / `total` / `errors`).
- Open tracking through a per-lead pixel (`email_seen`, `email_open_count`),
  with status badges on the pipeline.

#### Email signatures
- Dark, responsive HTML signature card with an animated portrait.
- Settings API for name, role, company and email, an HTML preview endpoint,
  and portrait/logo uploads from the Signatures page.

#### Integrations
- **Gmail API** via OAuth2 (default send mode) or **SMTP** for any provider.
- External scraper directory (Google Maps spider, your own scripts).
- Strict asset whitelist for signature images; tracking pixel endpoint.

### Planned

Ideas that are not implemented yet are tracked in the [Roadmap](#roadmap).

---

## Technology stack

| Layer | Technology |
|-------|------------|
| Frontend | React 19, Vite 8, TypeScript 7, Tailwind CSS 4, shadcn-style components (Radix UI), react-router-dom 7, dnd-kit, lucide-react, sonner |
| Backend | Django 6.0.6, Django REST Framework 3.17.1, django-cors-headers 4.9.0, Pillow |
| Database | SQLite (`backend/db.sqlite3`, 20 s busy timeout) |
| Email | Gmail API (OAuth2) or SMTP; open-tracking pixel |
| Infrastructure | Docker Compose, GitHub Actions (backend + frontend CI) |
| Branding | Plus Jakarta Sans, Leadora palette (`#0B2F24`, `#16A34A`, `#A7F3D0`, `#F8FAF7`) |

---

## Installation

### Prerequisites

| Route | Requirements |
|-------|--------------|
| Docker (recommended) | Docker with the Compose plugin (Docker Desktop on Windows/macOS) |
| Manual | Python 3.12+, Node.js 20.19+ or 22+, pip and npm |

### 1. Clone the repository

```bash
git clone https://github.com/saadaoui-salah/leadora.git
cd leadora
```

### 2. Environment configuration (optional)

Leadora runs with zero configuration locally. Docker Compose reads an optional
`.env` file next to `docker-compose.yml`:

```bash
# .env (never commit this file)
EMAIL_TRACKING_BASE_URL=      # public URL for real open tracking
GMAIL_SEND_TOKEN_PATH=       # path to the gmail.send OAuth token
SCRAPERS_DIR=                # path to your scrapers checkout
```

See [Configuration](#configuration) for every variable.

### 3. Run with Docker (recommended)

```bash
docker compose up --build
```

The backend container runs migrations on boot and serves Django on port 8000;
the frontend container serves Vite on port 5173. The SQLite database is
persisted on the host at `backend/db.sqlite3`, and `node_modules` stays in a
named volume.

On older Docker installs use `docker-compose` instead of `docker compose`.

### 4. Or run manually

```bash
# Terminal A - backend
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000 --noreload

# Terminal B - frontend
cd frontend
npm install
npm run dev -- --port 5173
```

### 5. Access the application

| Service | URL |
|---------|-----|
| Web app | <http://localhost:5173> |
| REST API | <http://localhost:8000/api> |
| Django admin | <http://localhost:8000/admin> |

### Verify the install

```bash
cd backend && python manage.py test     # 96 tests
cd frontend && npm run build            # tsc -b && vite build
```

More detail: [Getting Started](docs/GETTING_STARTED.md) ·
[Installation](docs/INSTALLATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md).

---

## Configuration

No `.env.example` is committed. The backend reads these variables from the
environment when the process starts; the frontend reads `VITE_*` variables at
build time.

<details>
<summary><strong>Environment variables</strong></summary>

| Variable | Default | Purpose |
|----------|---------|---------|
| `EMAIL_SEND_MODE` | `gmail-api` | `gmail-api` (OAuth token) or `smtp` |
| `EMAIL_HOST` | — | SMTP hostname (mode `smtp`) |
| `EMAIL_PORT` | `587` | SMTP port |
| `EMAIL_USERNAME` | — | SMTP login / From address |
| `EMAIL_PASSWORD` | — | SMTP password or app password |
| `EMAIL_USE_TLS` | `true` | STARTTLS on the SMTP connection |
| `EMAIL_TIMEOUT` | `30` | SMTP socket timeout (seconds) |
| `EMAIL_TRACKING_BASE_URL` | `http://127.0.0.1:8000` | Base URL embedded in tracking pixels and signature images; must be publicly reachable for real open tracking |
| `GMAIL_SEND_TOKEN_PATH` | path in the scrapers directory | OAuth token with the `gmail.send` scope |
| `SCRAPERS_DIR` | `C:\Users\info\coding\sc_projects\scrapers` | Directory the scraper runner executes scripts from |
| `VITE_API_BASE_URL` | `http://localhost:8000/api` | API base URL used by `frontend/src/lib/api.ts` |

Never put OAuth tokens, SMTP passwords or `.env` files in git
(`.gitignore` already excludes them). Full reference:
[docs/CONFIGURATION.md](docs/CONFIGURATION.md) and
[docs/EMAIL_SETUP.md](docs/EMAIL_SETUP.md).

</details>

---

## Architecture

Two processes talk over a JSON REST API; all state lives in SQLite. The
backend is split into three Django apps: `leads` (pipeline), `outreach`
(email) and `scrapers`.

```mermaid
flowchart LR
  subgraph Client
    UI[React 19 SPA<br/>Vite · router · dnd-kit]
  end

  API[Django 6 + DRF<br/>leads · outreach · scrapers]
  DB[(SQLite<br/>db.sqlite3)]

  subgraph Automation
    Runner[Scraper runner<br/>subprocess + logs]
    MailJobs[Bulk email jobs<br/>delay + progress]
    ImportJobs[CSV import jobs<br/>rows + progress]
  end

  InRepo[In-repo scrapers<br/>scrapers/google_maps]
  Ext[Optional external scripts<br/>SCRAPERS_DIR]
  Gmail[Gmail API<br/>OAuth2]
  SMTP[SMTP server]
  Pixel[Tracking pixel<br/>/api/email-tracking/token.gif]
  Assets[Signature assets<br/>/api/email-signature/*]

  UI -->|fetch JSON| API
  API --> DB
  API --> Runner
  Runner --> InRepo
  Runner --> Ext
  API --> ImportJobs
  ImportJobs --> DB
  API --> MailJobs
  MailJobs --> Gmail
  MailJobs --> SMTP
  Gmail --> Pixel
  SMTP --> Pixel
  Pixel -->|marks lead seen| DB
  API --> Assets
```

Request flow: `leads/urls.py`, `outreach/urls.py` and `scrapers/urls.py`
route each endpoint to its view module (`views_leads.py`, `views_stages.py`,
`views_csv.py`, `outreach/views.py`, `views_signature.py`,
`scrapers/views_scrapers.py`) → serializer validation → ORM → JSON. Bulk
email sends, CSV imports and scraper processes run in background threads
(jobs polled by the frontend) so the API stays responsive.

<details>
<summary><strong>Repository layout</strong></summary>

```
leadora/
├── backend/
│   ├── config/                  # settings.py, urls.py
│   ├── leads/                   # pipeline core: Lead, Stage, serializers,
│   │                            # views_leads.py, views_stages.py
│   ├── outreach/                # email: templates, campaigns, send jobs,
│   │                            # signature card + assets
│   └── scrapers/                # scraper runner + registry,
│                                # google_maps/ Scrapy package
├── frontend/
│   ├── public/                  # Leadora logo assets
│   └── src/
│       ├── pages/               # Pipeline, Scrapers, Emails, Insert Leads,
│       │                        # Signatures, Templates
│       ├── components/          # kanban, dialogs, filters, scraper & email UI
│       ├── layouts/AppLayout.tsx
│       └── lib/                 # api.ts, types.ts, kanban.ts, constants.ts
├── docs/                        # full documentation
├── .github/                     # CI workflows, issue & PR templates
├── docker-compose.yml
└── README.md
```

</details>

---

## Roadmap

Implemented:

- [x] Dynamic kanban stages with create / rename / recolor / reorder / guarded delete
- [x] Lead pool with category, has-email / has-website / has-phone and search filters
- [x] Bulk move leads between pipeline stages
- [x] Email templates, dry-run preview and eligible-recipient checks
- [x] Bulk email jobs with configurable delay and progress polling
- [x] Open tracking pixel and per-lead email status
- [x] Signature settings, HTML preview and portrait/logo uploads
- [x] Scraper runner with run history, stop control and log tails
- [x] CSV import and export for leads (background import jobs with progress)
- [x] Docker Compose setup and GitHub Actions CI

Planned / ideas:

- [ ] Authentication and multi-user accounts
- [ ] PostgreSQL support in addition to SQLite
- [ ] Scheduled campaigns and multi-step follow-up sequences
- [ ] More scraper integrations (LinkedIn, business directories)
- [ ] Automation rules per pipeline stage
- [ ] Application screenshots and a demo video

Planned items are ideas, not commitments; open an issue if you need one sooner.

---

## Contributing

Contributions are welcome: bug fixes, new scraper integrations, UI polish or
documentation improvements. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
complete guide.

### Development setup

1. Follow the [installation](#installation) steps.
2. Confirm the baseline is green:

   ```bash
   cd backend && python manage.py test
   cd frontend && npm run build
   ```

### Branch conventions

Branch from `main` with a descriptive name: `fix/pixel-race`,
`feat/stage-reorder`, `docs/api-endpoints`.

### Pull request process

1. Keep one concern per PR and add tests for behavior you change.
2. Run the backend suite and the frontend build.
3. Open the PR against `main` using the
   [PR template](.github/PULL_REQUEST_TEMPLATE.md).
4. A maintainer reviews and merges when the checklist is green.

### Bug reports and feature requests

- [Bug report](.github/ISSUE_TEMPLATE/bug_report.md)
- [Feature request](.github/ISSUE_TEMPLATE/feature_request.md)
- [New scraper](.github/ISSUE_TEMPLATE/new_scraper.md)

Before opening an issue, check [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
and the [FAQ](docs/FAQ.md). Security issues go through
[SECURITY.md](SECURITY.md), never a public issue.

### Future scraper integrations

Scrapers live outside this repository and are executed by the runner. To add
one, follow [docs/SCRAPER_DEVELOPMENT.md](docs/SCRAPER_DEVELOPMENT.md) and open
the new-scraper issue template with a sample run.

---

## License and community

Released under the [MIT License](LICENSE) © 2026 Salah Saadaoui.

- **Issues:** <https://github.com/saadaoui-salah/leadora/issues>
- **Discussions:** <https://github.com/saadaoui-salah/leadora/discussions>
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **Support:** [SUPPORT.md](SUPPORT.md)
- **Code of conduct:** [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

If Leadora saves you time, consider starring the repository.

---

<p align="center">
  <sub>Built with Django, React and SQLite. Documentation in <a href="docs/ARCHITECTURE.md">docs/</a>.</sub>
</p>
