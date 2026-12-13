# Installation

Two supported ways to run Leadora CRM: **Docker Compose** (primary) and a
**manual** local setup. Both give you the same two processes: the Django API
on `:8000` and the Vite dev server on `:5173`.

## Prerequisites

### Docker route

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) 4.x
  with the Compose plugin (`docker compose version` must work).
- Git.

### Manual route

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.12+ (developed on 3.14) | `python --version` |
| pip | bundled with Python | `pip --version` |
| Node.js | 20.19+ or 22+ (Vite 8 requirement) | `node --version` |
| npm | 10+ | `npm --version` |
| Git | any recent | `git --version` |

Python packages required by the backend (there is a `requirements.txt` in
`backend/`):

| Package | Purpose |
|---------|---------|
| `django` (6.0.6) | web framework, ORM, migrations |
| `djangorestframework` (3.17) | REST API, serializers |
| `django-cors-headers` (4.9) | CORS for the Vite origin |
| `google-api-python-client` | Gmail API client for sending |
| `google-auth`, `google-auth-oauthlib` | OAuth2 token load/refresh |

## Docker installation (primary)

```bash
git clone https://github.com/saadaoui-salah/crm.git
cd crm
docker compose up
```

- `backend` service → <http://localhost:8000> (Django, `/api/` routes)
- `frontend` service → <http://localhost:5173> (Vite, hot reload)

Source directories are volume-mounted, so code changes reflect live. If the
compose file does not run migrations on startup, apply them once:

```bash
docker compose exec backend python manage.py migrate
```

Continue at [GETTING_STARTED.md](GETTING_STARTED.md#verify-it-works).

## Manual installation (alternative)

### 1. Clone

```bash
git clone https://github.com/saadaoui-salah/crm.git
cd crm
```

### 2. Backend

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
cd backend
pip install -r requirements.txt      # or: pip install django djangorestframework \
                                    #        django-cors-headers google-api-python-client \
                                    #        google-auth google-auth-oauthlib
python manage.py migrate
```

`migrate` creates `backend/db.sqlite3` and seeds the seven default stages
plus one example email template (see
[DATABASE.md](DATABASE.md#migrations)).

### 3. Backend server

```bash
python manage.py runserver 127.0.0.1:8000 --noreload
```

Keep it bound to `127.0.0.1` — the app has **no authentication**
(see [SECURITY.md](../SECURITY.md)). `--noreload` avoids the autoreloader
re-opening SQLite and duplicating background threads.

### 4. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev -- --port 5173
```

The API base URL defaults to `http://localhost:8000/api`; override it with a
`VITE_API_BASE_URL` variable in `frontend/.env.local` if your backend runs
elsewhere.

## Verify the installation

```bash
# Backend test suite (43+ tests)
cd backend && python manage.py test

# API smoke test
curl http://localhost:8000/api/leads/
curl http://localhost:8000/api/stages/

# Frontend type-check + production build
cd frontend && npm run build         # tsc -b && vite build
cd frontend && npm run lint          # oxlint
```

Then open <http://localhost:5173> — the sidebar should show Pipeline,
Scrapers, Emails, Insert Leads, Signatures and Email Templates.

## Updating

```bash
git pull
# Docker:
docker compose up --build
# Manual:
cd backend && python manage.py migrate
cd frontend && npm install && npm run build
```

Always run `migrate` after pulling — schema changes ship as migrations
(current head: `0005_stage_and_lead_restructure`).

## Uninstall

Remove the clone; delete `.venv/` and `frontend/node_modules/` if created.
The only state is `backend/db.sqlite3` (git-ignored) — back it up first if
you want to keep your leads.

See also: [GETTING_STARTED.md](GETTING_STARTED.md) · [CONFIGURATION.md](CONFIGURATION.md) · [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
