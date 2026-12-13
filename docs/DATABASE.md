# Database

Single SQLite database: `backend/db.sqlite3`, configured in
`backend/config/settings.py` with a **20-second busy timeout**
(`OPTIONS: {'timeout': 20}`) so concurrent writers (API requests plus
background send/scraper threads) wait instead of failing with *"database is
locked"*.

Access is exclusively through the Django ORM; there are no raw-SQL call
sites. The file is git-ignored — back it up manually if you need to.

## Entity relationships

```
┌──────────────┐ 1          N ┌────────────────────────────────┐
│    Stage     │──────────────│             Lead                │
│  (kanban     │  stage FK    │  contact · business · system     │
│   columns)   │  PROTECT     │  email_* tracking columns        │
└──────────────┘              └────────────────────────────────┘

┌──────────────────┐
│  EmailTemplate   │   standalone — referenced by id only at send
│  (subject/body)  │   time; campaigns are ad-hoc lead selections,
└──────────────────┘   persisted on each Lead (email_last_*)

Scraper definitions live in the backend registry (code/config), but each
execution (ScraperRun: id, scraper_id, args, status, timestamps,
exit_code, log_tail) is a table written by the scraper runner.
```

- `Stage 1—N Lead` — `Lead.stage` is a `ForeignKey(Stage,
  on_delete=PROTECT, related_name='leads')`: deleting a stage that still
  holds leads is blocked (the API returns `400`).
- `EmailTemplate` has no FK from `Lead`; a send simply records the template
  *name* in `Lead.email_last_template`.
- Default lead ordering: `['stage__position', 'order', '-created_at']`.

## Stage

| Column | Type | Notes |
|--------|------|-------|
| `id` | BigAuto PK | |
| `name` | varchar(100) | e.g. `Proposal Sent` |
| `color` | varchar(7) | `#rrggbb` hex, validated by the serializer (`HEX_COLOR_PATTERN`) |
| `position` | positive int | column order; assigned `max+1` on create, rewritten by `stages/reorder/` |
| `created_at` | datetime | auto |

Seeded defaults (migration `0005`):

| position | name | color |
|----------|------|-------|
| 0 | New Inquiry | `#3b82f6` |
| 1 | Contacted | `#8b5cf6` |
| 2 | Qualified | `#06b6d4` |
| 3 | Proposal Sent | `#f59e0b` |
| 4 | Negotiation | `#ec4899` |
| 5 | Won | `#22c55e` |
| 6 | Lost | `#ef4444` |

## Lead

Grouped exactly as the model (`leads/models.py`) and serializer expose it.

### Contact

| Column | Type | Required | Notes |
|--------|------|----------|-------|
| `contact_name` | varchar(200) | **yes** | falls back to business name when no person is known |
| `job_title` | varchar(200) | no | |
| `email` | email | no | validated on model `clean()` and by the campaign engine |
| `phone` | varchar(50) | no | |
| `linkedin_url` | url(500) | no | |
| `contact_type` | varchar(20) | no | choices: `owner`, `founder`, `manager`, `employee` |

### Business

| Column | Type | Required | Notes |
|--------|------|----------|-------|
| `business_name` | varchar(200) | **yes** (serializer allows blank; importers should set it) | shown in `__str__` first |
| `company_name` | varchar(200) | no | was legacy `company` |
| `website` | varchar(500) | no | free-form (scraped sites aren't always valid URLs) |
| `business_category` | varchar(200) | no | drives the pool filter; distinct values via `/api/leads/categories/` |
| `description` | text | no | |
| `company_size` | varchar(100) | no | |
| `business_address` | varchar(500) | no | was legacy `address` |
| `city` / `state_region` / `country` / `postal_code` | varchar | no | split address parts |

### System

| Column | Type | Notes |
|--------|------|-------|
| `stage` | FK → Stage, PROTECT | required; default first stage on create |
| `order` | positive int | position within the stage; read-only over the API, `max+1` on create |
| `email_sent` / `email_seen` | bool | delivery / open state |
| `email_sent_at` / `email_seen_at` | datetime null | |
| `email_last_template` | varchar(200) | name of last template sent |
| `email_last_error` | varchar(500) | **sanitized** error text (secrets scrubbed) |
| `email_tracking_token` | varchar(64), indexed | uuid4 hex, one per send, lookup key for the open pixel |
| `email_message_id` / `email_thread_id` | varchar(500) | Gmail ids |
| `email_send_count` / `email_open_count` | int | counters |
| `created_at` / `updated_at` | datetime | auto |

Derived: `email_status` ∈ `not_sent | sent | seen | failed` (serializer
property, not a column).

## EmailTemplate

| Column | Type | Notes |
|--------|------|-------|
| `id` | BigAuto PK | |
| `name` | varchar(200) | unique in practice, ordered by name |
| `subject` | varchar(500) | placeholder-rendered, clamped single-line at send |
| `body` | text, ≤ 10 000 chars | plain text with `[Placeholder]` tokens |
| `created_at` / `updated_at` | datetime | auto |

One template (`0003_seed_customer_management_template`) is seeded as an
example.

## ScraperRun (v2)

| Column | Notes |
|--------|-------|
| `id`, `scraper_id`, `scraper_name` | identity of the definition |
| `args` | JSON: the args actually passed |
| `status` | `running` → `finished` / `failed` / `stopped` |
| `started_at`, `finished_at` | timestamps |
| `exit_code` | process exit code (null while running) |
| `log_tail` | rolling stdout/stderr capture |

## Migrations

Located in `backend/leads/migrations/`; current head is
**`0005_stage_and_lead_restructure`**.

| Migration | What it does |
|-----------|--------------|
| `0001_initial` | original `Lead` schema (Google Maps-era fields) |
| `0002_emailtemplate` | `EmailTemplate` model |
| `0003_seed_customer_management_template` | seeds the example template |
| `0004_…` | email tracking additions (`email_last_error`, `email_last_template`, …) |
| `0005_stage_and_lead_restructure` | **the v2 refactor** (below) |

### The v2 field refactor (0005)

Data migration that keeps all ~15,000 rows intact:

1. Creates `Stage` and seeds the seven defaults.
2. Adds the new contact/business columns
   (`job_title`, `linkedin_url`, `contact_type`, `company_name`,
   `description`, `company_size`, `business_address`, `city`,
   `state_region`, `country`, `postal_code`).
3. Copies legacy data in bulk: `company → company_name`,
   `address → business_address`, `stage → stage_key` (temporary holding
   column).
4. Drops constraints first, then the obsolete columns:
   `google_maps_url`, `rating`, `reviews_count`, `project_title`,
   `project_type`, `budget`, `source`, `priority`, `notes`, `due_date`,
   plus the old string `stage` and legacy `company`/`address`.
5. Adds the `stage` FK (initially nullable), backfills every lead's stage
   from its legacy key (`new → New Inquiry`, `proposal → Proposal Sent`,
   …; unknown keys fall back to the lowest-position stage), then makes the
   FK non-null and removes `stage_key`.
6. Resets Meta ordering to `stage__position, order, -created_at`.

Because SQLite can't drop a column referenced by a CHECK constraint, the
constraints (`lead_budget_non_negative`, `lead_rating_range_0_5`,
`lead_reviews_count_non_negative`) are removed **before** the columns.

### Applying migrations

```bash
cd backend
python manage.py migrate            # apply all pending
python manage.py showmigrations     # inspect state
```

Under Docker: `docker compose exec backend python manage.py migrate` (run
it once if your compose setup doesn't auto-migrate).

See also: [ARCHITECTURE.md](ARCHITECTURE.md) · [API.md](API.md) · [LEAD_MANAGEMENT.md](LEAD_MANAGEMENT.md)
