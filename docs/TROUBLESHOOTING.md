# Troubleshooting

## "database is locked"

**Symptom:** writes fail intermittently with
`django.db.utils.OperationalError: database is locked`.

**Cause:** SQLite allows one writer at a time; the API plus background
threads (bulk-send jobs, scraper monitoring) contend for the file.

**Status:** already mitigated — `settings.py` sets a 20-second busy timeout
(`DATABASES['default']['OPTIONS'] = {'timeout': 20}`), so writers wait
their turn instead of erroring. If you still see it:

- don't run two backend servers against the same `db.sqlite3`
  (this is why the run command uses `--noreload` — the autoreloader can
  double-open the DB),
- avoid opening the file in Excel/DB Browser while the app writes,
- long transactions (a 500-lead send batch) hold the lock — keep
  `limit`/`delay_seconds` reasonable.

## Open-tracking pixels don't register / images missing in sent mail

**Symptom:** `email_seen` never becomes true for real recipients, or the
portrait/brand images don't show.

**Checklist:**

1. `EMAIL_TRACKING_BASE_URL` defaults to `http://127.0.0.1:8000` — the
   recipient's mail client **cannot reach your localhost**. Set it to a
   public URL (tunnel or deployed host) before real campaigns; local test
   sends to yourself are the exception.
2. The URL must be reachable *unauthenticated* — the pixel and signature
   asset endpoints deliberately have no auth.
3. Gmail **strips `data:` URIs and proxies remote images**; that's why
   campaigns embed images via MIME `cid:` attachments and why the
   signature is served from the whitelisted
   `/api/email-signature/<asset>` endpoint. Don't switch to data-URI
   images — they will not survive Gmail.
4. A 404 on a signature asset means the filename isn't on the whitelist
   (`SignatureAssetView.ASSETS` in `views.py`) or the file is missing
   under `backend/leads/assets/signature/`. Add the name to the whitelist
   (code change) rather than serving arbitrary paths.
5. Some clients (Gmail's image proxy) cache aggressively — the pixel
   sends `Cache-Control: no-store`, but a single open may still be
   under-counted.

## Gmail send: `Gmail send authorization unavailable` (HTTP 502)

**Cause:** the send token is missing, expired-and-unrefreshable, or lacks
the `gmail.send` scope.

**Fix:** verify `GMAIL_SEND_TOKEN_PATH` points at `gmail_send_token.json`
in the scrapers directory and regenerate the token (see
[EMAIL_SETUP.md](EMAIL_SETUP.md#gmail-api-setup-default-mode)). Nothing is
sent or mutated when this happens, so a failed attempt is safe to retry.

## CORS errors in the browser

**Symptom:** console shows blocked cross-origin requests from
`:5173` to `:8000`.

**Fix:** the backend allowlist is `localhost/127.0.0.1:5173` and `:4173`
(`CORS_ALLOWED_ORIGINS` in `settings.py`). If you serve the frontend on a
different port/host, add it there and restart the backend. Note CORS only
governs browsers — it is not authentication.

## Port already in use

**Symptom:** `Error: address already in use` (8000 or 5173).

**Fix:**

```bash
# Windows: find the holder
netstat -ano | findstr :8000
taskkill //PID <pid> //F
```

Or start on another port — `python manage.py runserver 127.0.0.1:8001`
and set `VITE_API_BASE_URL=http://localhost:8001/api`; for Vite use
`npm run dev -- --port 5174` and allow that origin in CORS.

## React build: "chunk size > 500 kB" warning

**Symptom:** `vite build` prints
`Some chunks are larger than 500 kB …`.

**Status:** benign for this app — it's a size *warning*, not an error; the
build completes and `tsc -b` type-checks first. The bundle is large because
radix-ui, dnd-kit and the icon set ship together. If it ever bothers you,
lazy-load heavy pages with `React.lazy` or trim icon imports
(`lucide-react` named imports). No action is required for correctness.

## Frontend can't reach the API ("Unable to reach the server")

**Symptom:** toasts saying the server is unreachable.

**Check:** is the backend running (`curl http://localhost:8000/api/leads/`)?
Is `VITE_API_BASE_URL` set to a reachable base (no trailing slash needed —
it's stripped)? Under Docker, `localhost` from the *browser* is fine, but
inside containers the backend service name is used — check your compose
networking.

## Scraper runs stay `running` forever / no log output

- The script buffers stdout — print with `flush=True` (or run
  `python -u`) so the log tail updates.
- A hung process can be killed with **Stop** on the `/scrapers` page
  (`POST /api/scrapers/runs/<id>/stop/`).
- `failed` with no log usually means the script path in the registry
  doesn't exist inside `SCRAPERS_DIR` or `python` isn't on the runner's
  PATH.

## Migrations fail or schema looks stale

```bash
cd backend
python manage.py showmigrations
python manage.py migrate
```

Docker: `docker compose exec backend python manage.py migrate`. If the DB
predates the v2 refactor and `0005` errors on data, back up `db.sqlite3`
and re-run; the migration is written to remap ~15k rows safely.

## Tests fail after pulling

Run `python manage.py test` — some legacy test cases are being updated to
the v2 schema mid-refactor (see [CHANGELOG.md](../CHANGELOG.md)
"Known mid-flight"). Also run `python manage.py migrate` first: tests use
their own DB state but import the current models.

## Windows-specific notes

- Use `taskkill //PID` (Git Bash) or `taskkill /PID` (cmd/PowerShell).
- Paths in env vars with backslashes are fine as-is
  (`GMAIL_SEND_TOKEN_PATH=C:\Users\…\gmail_send_token.json`).

See also: [FAQ.md](FAQ.md) · [CONFIGURATION.md](CONFIGURATION.md) · [EMAIL_SETUP.md](EMAIL_SETUP.md) · [SUPPORT.md](../SUPPORT.md)
