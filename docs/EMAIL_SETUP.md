# Email Setup

The CRM sends real campaigns through one of two transports — the **Gmail
API (OAuth2)** or **SMTP** — and tracks opens with a per-lead tracking
pixel. This page covers both modes, signatures, templates, follow-up
cadence, and sending limits.

## Sending modes: Gmail API vs SMTP

| | **Gmail API (default)** | **SMTP** (`EMAIL_SEND_MODE=smtp`) |
|---|---|---|
| Credentials | OAuth2 token files (`gmail_send_token.json`, `gmail_token.json`) | `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USERNAME` / `EMAIL_PASSWORD` / `EMAIL_USE_TLS` |
| Setup effort | Google Cloud consent screen + one-time token generation | Just server + login (minutes) |
| Provider | Gmail only | Any provider (Gmail app password, Outlook, custom relay) |
| Sending limit | 500/day (free) · 2,000/day (Workspace) | Whatever your provider allows |
| Attachments / embedded images | Sent via MIME `cid:` references | Same `cid:` mechanism |
| Auth failure surface | `Gmail send authorization unavailable` → HTTP 502 | Standard SMTP auth errors, sanitized the same way |
| Shared pipeline | ✅ same eligibility checks, `delay_seconds`, background send job, tracking, per-lead status | ✅ identical |

Both modes feed the **same** job pipeline: `POST /api/email/send-bulk/`
→ background job with `delay_seconds` pacing → poll
`GET /api/email/send-jobs/<job_id>/`. Only credential loading and the
per-message transport differ.

### SMTP configuration

Set these on the backend process **before** starting it:

```bash
export EMAIL_SEND_MODE=smtp
export EMAIL_HOST=smtp.example.com
export EMAIL_PORT=587
export EMAIL_USERNAME=me@example.com
export EMAIL_PASSWORD=app-specific-password
export EMAIL_USE_TLS=true        # STARTTLS on 587; set false for SSL on 465
```

Provider examples:

| Provider | `EMAIL_HOST` | `EMAIL_PORT` / TLS | Password |
|----------|--------------|--------------------|----------|
| Gmail | `smtp.gmail.com` | `587` / TLS on | [App password](https://support.google.com/accounts/answer/185833) (2FA required) — never your account password |
| Outlook / Microsoft 365 | `smtp.office365.com` | `587` / TLS on | App password or account password with modern auth |
| Custom / self-hosted | your MX or relay host | `587` TLS, or `465` SSL (`EMAIL_USE_TLS=false`) | as provided by the operator |

## Gmail API setup (default mode)

Sending uses the `https://www.googleapis.com/auth/gmail.send` scope. Two
token files are involved, and **both live outside the repository**, in the
external scrapers directory (default
`C:\Users\info\coding\sc_projects\scrapers`):

| File | Scope | Used for |
|------|-------|----------|
| `gmail_token.json` | read-only (`gmail.readonly`) | read/inspection tooling outside the send path |
| `gmail_send_token.json` | `gmail.send` | the campaign sender (`get_gmail_service()`) |

Never copy them into the CRM repo — `.gitignore` blocks `*_token.json` and
they must stay out of git (see [SECURITY.md](../SECURITY.md)).

### Step-by-step

1. **Google Cloud project**: open <https://console.cloud.google.com>,
   create a project, and enable the **Gmail API** (APIs & Services →
   Library).
2. **Consent screen**: APIs & Services → OAuth consent screen → *External*
   (or Internal for Workspace), fill app name and contact, add your Gmail
   address as a **test user** while the app is in testing mode.
3. **Credentials**: APIs & Services → Credentials → Create Credentials →
   **OAuth client ID** → *Desktop app*. Download the client JSON.
4. **Generate the send token** (one-time, from a machine with a browser):

   ```python
   # scripts/gmail_token.py (run manually, not part of the app)
   from google_auth_oauthlib.flow import InstalledAppFlow
   flow = InstalledAppFlow.from_client_secrets_file(
       "client_secret.json", ["https://www.googleapis.com/auth/gmail.send"])
   creds = flow.run_local_server(port=0)
   open(r"C:\Users\info\coding\sc_projects\scrapers\gmail_send_token.json", "w").write(creds.to_json())
   ```

   Repeat with `gmail.readonly` for `gmail_token.json`.
5. **Point the backend at it** if the path differs from the default:

   ```bash
   export GMAIL_SEND_TOKEN_PATH=C:\path\to\gmail_send_token.json
   ```
6. **Verify**: run a `dry_run: true` campaign first (no token needed), then
   a small real send (limit 1–3). A missing/expired token without refresh
   capability returns `502` with `Gmail send authorization unavailable`
   and mutates nothing.

**Refresh behavior:** `get_gmail_service()` loads the token, checks the
granted scopes contain `gmail.send`, and refreshes an expired token
**in memory only** — the token file on disk is never rewritten by the
server. If refresh fails (revoked consent, expired test token), every send
fails closed with the same sanitized 502.

## Email tracking base URL

`EMAIL_TRACKING_BASE_URL` (default `http://127.0.0.1:8000`) is prefixed
onto every embedded image:

```
{EMAIL_TRACKING_BASE_URL}/api/email-tracking/<token>.gif?profile=1   ← animated portrait (also the open pixel)
{EMAIL_TRACKING_BASE_URL}/api/email-signature/<asset>                ← brand mark, icons
```

- **For local test sends**, the default is fine (you're the recipient).
- **For real campaigns**, set it to a URL recipients' mail clients can
  actually reach (a tunnel or public host pointing at the backend, e.g.
  `https://crm.example.com`). If the pixel can't load, opens are simply
  not recorded — nothing breaks.
- The endpoint sets `Cache-Control: no-store` so caches don't swallow
  opens, and unknown tokens still return a transparent GIF (no probing).

## Email signatures

`leads/signature.py` renders a **dark executive card** (HTML `<table>`,
`#0d1117` background, brand row, name + "Verified" badge, role, company,
mailto link) plus an **animated portrait GIF** on the right. It also emits a
`color-scheme: light dark` meta so dark mode clients render correctly, and a
mobile media query that stacks the layout below 680 px.

Settings are now editable through the API instead of editing constants:

| Endpoint | Purpose |
|----------|---------|
| `GET /api/signature/` | current `{name, role, company, email}` |
| `PUT /api/signature/` | update those fields |
| `GET /api/signature/preview/` | full rendered signature as `text/html` |
| `POST /api/signature/upload/?kind=portrait\|logo` | multipart upload, field `asset` → `{asset_url}` |

The Signatures page (`/signatures`) drives these. Until an upload exists,
the card falls back to the built-in `SIGNATURE_NAME` / `SIGNATURE_ROLE` /
`SIGNATURE_COMPANY` / `SIGNATURE_EMAIL` constants and the assets under
`backend/leads/assets/signature/`.

**Why `cid:` and not remote/data-URI images?** Gmail rewrites and strips
`data:` URIs and proxies/blocks many remote images in ways that break
branding. Campaigns therefore attach the portrait as a real MIME part and
reference it by `Content-ID` (`cid:`), while the *tracking* variant uses the
public tracking URL so the fetch doubles as the open pixel. Static assets
(brand mark, social icons) are served from the whitelisted
`/api/email-signature/<asset>` endpoint — anything not on the whitelist
returns 404.

## Templates

Templates are rows in the `EmailTemplate` model (`name`, `subject`,
`body`), managed at **`/templates`** (CRUD via `/api/email-templates/`).

Placeholder syntax — literal bracketed tokens replaced per lead at send
time:

| Placeholder | Resolves to |
|-------------|-------------|
| `[Company Name]` | `business_name` → `company_name` → `contact_name` (first non-empty) |
| `[First Name]` | first word of `contact_name`, **only** when it looks like a person; falls back to `there` when the contact is just the business name |
| `[Website]` | `website` |
| `[Email]` | `email` |
| `[Phone]` | `phone` |
| `[Business Category]` | `business_category` |
| `[Address]` | `business_address` |
| `[Project Title]` | `project_title` (legacy — the field was removed in v2; renders empty) |

Rendering notes (`email_campaigns.py`):

- Substitution is plain string replacement; **values** are stripped of
  CR/LF first, so a lead field can never inject headers.
- Subjects are forced single-line and clamped to 500 chars; bodies are
  HTML-escaped with newlines converted to `<br>` before the signature is
  appended (HTML part) — you write plain text, the engine builds the HTML.
- Always run `dry_run: true` first: it returns the eligibility summary and
  up to **3 rendered previews** without sending or mutating anything.

## Follow-up configuration

`POST /api/email/send-bulk/` accepts:

| Field | Meaning |
|-------|---------|
| `template_id` | which template to render |
| `selection` | `selected` (with `lead_ids`) or `all` |
| `only_unsent` / `only_not_seen` | skip leads already sent / already opened |
| `limit` | max emails this run (≤ 500) |
| `dry_run` | preview only |
| `delay_seconds` | seconds to wait **between** sends, **0–3600**, backend default **5** |

Non-dry runs return `{job_id, total, state: "running"}` immediately; poll
`GET /api/email/send-jobs/<job_id>/` →
`{state: running|done|failed, sent, failed, total, errors[]}`.

Recommended cadence:

- **20–30 emails/hour** (≈ 120–180 s delay) for cold outreach keeps you
  comfortably inside Gmail's per-minute/per-day shaping and looks human.
- `delay_seconds: 0` sends as fast as the API allows — only sensible for
  tiny batches (tests, transactional mail).
- Structure follow-ups as **successive campaigns over stages**: e.g.
  campaign 1 to every `New Inquiry` lead, move non-responders to
  `Contacted` after 2 days, campaign 2 from a softer template, and so on.
  The stage pipeline *is* your follow-up state machine — there is no
  separate campaign table.
- Use `only_not_seen: true` for follow-ups so people who already opened
  aren't re-nudged with the same content.

## Sending limits and compliance

**Gmail limits** — free accounts: **500 messages/day**; Google Workspace:
**2,000/day**. Per-recipient and per-domain throttling applies on top, and
HTTP `429` is surfaced as `Gmail rate limit exceeded; not retried` (that
lead is marked failed, the job continues). SMTP providers have their own
quotas — check with your operator.

**Why delay matters** — bursts of identical mail are the top trigger for
spam flags and temporary account locks. The `delay_seconds` job exists
precisely to pace sends; use it.

**Compliance basics** (not legal advice):

- Include a **physical postal address** in the footer and a real
  reply-to identity — CAN-SPAM requires both.
- Keep **subject lines honest** and matching the body.
- **Honor opt-outs**: if someone asks to be removed, delete or suppress
  the lead; the pipeline makes this a one-click stage move or delete.
- Only contact addresses you obtained for **business inquiry purposes**
  (the dataset here comes from public business listings); document your
  lawful basis for GDPR and honor access/deletion requests.
- **Open tracking is transparent**: it records only that/when a message
  opened. Disclose it in your privacy note if you send at scale.

See also: [CONFIGURATION.md](CONFIGURATION.md) · [ARCHITECTURE.md](ARCHITECTURE.md#email-automation-workflow) · [API.md](API.md#email) · [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
