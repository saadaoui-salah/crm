# Changelog

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added — v2 pipeline refactor

- **Dynamic kanban stages.** New `Stage` model with full CRUD and reordering
  (`GET/POST /api/stages/`, `PATCH/DELETE /api/stages/<id>/`,
  `POST /api/stages/reorder/`). `Lead.stage` is now a foreign key with
  `PROTECT`; seven defaults are seeded on migrate (New Inquiry, Contacted,
  Qualified, Proposal Sent, Negotiation, Won, Lost) with legacy string stage
  values remapped by migration `0005`.
- **Lead field slimming.** Removed `google_maps_url`, `rating`,
  `reviews_count`, `project_title`, `project_type`, `budget`, `source`,
  `priority`, `notes`, `due_date`, and the legacy `company`/`address`
  columns (renamed to `company_name`/`business_address`). Added contact and
  business fields: `job_title`, `linkedin_url`, `contact_type`, `description`,
  `company_size`, `city`, `state_region`, `country`, `postal_code`.
- **Lead pool API.** `GET /api/leads/pool/` (server-side pagination with
  `page`, `page_size`, `category`, `has_email`, `has_website`, `has_phone`,
  `search`), `GET /api/leads/categories/`, `POST /api/leads/bulk-move/`,
  and `POST /api/leads/reorder/` with a `{stages: {"<stage_id>": [ids]}}`
  payload covering every lead exactly once.
- **Scraper runner.** `GET /api/scrapers/`, `POST /api/scrapers/<id>/run/`,
  `POST /api/scrapers/runs/<id>/stop/`, `GET /api/scrapers/runs/` (and
  `GET /api/scrapers/runs/<id>/`). Executes Python scraper scripts from an
  external directory as subprocesses with statuses
  `running → finished | failed | stopped`, args from each scraper's
  `args_spec`, and captured stdout as `log_tail`. Surfaced on the new
  `/scrapers` page.
- **Bulk send delay + background jobs.** `POST /api/email/send-bulk/`
  accepts `delay_seconds` (0–3600, default 5) between sends and returns
  `{job_id, total, state: "running"}` for non-dry runs; progress is polled
  via `GET /api/email/send-jobs/<job_id>/` (`{state, sent, failed, total,
  errors}`).
- **Signature settings API.** `GET/PUT /api/signature/`
  (`{name, role, company, email}`), `GET /api/signature/preview/` returning
  rendered HTML, and `POST /api/signature/upload/?kind=portrait|logo`
  (multipart field `asset` → `{asset_url}`). The hard-coded
  `SIGNATURE_*` constants in `leads/signature.py` are being migrated to
  these settings.

### Changed

- Kanban ordering is `stage__position, order, -created_at`; lead creation
  appends to the end of its stage automatically (`order` is read-only over
  the API).
- Stage deletion is refused with `400` while the stage still holds leads.
- `POST /api/leads/reorder/` requires every lead to appear exactly once
  across the submitted stages (atomic, 400 on unknown/duplicate/missing ids).

### Known mid-flight

- `Insert Leads`, `Scrapers` and `Signatures` pages ship as contract
  skeletons until their feature work lands; the API contracts they document
  are already defined in `frontend/src/lib/api.ts`.
- Backend tests still contain a few legacy-field cases being updated to the
  v2 schema.

## [0.1.0] — initial release

### Added

- Django 6 + DRF backend with `Lead`, `EmailTemplate` models, SQLite with a
  20s busy timeout, CORS for the Vite dev server.
- React 19 + Vite + TypeScript frontend: pipeline kanban with drag-and-drop
  (dnd-kit), email templates UI, bulk email campaigns with dry-run preview,
  email open tracking via `/api/email-tracking/<token>.gif`.
- Gmail API OAuth2 sending with sanitized error handling and per-lead
  delivery state (`email_sent`, `email_seen`, `email_send_count`, …).
- Dark HTML signature card with animated portrait, served from a strict
  asset whitelist at `/api/email-signature/<asset>`.
- Imported dataset of ~15,026 Google Maps leads (3,396 records without
  websites had been removed earlier during data preparation).
- Test suite covering leads, templates and campaign behavior (43+ tests).

See also: [README](README.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)
