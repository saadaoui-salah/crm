# Getting Started

Leadora CRM is a local-first lead pipeline for a web-development agency: a
Django API plus a React UI, talking to each other over
`http://localhost:8000/api`. You can be looking at the pipeline within a
minute or two.

## Prerequisites

| Route | You need |
|-------|----------|
| **Docker (recommended)** | [Docker Desktop](https://www.docker.com/products/docker-desktop/) with the Compose plugin |
| **Manual** | Python 3.12+ (tested on 3.14), Node.js 20.19+ or 22+, npm |

Email sending additionally needs Gmail OAuth tokens — that is configured
later in [EMAIL_SETUP.md](EMAIL_SETUP.md); everything else works with no
configuration.

## Quickstart with Docker (primary)

```bash
git clone https://github.com/saadaoui-salah/crm.git
cd crm
docker compose up
```

Compose starts two services:

| Service | Port | What it is |
|---------|------|------------|
| `backend` | <http://localhost:8000> | Django dev server serving `/api/` |
| `frontend` | <http://localhost:5173> | Vite dev server with hot reload |

Both services are mounted as volumes, so edits to `backend/` or `frontend/`
source are picked up live (the backend runs with `--noreload` inside the
container; restart the service after adding new Python files).

First-run notes:

- The SQLite database is created on first start; if your compose file does
  not run migrations automatically, apply them once with:

  ```bash
  docker compose exec backend python manage.py migrate
  ```

  (Migration `0005` seeds the seven default pipeline stages.)
- The frontend proxies API calls to `http://localhost:8000/api` by default;
  if you run the containers on different host ports, set `VITE_API_BASE_URL`
  accordingly (see [CONFIGURATION.md](CONFIGURATION.md)).

Open **<http://localhost:5173>** — you land on the Pipeline page.

Stop everything with `Ctrl+C`, or run `docker compose down` to remove the
containers.

## Manual installation (alternative)

```bash
git clone https://github.com/saadaoui-salah/crm.git
cd crm

# Backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
cd backend
pip install -r requirements.txt     # django, djangorestframework, django-cors-headers,
                                    # google-api-python-client, google-auth[-oauthlib]
python manage.py migrate
python manage.py runserver 127.0.0.1:8000 --noreload

# Frontend — in a second terminal
cd frontend
npm install
npm run dev -- --port 5173
```

`--noreload` is deliberate: the autoreloader can double-open the SQLite
file and the scraper-runner threads; restart the server after code changes.

## Verify it works

```bash
# 1. Backend tests (43+ tests)
cd backend && python manage.py test

# 2. API responds
curl http://localhost:8000/api/leads/
curl http://localhost:8000/api/stages/

# 3. Frontend production build
cd frontend && npm run build        # tsc -b && vite build
```

Then open <http://localhost:5173> and check that:

- the **Pipeline** page shows the seeded stages (New Inquiry → Lost) —
  the DB may already contain ~15,000 imported leads;
- creating, renaming and dragging a lead between columns persists after a
  page reload;
- **Email Templates** lists the seeded template.

If anything fails, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Next steps

- [CONFIGURATION.md](CONFIGURATION.md) — every environment variable
  (API base URL, tracking URL, Gmail token paths, SMTP mode).
- [EMAIL_SETUP.md](EMAIL_SETUP.md) — connect Gmail (or SMTP), templates,
  delays and sending limits.
- [SCRAPERS.md](SCRAPERS.md) — run your first scraper from the
  `/scrapers` page.
- [LEAD_MANAGEMENT.md](LEAD_MANAGEMENT.md) — pipeline, pool and bulk moves.

See also: [INSTALLATION.md](INSTALLATION.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [FAQ.md](FAQ.md)
