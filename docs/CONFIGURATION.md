# Configuration

The CRM runs with zero configuration for local use. Everything below is
optional and read at request time (no restart needed for the backend env
vars if you set them before starting the server).

## Environment variables

### Backend (Django process)

| Variable | Default | Purpose |
|----------|---------|---------|
| `EMAIL_TRACKING_BASE_URL` | `http://127.0.0.1:8000` | Public base URL embedded in tracking pixels and signature image links. **Must be a URL the recipient's mail client can reach** for real open tracking; see [EMAIL_SETUP.md](EMAIL_SETUP.md#email-tracking-base-url). |
| `GMAIL_SEND_TOKEN_PATH` | `C:\Users\info\coding\sc_projects\scrapers\gmail_send_token.json` | Path to the OAuth token file with the `gmail.send` scope. Lives **outside** the repo (never commit it). |
| `GMAIL_TOKEN_PATH` | `C:\Users\info\coding\sc_projects\scrapers\gmail_token.json` | Path to the read-only Gmail token file used by tooling outside the send path. Also stored in the scrapers directory. |
| `EMAIL_SEND_MODE` | `gmail` (assumed until set) | `gmail` = Gmail API OAuth sending; `smtp` = SMTP sending. See the comparison in [EMAIL_SETUP.md](EMAIL_SETUP.md#sending-modes-gmail-api-vs-smtp). |
| `EMAIL_HOST` | — | SMTP server hostname (mode `smtp`). |
| `EMAIL_PORT` | `587` (typical) | SMTP port; usually 587 with STARTTLS or 465 with SSL. |
| `EMAIL_USERNAME` | — | SMTP login (often the full email address). |
| `EMAIL_PASSWORD` | — | SMTP password — for Gmail/Outlook use an **app password**, never the account password. |
| `EMAIL_USE_TLS` | `true` (typical) | Enable STARTTLS on the SMTP connection. |
| `SCRAPERS_DIR` | `C:\Users\info\coding\sc_projects\scrapers` | External directory the scraper runner discovers and executes scripts from. |
| `DJANGO_SECRET_KEY` | dev key in `settings.py` | Override before any non-localhost deployment. |
| `DJANGO_DEBUG` | `true` | Set to `false` outside development. |

Notes:

- Variables are read with `os.environ` inside the request path
  (`email_campaigns.py`, the SMTP sender, the scraper runner), so set them
  **before** starting `manage.py runserver`.
- Token files and the SMTP password are secrets: keep them out of git
  (`.gitignore` already blocks `*_token.json`, `.env*`).

### Frontend (Vite build/dev process)

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_BASE_URL` | `http://localhost:8000/api` | Base URL for every API call made by `src/lib/api.ts`. Set in `frontend/.env.local`, e.g. `VITE_API_BASE_URL=http://127.0.0.1:8000/api`. |

Vite inlines `VITE_*` variables at build time — never put secrets in them;
they ship to the browser.

## Django settings (`backend/config/settings.py`)

Fixed values worth knowing (not env-driven today):

| Setting | Value | Meaning |
|---------|-------|---------|
| `DATABASES` | SQLite `backend/db.sqlite3`, `timeout: 20` | 20s busy timeout prevents "database is locked" under concurrent writes |
| `CORS_ALLOWED_ORIGINS` | `localhost/127.0.0.1:5173` and `:4173` | Vite dev + preview origins |
| `ALLOWED_HOSTS` | `*` | dev convenience — restrict for deployment |
| `DEBUG` | `True` | dev only |
| `REST_FRAMEWORK` | JSON renderer/parser only, `COERCE_DECIMAL_TO_STRING: False` | API is JSON-only, numbers stay numbers |

## Ports

| Port | Process | Change it |
|------|---------|-----------|
| 8000 | Django backend | `python manage.py runserver 127.0.0.1:8001` — then set `VITE_API_BASE_URL` accordingly |
| 5173 | Vite frontend | `npm run dev -- --port 5174` (also allow it in `CORS_ALLOWED_ORIGINS`) |

If you use Docker, map ports in `docker-compose.yml` instead.

## External scrapers directory

Scraper scripts are **not** inside this repository. The runner executes
Python files from `SCRAPERS_DIR` (default
`C:\Users\info\coding\sc_projects\scrapers`) as subprocesses; OAuth token
files also live there. See [SCRAPERS.md](SCRAPERS.md) and
[SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md).

## Signature assets

Signature images (portrait, brand mark, social icons) are served from
`backend/leads/assets/signature/` through the strict whitelist endpoint
`/api/email-signature/<asset>` — adding a new filename requires a code
change in `views.py` (`SignatureAssetView.ASSETS`), while the Signatures
page's portrait/logo uploads target `/api/signature/upload/`.

## Configuration checklist

1. `docker compose up` (or start backend + frontend manually)
2. `migrate` has run — stages exist at `/api/stages/`
3. Optional: set `EMAIL_TRACKING_BASE_URL` to a **public** URL before real
   campaigns
4. Optional: create Gmail OAuth tokens and set `GMAIL_SEND_TOKEN_PATH`
5. Optional: `VITE_API_BASE_URL` if the API is not on `localhost:8000`

See also: [INSTALLATION.md](INSTALLATION.md) · [EMAIL_SETUP.md](EMAIL_SETUP.md) · [ARCHITECTURE.md](ARCHITECTURE.md)
