# Scrapers

The CRM does not scrape websites itself. It **runs scraper scripts** as
subprocesses and shows their progress on the **`/scrapers`** page. The
**Google Maps** spider ships inside this repository
(`backend/leads/scrapers/google_maps/`); other scraper scripts can come from
an external directory (`SCRAPERS_DIR`).

```
/scrapers page  ──►  POST /api/scrapers/<id>/run/ {args}
                          │
                          ▼
                 backend spawns:  python <script> --args…
                 (from SCRAPERS_DIR, default
                  C:\Users\info\coding\sc_projects\scrapers)
                          │
                 stdout ──► rolling log tail, exit code ──► ScraperRun row
                          │
                 results written by the script to its output dir (JSON/CSV)
                          │
                 imported into the CRM as leads (Insert Leads page)
```

## Concepts

| Term | Meaning |
|------|---------|
| **Scraper definition** | Registered metadata: `id`, `name`, `description`, `args_spec[]` — what you see as cards on `/scrapers` |
| **`args_spec` entry** | `{name, label, default, required}` — drives the run form; the runner converts it into `--name value` CLI arguments |
| **Run** | One execution: a `ScraperRun` row with `id`, `scraper_id`, `scraper_name`, `args`, `status`, `started_at`, `finished_at`, `exit_code`, `log_tail` |
| **Status** | `running` → `finished` (exit 0) · `failed` (non-zero/spawn error) · `stopped` (user cancelled) |
| **Log tail** | Rolling capture of the script's stdout/stderr, shown in the run list and longer in the run detail |

## API

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/scrapers/` | `{scrapers: [{id, name, description, args_spec[]}]}` |
| `POST` | `/api/scrapers/<id>/run/` | body `{args: {...}}` → `{run_id, status}` — starts the subprocess |
| `GET` | `/api/scrapers/runs/` | all runs, newest first (short `log_tail`) |
| `GET` | `/api/scrapers/runs/<id>/` | one run (longer `log_tail`) — poll this while `running` |
| `POST` | `/api/scrapers/runs/<id>/stop/` | terminate the process → `stopped` |

The UI polls `GET /api/scrapers/runs/` / `runs/<id>/` to update status
badges and the log view; nothing else is needed for live monitoring.

## Running a scraper from the UI

1. Open **`/scrapers`**. Each registered definition appears with its
   description and an argument form built from `args_spec` (defaults
   pre-filled, `required` fields enforced).
2. Fill the arguments → **Run**. The response returns `run_id` and
   `status: "running"`.
3. The run card shows the live status, start time, exit code (once done)
   and the **log tail** — whatever the script `print()`s appears here.
4. **Stop** (while running) terminates the subprocess; the run settles at
   `stopped`.
5. When the run reports `finished`, grab the JSON/CSV the script wrote to
   its output directory and import it as leads
   (see [LEAD_MANAGEMENT.md](LEAD_MANAGEMENT.md)).

## How discovery and execution work

- The runner resolves script paths **inside** the external directory only
  (`SCRAPERS_DIR`) — a registry entry cannot point at an arbitrary path.
- Each run is a fresh `subprocess` (`python <script> …`) with piped stdout;
  the parent backend never imports scraper code, so a broken scraper cannot
  crash the API process.
- `args` are validated against the registered `args_spec` before spawn;
  missing required args are rejected with a 400 instead of a failed run.
- Concurrency is **one process per run**; different scrapers may run
  simultaneously, each as its own `ScraperRun`.
- Only the log tail is persisted — treat stdout as UI-visible and never
  print secrets from it.

## Status reference

| Status | Set when | `exit_code` |
|--------|----------|-------------|
| `running` | run started | `null` |
| `finished` | process exited 0 | `0` |
| `failed` | non-zero exit or could not spawn | non-zero / `null` |
| `stopped` | `POST .../stop/` terminated it | typically non-zero, or `null` |

A `failed` run still leaves partial output if the script flushed
incrementally — check the log tail's `SUMMARY` line first.

## Writing new scrapers

See **[SCRAPER_DEVELOPMENT.md](SCRAPER_DEVELOPMENT.md)** for the full
contract: script interface and CLI args, the required Lead fields, data
normalization, per-item error handling, rate limiting, and a worked example
of registering a scraper (registry entry + argparse script).

See also: [ARCHITECTURE.md](ARCHITECTURE.md#scraper-integration) · [API.md](API.md#scrapers) · [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
