# Architecture

Leadora CRM is a two-process application: a Django REST backend and a
React SPA, both developed with hot reload, sharing a SQLite file. There is
no authentication layer — the API is an open local service.

```
 Browser ── http://localhost:5173 (Vite, React 19)
   │  fetch() JSON
   ▼
 src/lib/api.ts  ──────────────►  http://localhost:8000/api/…  (Django 6 + DRF)
                                     │  urls.py → leads/urls.py → views → serializers → models
                                     ▼
                                  backend/db.sqlite3 (SQLite, busy timeout 20s)
                                     ▲
                                     │ writes (email_sent/seen, stage/order)
             background threads ─────┘  (bulk-send jobs, scraper subprocess monitor)
                                     │
                                  Gmail API / SMTP  ·  external scraper scripts
```

## Backend architecture

### App layout

The project (`backend/config/`) has a single Django app, `leads`:

| Module | Responsibility |
|--------|----------------|
| `config/settings.py` | Django 6 settings: installed apps (`rest_framework`, `corsheaders`, `leads`), SQLite with `OPTIONS.timeout = 20`, CORS origins for the Vite dev server, JSON-only DRF config |
| `config/urls.py` | Root URLconf — mounts `admin/` and `api/` (→ `leads.urls`) |
| `leads/models.py` | `Stage`, `Lead`, `EmailTemplate` models (see [DATABASE.md](DATABASE.md)) |
| `leads/serializers.py` | DRF serializers: field validation, `StageSerializer.lead_count`, atomic lead create that appends `order` to the end of a stage, `BulkEmailSendSerializer` (selection/limit/dry_run/`delay_seconds`) |
| `leads/urls.py` | Every `/api/` route (see [API.md](API.md)) |
| `leads/views.py` | Email templates CRUD, bulk send (`BulkEmailSendView`), tracking pixel (`EmailTrackingPixelView`), signature asset whitelist (`SignatureAssetView`) |
| `leads/views_leads.py` | Lead list/create, detail, `pool`, `categories`, `bulk-move`, `reorder`, plus the shared `apply_lead_filters()` |
| `leads/views_stages.py` | Stage CRUD + `stages/reorder/`; refuses to delete a stage that still holds leads |
| `leads/email_campaigns.py` | Template rendering (placeholders), recipient validation, tracking-token generation, Gmail OAuth client (`get_gmail_service`), `send_rendered_message`, error sanitization |
| `leads/signature.py` | Renders the dark signature card HTML (`render_signature_html`) and plain-text footer (`render_signature_text`); serves portrait bytes |
| `leads/scraper_runner.py` (v2) | Discovers scripts in the external scrapers dir, spawns subprocesses, tracks `ScraperRun` status and captures stdout log tails |
| `leads/views_scrapers.py` (v2) | Scraper registry + run/stop/list endpoints |
| `leads/views_signature.py` (v2) | `GET/PUT /api/signature/`, `preview/`, `upload/` settings API |
| `migrations/` | `0001`–`0005`; `0005_stage_and_lead_restructure` is the v2 data migration |

### Request flow

```
HTTP request
  → config/urls.py            path('api/', include('leads.urls'))
  → leads/urls.py             path('leads/pool/', LeadPoolView…)
  → view (APIView / generics) parse query/body, apply filters
  → serializer                validate input, shape output
  → model/ORM                 SQLite query (atomic transactions for writes)
  → JSON response             rendered by DRF's JSONRenderer
```

Example: `POST /api/leads/reorder/` → `LeadReorderView` → `_reorder_stages()`
validates that every lead id appears exactly once across the submitted
stages, then rewrites `stage_id`/`order` inside one transaction, returning
the full serialized lead list.

### Cross-cutting decisions

- **No auth.** All views are open; the tracking-pixel and signature-asset
  views explicitly set `authentication_classes = []` so mail clients can
  fetch them. Bind to localhost only (see [SECURITY.md](../SECURITY.md)).
- **CORS** is handled by `corsheaders.middleware.CorsMiddleware` with an
  explicit origin allowlist (`localhost/127.0.0.1:5173` and `:4173`).
- **JSON only.** DRF is configured with `JSONRenderer`/`JSONParser`; form
  posts are not supported (uploads use `multipart/form-data` via
  `MultiPartParser` on the signature upload view).
- **Secrets never leave the server.** Token file contents, Gmail responses
  and raw exceptions are sanitized by `sanitize_error_message()` /
  `safe_gmail_error()` before being stored in `email_last_error` or
  returned to the client.
- **Background work** runs in daemon threads: bulk-send jobs pace
  themselves with `delay_seconds` and publish progress for
  `/api/email/send-jobs/<id>/`; the scraper runner monitors subprocesses
  and flips `ScraperRun.status` on exit. SQLite's 20s busy timeout keeps
  concurrent writes from failing with "database is locked".

## Frontend architecture

Stack: **Vite 8 + React 19 + TypeScript (strict) + Tailwind CSS 4**, with
`react-router-dom 7` for routing, `dnd-kit` for drag-and-drop, `radix-ui`
/ shadcn-style components, `lucide-react` icons and `sonner` toasts.

### Routes

Defined in `src/App.tsx`, rendered through the sidebar shell:

| Route | Page component | Purpose |
|-------|----------------|---------|
| `/` | → redirect to `/pipeline` | default landing |
| `/pipeline` | `PipelinePage` | kanban board: stages, drag-drop, filters, stats |
| `/scrapers` | `ScrapersPage` | scraper registry, run forms, run history with log tails |
| `/emails` | `EmailsPage` | bulk campaigns, dry-run preview, send-job progress |
| `/leads` | `InsertLeadsPage` | paginated lead pool + filters + bulk-move into a stage |
| `/signatures` | `SignaturesPage` | signature identity fields, portrait/logo upload, HTML preview |
| `/templates` | `TemplatesPage` | email template CRUD |
| `*` | → redirect to `/pipeline` | catch-all |

### Directory roles

```
frontend/src/
├── App.tsx                  # route table
├── layouts/AppLayout.tsx    # fixed dark sidebar (desktop) / drawer (mobile) + <Outlet/>
├── pages/                   # one component per route (see table above)
├── components/
│   ├── KanbanBoard.tsx, KanbanColumn.tsx, LeadCard.tsx   # dnd-kit kanban
│   ├── StageEditDialog.tsx, StageHeaderMenu.tsx          # stage CRUD
│   ├── LeadFormDialog.tsx, LeadFormFields.tsx            # lead create/edit
│   ├── Filters.tsx, Stats.tsx                            # board filters + counters
│   ├── EmailCampaigns.tsx, EmailSendDialog.tsx,
│   │   EmailCampaignTable.tsx, EmailTemplates.tsx        # campaign UI
│   ├── ConfirmDeleteDialog.tsx
│   └── ui/                   # shadcn-style primitives (button, dialog, sonner…)
└── lib/
    ├── api.ts               # the ONLY fetch wrapper; every endpoint typed here
    ├── types.ts             # contract types shared with the API (Stage, Lead, ScraperRun, SendJob, Signature…)
    ├── kanban.ts            # dnd math: computeReorder, applyStagesMap, filterLeads
    ├── constants.ts         # stage colors for new columns, status labels
    └── utils.ts             # cn() class merger
```

### State flow

- Pages own their data with `useState`/`useEffect` + a `useCallback` loader;
  there is no global store.
- All requests go through `api.*` in `lib/api.ts`, which prefixes
  `VITE_API_BASE_URL`, sets JSON headers (or lets `fetch` set the
  multipart boundary for `FormData`), throws a typed `ApiError`, and flattens
  DRF error objects into readable messages.
- Kanban drags are **optimistic**: `computeReorder()` derives the new
  `StagesMap` locally, the board re-renders immediately, then
  `POST /api/leads/reorder/` persists it; a failure rolls back to the
  server state and surfaces a `sonner` toast.
- Mutations (stage CRUD, lead patch, template save) refetch or merge the
  response object, with success/error toasts from `sonner`.

## Database relationships

```
┌──────────────┐        ┌──────────────────────────────┐
│    Stage     │        │         EmailTemplate         │
├──────────────┤        ├──────────────────────────────┤
│ id           │        │ id                           │
│ name         │        │ name                         │
│ color (#hex) │        │ subject                      │
│ position     │        │ body                         │
│ created_at   │        │ created_at / updated_at      │
└──────┬───────┘        └──────────────────────────────┘
       │ 1
       │            standalone — campaigns are ad-hoc
       │            selections of leads, there is no
       │            Campaign table
       │ N
┌──────┴────────────────────────────────────────────────┐
│                        Lead                            │
├────────────────────────────────────────────────────────┤
│ contact:  contact_name*, job_title, email, phone,      │
│           linkedin_url, contact_type (owner/founder/   │
│           manager/employee)                            │
│ business: business_name, company_name, website,        │
│           business_category, description, company_size,│
│           business_address, city, state_region,        │
│           country, postal_code                         │
│ system:   stage* (FK→Stage, PROTECT), order,           │
│           email_sent / email_seen (+_at),              │
│           email_last_template, email_last_error,       │
│           email_tracking_token (indexed),               │
│           email_message_id / email_thread_id,          │
│           email_send_count / email_open_count,         │
│           created_at / updated_at                      │
└────────────────────────────────────────────────────────┘
```

- `Stage 1—N Lead` via `Lead.stage` (`on_delete=PROTECT`: a stage with leads
  cannot be deleted — the API returns `400`).
- `EmailTemplate` is independent; campaigns reference a template by id only
  for the duration of a send (`email_last_template` stores the name on the
  lead).
- Default ordering: `stage__position, order, -created_at`.

## Scraper integration

```
/scrapers page ── POST /api/scrapers/<id>/run/ {args}
                        │
                        ▼
              ScraperRunner (backend thread)
                · resolves script path inside SCRAPERS_DIR (external repo:
                  C:\Users\info\coding\sc_projects\scrapers)
                · validates args against the scraper's args_spec
                · creates ScraperRun(status='running')
                · subprocess: python <script> --arg value …
                · reads stdout/stderr → log_tail (tail buffer)
                        │
        exit code 0 ─────┼───── non-zero / spawn error
                        ▼
        status='finished'        status='failed'
        (stop → 'stopped' via POST /api/scrapers/runs/<id>/stop/
         which terminates the process)

UI polls GET /api/scrapers/runs/ and GET /api/scrapers/runs/<id>/
→ shows status badge, exit code, live log tail
```

Definitions (`id`, `name`, `description`, `args_spec`) come from the
backend scraper registry; each entry's `args_spec`
(`name`, `label`, `default`, `required`) drives the run form on the
`/scrapers` page. See [SCRAPERS.md](SCRAPERS.md) and
[SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md).

## Email automation workflow

```
1. /templates       create EmailTemplate {name, subject, body}
        │
2. /emails          pick template + selection (selected ids | all)
                     options: only_unsent, only_not_seen, limit, delay_seconds
        │
3. POST /api/email/send-bulk/
        ├─ dry_run=true ──► eligibility summary + up to 3 rendered previews
        │                    (nothing sent, no lead mutated)
        │
        └─ dry_run=false ─► background job
              eligibility: drop leads with no/invalid email,
                           dedupe addresses, skip seen/skip sent,
                           truncate to limit
              for each lead:
                render_template()  replaces [Company Name], [First Name],
                                   [Website], [Email], [Phone],
                                   [Business Category], [Address]
                new_tracking_token()  →  per-lead uuid
                build plain body + signature text, HTML body + signature card
                Gmail API (or SMTP) send
                on success: email_sent=1, email_sent_at=now,
                            email_tracking_token, message/thread ids,
                            email_send_count+1
                on failure: email_last_error = sanitized reason
              sleep(delay_seconds) between sends (0–3600, default 5)
        │
4. GET /api/email/send-jobs/<job_id>/   ► {state: running|done|failed,
                                            sent, failed, total, errors}
        │
5. Recipient opens mail → mail client fetches
        GET /api/email-tracking/<token>.gif?profile=1
        → email_seen=1, email_seen_at=now, email_open_count+1
        │
6. Status surfaces as lead.email_status (not_sent|sent|seen|failed):
        pipeline badges + /emails campaign table
```

Design notes: eligibility and rendering happen inside one pass so a partial
failure never corrupts other leads; every per-lead mutation is its own
transaction; the pixel endpoint ignores unknown tokens (returns the transparent
GIF) so it cannot be used to probe ids.

See also: [DATABASE.md](DATABASE.md) · [API.md](API.md) · [EMAIL_SETUP.md](EMAIL_SETUP.md) · [SCRAPERS.md](SCRAPERS.md)
