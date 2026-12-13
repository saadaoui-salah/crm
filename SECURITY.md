# Security Policy

## Supported version

This is a single-version, local-first project. Security fixes are applied to
the latest code on the `main` branch of
<https://github.com/saadaoui-salah/crm>.

| Version | Supported |
|---------|-----------|
| `main` (latest) | ✅ |
| Older commits / forks | ❌ — rebase onto `main` |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Report privately by email to **salahsaadaoui8@gmail.com** with:

- a description of the issue and its impact,
- steps to reproduce (or a proof of concept),
- affected commit/branch if known.

You will get an acknowledgement as soon as possible, an assessment of
severity, and a fix or mitigation before any public disclosure.

## Scope and threat model

Leadora CRM runs **locally with no authentication**. Anyone who can reach
the API (default `http://localhost:8000/api`) can read and modify all leads,
templates and settings. Therefore:

- **Do not expose the backend** to a LAN or the public internet. Bind it to
  `127.0.0.1` (the documented run command does). If you must share it, put
  an authenticating reverse proxy in front of it.
- The CORS configuration only allows the local Vite origins
  (`localhost:5173`, `127.0.0.1:5173`, `:4173`), but CORS is not
  authentication — it constrains browsers, not other clients.
- `DEBUG` is on and `ALLOWED_HOSTS` is permissive in development settings;
  this is intentionally a dev-only configuration and must be hardened
  before any deployment beyond localhost.

## Secrets policy

- **OAuth token files are never committed.** `gmail_token.json`
  (read-only scope) and `gmail_send_token.json` (`gmail.send` scope) live
  **outside** the repository, in the external scrapers directory
  (`C:\Users\info\coding\sc_projects\scrapers` by default). Their paths are
  configurable via environment variables (see
  [docs/CONFIGURATION.md](docs/CONFIGURATION.md)).
- `.gitignore` excludes `.env`, `.env.*`, `token.json`, `*_token.json`,
  `credentials.json`, `*.pem` and `db.sqlite3`. Do not add exceptions.
- Never put tokens, passwords or API keys in source code, frontend build
  variables (anything exposed to the browser), commit messages, tests or
  documentation.
- `email_campaigns.py` scrubs secrets, bearer tokens and email addresses
  from error messages before they are stored (`email_last_error`) or
  returned to the client — keep using `sanitize_error_message()` /
  `safe_gmail_error()` for any new error path.
- Gmail API responses (message bodies, raw payloads) are never logged or
  returned to the frontend; only message/thread ids are persisted.
- The Django `SECRET_KEY` in `config/settings.py` is a development key. A
  production deployment must load it from the environment.

## Data handling

- The database (`backend/db.sqlite3`) contains real lead contact data and
  is git-ignored; treat exports and backups as sensitive.
- Open tracking records only that a message was opened (`email_seen`,
  `email_open_count`, timestamps) — no location or device data.

See also: [Contributing (secrets rules)](CONTRIBUTING.md) · [Support](SUPPORT.md) · [Configuration](docs/CONFIGURATION.md)
