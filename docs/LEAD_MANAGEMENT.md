# Lead Management

Leads flow through the CRM in two zones: the **lead pool** (everything the
scrapers imported) and the **pipeline** (the kanban board of dynamic
stages). This page covers both plus the bulk operations that connect them.

## The pipeline (kanban)

- Columns are **`Stage` rows**, not hard-coded. Seven are seeded:
  `New Inquiry → Contacted → Qualified → Proposal Sent → Negotiation →
  Won → Lost` (each with a default color).
- Every lead belongs to exactly one stage (`Lead.stage` FK, `PROTECT` — a
  stage with leads cannot be deleted; the API returns `400`).
- Order inside a column is `Lead.order` (0-based, appended on create);
  board ordering overall is `stage position, order, -created_at`.

### Stage operations

| Action | Endpoint |
|--------|----------|
| List (with `lead_count`) | `GET /api/stages/` |
| Create (position auto-appended) | `POST /api/stages/` `{name, color}` |
| Rename / recolor | `PATCH /api/stages/<id>/` |
| Delete (only when empty) | `DELETE /api/stages/<id>/` |
| Reorder columns | `POST /api/stages/reorder/` `{order: [id, …]}` — must contain **every** stage id exactly once |

### Moving and reordering leads

| Action | Endpoint | Payload |
|--------|----------|---------|
| Drag within/across columns | `POST /api/leads/reorder/` | `{"stages": {"<stage_id>": [lead_ids…], …}}` — every lead must appear **exactly once** across all stages; validated atomically (unknown/duplicate/missing id → 400) |
| Move a selection into a stage | `POST /api/leads/bulk-move/` | `{"lead_ids": [ids], "stage": <stage_id>}` → `{"updated": n}` — targets are appended to the end of the stage |
| Edit one lead | `PATCH /api/leads/<id>/` | partial `LeadInput`; `order` is read-only |

The frontend applies drags optimistically (`lib/kanban.ts`
`computeReorder`/`applyStagesMap`) and rolls back with a toast on failure.

## Lead CRUD

`GET/POST /api/leads/` (unpaginated list, same filters as the pool) and
`GET/PATCH/DELETE /api/leads/<id>/`.

Writable fields (`LeadInput`): `stage`, `contact_name` (required),
`job_title`, `email`, `phone`, `linkedin_url`, `contact_type`
(`owner|founder|manager|employee`), `business_name`, `company_name`,
`website`, `business_category`, `description`, `company_size`,
`business_address`, `city`, `state_region`, `country`, `postal_code`.

Read-only: `order`, all `email_*` tracking fields, `email_status`,
`created_at`, `updated_at`. If `stage` is omitted on create, the lead is
appended to the first (lowest-position) stage.

Removed in v2 (no longer accepted): `google_maps_url`, `rating`,
`reviews_count`, `project_title`, `project_type`, `budget`, `source`,
`priority`, `notes`, `due_date`.

## The lead pool

`GET /api/leads/pool/` returns newest-first, server-side paginated results:

```
GET /api/leads/pool/?page=1&page_size=50&category=restaurant&has_email=true&search=bakery
→ { "count": 15026, "results": [ Lead, … ] }
```

| Query param | Type | Effect |
|-------------|------|--------|
| `page` | int ≥ 1 (default 1) | page number |
| `page_size` | int ≥ 1 (default 50) | page size |
| `category` | string | exact match on `business_category` |
| `has_email` / `has_website` / `has_phone` | `true`/`1`/`yes` or `false`/`0`/`no` | filter on the field being non-empty |
| `search` | string | case-insensitive contains over `contact_name`, `business_name`, `company_name`, `email` |

Malformed params return `400` with a `detail` message instead of silently
ignoring input.

`GET /api/leads/categories/` returns the sorted distinct non-empty
`business_category` values — the source for the category filter dropdown.

The **Insert Leads** page (`/leads`) combines these: filter the pool,
select rows, and **bulk-move** them into a pipeline stage — that is how
scraped data enters the pipeline.

## Email status on leads

Each lead carries delivery state surfaced as `email_status`:

| `email_status` | Meaning | Backing fields |
|----------------|---------|----------------|
| `not_sent` | never emailed | `email_sent=False`, no error |
| `sent` | delivered, not opened | `email_sent=True`, `email_seen=False` |
| `seen` | opened at least once | `email_seen=True`, `email_open_count ≥ 1` |
| `failed` | last attempt errored | `email_last_error` non-empty |

Also stored per lead: `email_sent_at`, `email_seen_at`,
`email_last_template`, `email_tracking_token`, `email_message_id`,
`email_thread_id`, `email_send_count`, `email_open_count`. Pipeline cards
and the Emails table render these badges. Sending is covered in
[EMAIL_SETUP.md](EMAIL_SETUP.md).

## Data notes

- The current database holds **~15,026 imported Google Maps leads**
  (3,396 records without websites were removed during earlier data prep).
  The legacy `source` column was dropped by the v2 refactor, so provenance
  is no longer stored per lead.
- The dataset is real contact data: the database file is git-ignored and
  must stay out of commits and public exports.

See also: [DATABASE.md](DATABASE.md) · [API.md](API.md) · [SCRAPERS.md](SCRAPERS.md)
