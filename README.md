# Leadora CRM

A self-hosted CRM for a web-development agency: track leads through a dynamic
pipeline, run lead scrapers, and send templated email campaigns with open
tracking and a branded signature.

Built as a local-first tool — no authentication, no cloud services required
beyond the Gmail API for sending.

## Features

- **Dynamic pipeline kanban** — stages are database records (`Stage` model),
  not hard-coded columns. Create, rename, recolor, reorder and delete stages
  from the UI; drag leads between columns with dnd-kit. Seven stages are
  seeded on migrate: New Inquiry, Contacted, Qualified, Proposal Sent,
  Negotiation, Won, Lost.
- **Lead pool with filters** — server-side paginated pool of scraped leads
  with `category`, `has_email`, `has_website`, `has_phone` and free-text
  `search` filters; bulk-move selected leads into any pipeline stage.
- **Scraper runner** — discover and execute Python scraper scripts from an
  external scrapers directory as subprocesses, with argument specs, run
  history, status (`running` / `finished` / `failed` / `stopped`), stop
  control and log tails.
- **Email campaigns** — reusable templates with placeholder rendering
  (`[Company Name]`, `[First Name]`, …), dry-run previews, eligibility
  checks (no/invalid/duplicate/already-sent addresses), configurable delay
  between sends with background job progress, and per-lead delivery status.
- **Open tracking** — a 1×1 tracking pixel embedded in every sent message
  records opens (`email_seen`, `email_open_count`) on the lead record.
- **Email signatures** — a dark HTML-table signature card with an animated
  portrait, served from a strict asset whitelist, plus a settings API to
  edit name/role/company/email and upload portrait/logo images.

## Tech stack

| Layer     | Technology |
|-----------|------------|
| Backend   | ![Django](https://img.shields.io/badge/Django-6.0.6-092E20) ![DRF](https://img.shields.io/badge/Django%20REST%20Framework-3.17.1-brightgreen) ![corsheaders](https://img.shields.io/badge/corsheaders-4.9.0-blue) |
| Database  | ![SQLite](https://img.shields.io/badge/SQLite-db.sqlite3-003B57) |
| Frontend  | ![React](https://img.shields.io/badge/React-19-61DAFB) ![Vite](https://img.shields.io/badge/Vite-8-646CFF) ![TypeScript](https://img.shields.io/badge/TypeScript-7.0-3178C6) ![Tailwind CSS 4](https://img.shields.io/badge/Tailwind%20CSS-4-38BDF8) |
| UI libs   | ![dnd-kit](https://img.shields.io/badge/dnd-kit-6.FF47A1) ![radix-ui](https://img.shields.io/badge/radix--ui-1.8-8B5CF6) ![lucide](https://img.shields.io/badge/lucide-react-icons-1.90-F59E0B) |
| Routing   | ![react-router-dom](https://img.shields.io/badge/react--router--dom-7-CA4245) |
| Email     | ![Gmail API](https://img.shields.io/badge/Gmail%20API-OAuth2-EA4335) |
| License   | ![MIT](https://img.shields.io/badge/License-MIT-yellow) |

## Quickstart

### Docker (recommended)

Prerequisite: **Docker** with the Compose plugin (Docker Desktop on Windows/macOS).

```bash
git clone https://github.com/saadaoui-salah/leadora.git
cd leadora
docker compose up --build
```

Open <http://localhost:5173>. The API is served at <http://localhost:8000/api>.

What the compose stack does:

- **backend** installs `backend/requirements.txt`, runs migrations on boot, then
  serves Django on port 8000. The source tree is bind-mounted for live editing
  and the SQLite database is persisted at `backend/db.sqlite3` on the host.
- **frontend** installs npm dependencies and serves Vite on port 5173, with
  `node_modules` kept in a named volume so the host bind mount doesn't hide it.

Stop with `Ctrl+C`, or `docker compose down`. On older Docker installs use
`docker-compose` instead of `docker compose`.

Optional `.env` file next to `docker-compose.yml` for the Gmail/tracking
passthrough variables:

```bash
EMAIL_TRACKING_BASE_URL=      # public URL for real open-tracking
GMAIL_SEND_TOKEN_PATH=       # path to the gmail.send OAuth token
```

### Manual installation

Prerequisites: **Python 3.12+**, **Node.js 20.19+ or 22+**, pip and npm.

```bash
# 1. Backend (terminal A)
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000 --noreload

# 2. Frontend (terminal B)
cd frontend
npm install
npm run dev -- --port 5173
```

### Tests and production build

```bash
cd backend && python manage.py test     # 96 tests
cd frontend && npm run build            # tsc -b && vite build
```

Email sending needs Gmail OAuth tokens (or SMTP credentials) — see
[docs/EMAIL_SETUP.md](docs/EMAIL_SETUP.md). Everything else works out of the box.

## Project structure

```
crm/
├── backend/
│   ├── manage.py
│   ├── db.sqlite3              # git-ignored
│   ├── config/                 # Django project (settings.py, urls.py)
│   └── leads/                  # the only app
│       ├── models.py           # Stage, Lead, EmailTemplate, ScraperRun, EmailSignature
│       ├── serializers.py      # DRF serializers + validation
│       ├── urls.py             # /api/ routes
│       ├── views.py            # email templates, bulk send, tracking pixel, signature assets
│       ├── views_leads.py      # lead CRUD, pool, categories, bulk-move, reorder
│       ├── views_stages.py     # stage CRUD + reorder
│       ├── views_scrapers.py   # scraper registry, run/stop endpoints
│       ├── views_signature.py  # signature settings, preview, uploads
│       ├── scraper_registry.py # registered scraper scripts + argument specs
│       ├── scraper_runner.py   # subprocess lifecycle, logs, status
│       ├── send_jobs.py        # background bulk-email jobs with delay
│       ├── email_campaigns.py  # template rendering + Gmail/SMTP sending
│       ├── signature.py        # signature card rendering
│       └── migrations/         # 0001–0006 (0005 = v2 stage/lead restructure)
├── frontend/
│   ├── src/
│   │   ├── pages/              # Pipeline, Scrapers, Emails, Insert Leads, Signatures, Templates
│   │   ├── components/         # kanban, dialogs, filters, email UI
│   │   ├── layouts/AppLayout.tsx  # sidebar shell
│   │   └── lib/                # api.ts (fetch client), types.ts, kanban helpers
│   └── package.json
├── docs/                       # full documentation
├── .github/                    # issue & PR templates
├── CONTRIBUTING.md
├── CHANGELOG.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
├── SUPPORT.md
└── LICENSE
```

## Documentation

| Document | Contents |
|----------|----------|
| [Getting Started](docs/GETTING_STARTED.md) | First run and first leads |
| [Installation](docs/INSTALLATION.md) | Prerequisites, step-by-step setup |
| [Configuration](docs/CONFIGURATION.md) | Every environment variable |
| [Architecture](docs/ARCHITECTURE.md) | Backend/frontend breakdown and request flow |
| [Database](docs/DATABASE.md) | Models, field tables, migration history |
| [API](docs/API.md) | Full endpoint reference |
| [Email Setup](docs/EMAIL_SETUP.md) | Gmail OAuth, tracking URL, templates, limits |
| [Scrapers](docs/SCRAPERS.md) | How the scraper runner works |
| [Scraper Development](docs/SCRAPER_DEVELOPMENT.md) | Writing and registering a new scraper |
| [Lead Management](docs/LEAD_MANAGEMENT.md) | Pipeline, pool, bulk operations |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Known issues and fixes |
| [FAQ](docs/FAQ.md) | Common questions |

## License

[MIT](LICENSE) © 2026 Salah Saadaoui

See also: [CONTRIBUTING](CONTRIBUTING.md) · [Security](SECURITY.md) · [Support](SUPPORT.md)
