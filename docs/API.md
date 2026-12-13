# API Reference

Base URL: `http://localhost:8000/api` (override the frontend side with
`VITE_API_BASE_URL`). All bodies and responses are JSON unless noted;
`PATCH` is supported wherever `PUT` is shown. **There is no authentication**
— the API is an open local service ([SECURITY.md](../SECURITY.md)).

Endpoints marked **v2** ship with the in-progress refactor (dynamic stages,
scraper runner, send jobs, signature settings); the rest are live today.
Field shapes come from `frontend/src/lib/types.ts` and the DRF serializers.

## Overview

| Group | Endpoints |
|-------|-----------|
| [Leads](#leads) | list/create, detail, pool, categories, bulk-move, reorder |
| [Stages](#stages) | list/create, detail, reorder |
| [Email templates](#email-templates) | list/create, detail |
| [Email](#email) | send-bulk, send-jobs, tracking pixel, signature assets |
| [Scrapers](#scrapers) **v2** | definitions, run, runs, run detail, stop |
| [Signature settings](#signature-settings) **v2** | get/update, preview, upload |

Common errors: `400` with `{"detail": "…"}` for invalid input,
`404` for unknown ids, `502` when Gmail authorization is unavailable.

## Leads

### `GET /api/leads/`

All leads (unpaginated), ordered `stage position, order, -created_at`.
Accepts the same filters as the pool (`stage`, `category`, `has_email`,
`has_website`, `has_phone`, `search`).

**Response:** `Lead[]`

### `POST /api/leads/`

Create a lead.

```json
{
  "stage": 3,
  "contact_name": "Jane Doe",
  "business_name": "Doe Bakery",
  "email": "jane@doebakery.com",
  "business_category": "bakery",
  "city": "Austin"
}
```

- `contact_name` required; `stage` optional (defaults to the first stage);
  `order` is assigned automatically (end of stage).
- **Response:** `201` + `Lead`

### `GET · PATCH · PUT · DELETE /api/leads/<id>/`

Retrieve, update (partial) or delete a single lead. `PATCH` accepts any
subset of writable fields; `order`, `email_*`, timestamps are read-only.
**Response:** `Lead` / `204`

### `GET /api/leads/pool/` — **v2**

Server-side paginated pool, newest first.

| Query | Type | Default | Notes |
|-------|------|---------|-------|
| `page` | int ≥ 1 | 1 | |
| `page_size` | int ≥ 1 | 50 | |
| `category` | string | — | exact `business_category` |
| `has_email`, `has_website`, `has_phone` | `true/false/1/0/yes/no` | — | non-empty field |
| `search` | string | — | icontains over contact/business/company name, email |
| `stage` | int | — | stage id |

```json
{ "count": 15026, "results": [ { …Lead… } ] }
```

Malformed values → `400 {"detail": "'page' must be a positive integer."}`

### `GET /api/leads/categories/` — **v2**

Distinct non-empty `business_category` values, sorted.

**Response:** `["bakery", "restaurant", …]`

### `POST /api/leads/bulk-move/` — **v2**

```json
{ "lead_ids": [101, 102, 103], "stage": 4 }
```

Appends each existing lead to the end of the target stage (duplicates in
the id list are de-duplicated; missing ids are skipped).

**Response:** `{ "updated": 2 }` · errors: `400` for non-list/non-integer
`lead_ids`, invalid or unknown `stage`.

### `POST /api/leads/reorder/` — **v2**

Persist a full kanban arrangement (what a drag produces):

```json
{ "stages": { "1": [12, 7, 3], "2": [9], "3": [] } }
```

Rules (all → `400 {"detail": …}`): `stages` must map **every** stage id to
a list; every lead id in the DB must appear **exactly once** (no unknown,
duplicate or missing ids); ids must be integers. Applied atomically.

**Response:** `200` + the full `Lead[]` after the move.

### `Lead` object

```json
{
  "id": 1,
  "stage": 3, "order": 12,
  "contact_name": "Jane Doe", "job_title": "Owner",
  "email": "jane@doebakery.com", "phone": "+1…",
  "linkedin_url": "https://…", "contact_type": "owner",
  "business_name": "Doe Bakery", "company_name": "",
  "website": "https://doebakery.com", "business_category": "bakery",
  "description": "", "company_size": "11-50",
  "business_address": "12 Main St", "city": "Austin",
  "state_region": "TX", "country": "USA", "postal_code": "78701",
  "email_sent": false, "email_seen": false,
  "email_sent_at": null, "email_seen_at": null,
  "email_last_template": "", "email_last_error": "",
  "email_tracking_token": "", "email_message_id": "", "email_thread_id": "",
  "email_status": "not_sent",
  "email_send_count": 0, "email_open_count": 0,
  "created_at": "2026-…", "updated_at": "2026-…"
}
```

Removed in v2 (no longer accepted or returned): `google_maps_url`,
`rating`, `reviews_count`, `project_title`, `project_type`, `budget`,
`source`, `priority`, `notes`, `due_date`.

## Stages

### `GET /api/stages/` — **v2**

**Response:** `Stage[]`

```json
{ "id": 1, "name": "New Inquiry", "color": "#3b82f6",
  "position": 0, "lead_count": 421 }
```

### `POST /api/stages/` — **v2**

`{ "name": "On Hold", "color": "#a855f7" }` → `201 Stage`
(`color` must match `#rrggbb`; `position` auto-appended).

### `GET · PATCH · PUT · DELETE /api/stages/<id>/` — **v2**

Update name/color; delete only when `lead_count` is 0 — otherwise
`400 {"detail": "Stage has 12 leads"}`. **Response:** `Stage` / `204`

### `POST /api/stages/reorder/` — **v2**

```json
{ "order": [3, 1, 2, 4, 5, 6, 7] }
```

Must contain every stage id exactly once (duplicates/unknown/missing →
400). Sets `position` = index.

**Response:** `200 Stage[]` (with `lead_count`)

## Email templates

### `GET /api/email-templates/`

List templates (ordered by name). **Response:** `EmailTemplate[]`

```json
{ "id": 1, "name": "Customer management", "subject": "…",
  "body": "Hi [First Name], …", "created_at": "…", "updated_at": "…" }
```

### `POST /api/email-templates/`

`{name, subject, body}` — `name` (≤200) and `subject` (≤500) required,
`body` ≤ 10 000 chars. **Response:** `201 EmailTemplate`

### `GET · PATCH · PUT · DELETE /api/email-templates/<id>/`

Full CRUD; `updated_at` is server-managed.

## Email

### `POST /api/email/send-bulk/`

```json
{
  "template_id": 1,
  "selection": "selected",
  "lead_ids": [101, 102],
  "only_not_seen": true,
  "only_unsent": true,
  "limit": 100,
  "dry_run": false,
  "delay_seconds": 15
}
```

| Field | Notes |
|-------|-------|
| `template_id` | required, ≥ 1 |
| `selection` | `selected` (requires `lead_ids`, ≤ 20 000 ids) or `all` |
| `only_not_seen` / `only_unsent` | eligibility skips (default `true`) |
| `limit` | batch cap, 1–500 (default 100) |
| `dry_run` | preview, no send, no mutation |
| `delay_seconds` **v2** | seconds between sends, 0–3600 (backend default 5) |

**Dry-run response:**

```json
{
  "dry_run": true,
  "summary": { "requested": 2, "no_email": 0, "invalid_email": 0,
               "already_seen": 0, "already_sent": 0, "duplicate_email": 0,
               "eligible": 2, "batch": 2, "truncated": false },
  "recipients": [ { "lead_id": 101, "email": "…", "name": "…" } ],
  "preview": [ { "lead_id": 101, "email": "…", "subject": "…", "body": "…" } ]
}
```

**Send response (v2 contract):**

```json
{ "dry_run": false, "job_id": 42, "total": 2, "state": "running" }
```

Errors: `400` validation · `502 {"detail": "Gmail send authorization
unavailable"}` when no usable token (nothing is sent or mutated).

### `GET /api/email/send-jobs/<job_id>/` — **v2**

Poll until `state` leaves `running`:

```json
{ "state": "running", "sent": 12, "failed": 1, "total": 20, "errors": [] }
```

`state` ∈ `running | done | failed`; `errors` holds sanitized per-lead
failure reasons.

### `GET /api/email-tracking/<token>.gif`

Open-tracking pixel. Increments `email_open_count`, sets `email_seen` /
`email_seen_at` on first hit (row-locked transaction). Returns a
transparent 1×1 GIF with `no-store` headers. Unknown tokens are ignored
and still return the GIF. Query variants: `?profile=1` serves the animated
signature portrait GIF (also records the open); `.jpg` (`…/<token>.jpg`)
serves the profile JPEG or 404. Unauthenticated by design (mail clients
fetch it).

### `GET /api/email-signature/<asset>`

Serves signature images from a **strict whitelist** (`profile.jpg`,
`avatar.jpg`, `brand-mark.png`, `portrait-cutout.png`,
`profile-fragmented.gif`, `icon-*.png/gif` …). Any other name, or a missing
file → `404`. `Cache-Control: public, max-age=86400`.

## Scrapers (v2)

| Method & path | Request | Response |
|---------------|---------|----------|
| `GET /api/scrapers/` | — | `{ "scrapers": [ { "id", "name", "description", "args_spec": [ {"name","label","default","required"} ] } ] }` |
| `POST /api/scrapers/<id>/run/` | `{ "args": { "query": "bakery", "max_results": 50 } }` | `{ "run_id": 7, "status": "running" }` |
| `GET /api/scrapers/runs/` | — | `ScraperRun[]` (short `log_tail`) |
| `GET /api/scrapers/runs/<id>/` | — | `ScraperRun` (longer `log_tail`) |
| `POST /api/scrapers/runs/<id>/stop/` | — | `204` — terminates the process |

```json
{
  "id": 7, "scraper_id": 1, "scraper_name": "Acme Directory",
  "args": { "query": "bakery" },
  "status": "running",
  "started_at": "2026-…", "finished_at": null,
  "exit_code": null,
  "log_tail": "page 1/3: 30 leads\n…"
}
```

`status` ∈ `running | finished | failed | stopped`; scripts execute from
the external scrapers directory — see [SCRAPERS.md](SCRAPERS.md).

## Signature settings (v2)

| Method & path | Request | Response |
|---------------|---------|----------|
| `GET /api/signature/` | — | `{ "name", "role", "company", "email" }` |
| `PUT /api/signature/` | same shape | updated `{ name, role, company, email }` |
| `GET /api/signature/preview/` | — | `text/html` — the fully rendered signature card |
| `POST /api/signature/upload/?kind=portrait\|logo` | `multipart/form-data`, field `asset` | `{ "asset_url": "…" }` |

Unknown `kind` or a missing/invalid file → `400`; uploaded assets replace
the corresponding signature image used by campaign emails.

## Rate and size limits (summary)

| Limit | Value |
|-------|-------|
| Bulk send batch (`limit`) | ≤ 500 per call (`MAX_BULK_EMAILS`) |
| `delay_seconds` | 0–3600 |
| `lead_ids` payload | ≤ 20 000 |
| Template body | ≤ 10 000 chars (rendered ≤ 50 000) |
| Subject | ≤ 500 chars, single line |
| Pool `page_size` | any positive int (use sane values) |

See also: [ARCHITECTURE.md](ARCHITECTURE.md) · [DATABASE.md](DATABASE.md) · [EMAIL_SETUP.md](EMAIL_SETUP.md) · [SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md)
