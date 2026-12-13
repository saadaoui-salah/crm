# Scraper Development

This guide explains how to write a lead scraper that the CRM's **scraper
runner** can discover, execute and monitor from the **`/scrapers`** page.

Key fact first: scraper scripts do **not** live in this repository. They live
in an **external scrapers directory** (default
`C:\Users\info\coding\sc_projects\scrapers`, configurable via the
`SCRAPERS_DIR` environment variable). The CRM backend executes them from
there as subprocesses and records each execution as a `ScraperRun`.

```
C:\Users\info\coding\sc_projects\scrapers\        ← you write scripts here
├── my_lead_scraper.py                            ← executable script
├── output\                                       ← its results (JSON/CSV)
├── gmail_token.json                              ← OAuth tokens (never in the CRM repo)
└── …

C:\Users\info\coding\crm\                         ← this repo (runner only)
└── backend\leads\scraper_runner.py               ← spawns: python <script> <args>
```

## 1. Scraper interface and expected output

A scraper is a **standalone Python script** — no CRM imports, no Django, no
shared library. The runner starts it like this:

```
python <path-to-script> --<arg> <value> …
```

### Command-line arguments

Parse arguments from `sys.argv` with `argparse`. Each argument corresponds
to one entry of the scraper's registered `args_spec` (see §4). Use sensible
defaults so the script can also be run by hand for testing:

```python
import argparse

def parse_args():
    p = argparse.ArgumentParser(description="Scrape example.com leads")
    p.add_argument("--query", required=True, help="Search query")
    p.add_argument("--max-results", type=int, default=50)
    p.add_argument("--category", default="restaurant")
    return p.parse_args()
```

### Output contract

| Aspect | Expectation |
|--------|-------------|
| **Results** | Write scraped records to the scraper's own **output directory** (a subfolder of the scrapers dir), as **JSON** (one array, or JSON Lines) or **CSV**. Name files with a timestamp so runs don't overwrite each other, e.g. `output/leads_20261213_1045.json`. |
| **Progress** | Print human-readable progress to **stdout**: one line per milestone and per batch, e.g. `page 3/10: 30 leads`, `done: 240 leads in 51.2s`. |
| **Errors** | Print structured error lines to stdout (see §4) prefixed with a tag the UI can scan, e.g. `ERROR record=17 reason=missing_email`. |
| **Exit code** | `0` = success (including partial success — some records failed but the run produced output). Any **non-zero** = fatal failure; the runner marks the run `failed` and stores the code in `exit_code`. |
| **Duration** | The runner has no hard timeout, but runs are cancellable from the UI (`POST /api/scrapers/runs/<id>/stop/` terminates the process). Prefer `--max-results` style bounds so a misconfigured run can't go forever. |

### How the runner captures output

The runner spawns the script with `stdout=PIPE, stderr=STDOUT` and reads the
stream continuously, keeping a rolling **tail buffer** (the last few KB). The
tail is exposed as:

- `log_tail` on `GET /api/scrapers/runs/` (short tail for the list view),
- `log_tail` on `GET /api/scrapers/runs/<id>/` (longer tail for the detail
  view).

So **stdout is your UI**: anything you `print()` becomes visible on the
`/scrapers` page while the run is `running` and after it finishes. Use plain
single-line messages; they survive tail truncation better than huge blobs.

## 2. Required fields (the Lead contract)

The CRM ingests scraper output as `Lead` records. Your output rows must map
onto the Lead schema (see [DATABASE.md](DATABASE.md#lead) for the full
table):

| Field | Required? | Notes |
|-------|-----------|-------|
| `contact_name` | **required** | Person name — or the business name if no person was found |
| `business_name` | **required** | Trading name of the business |
| `company_name` | optional | Legal/parent company if different |
| `email` | optional | Must be a valid address if present (the campaign engine skips invalid ones) |
| `phone` | optional | Keep digits + separators, max 50 chars |
| `website` | optional | Homepage URL; no trailing junk |
| `business_category` | optional | Free text, but normalize to the CRM's known category strings (§3) |
| `job_title` | optional | e.g. `Owner`, `Manager` |
| `contact_type` | optional | one of `owner`, `founder`, `manager`, `employee` |
| `linkedin_url` | optional | Full profile URL |
| `description` | optional | Short business description |
| `company_size` | optional | e.g. `11-50` |
| `business_address`, `city`, `state_region`, `country`, `postal_code` | optional | Split address parts (§3) |

Anything not in this contract (`google_maps_url`, `rating`, `reviews_count`,
`budget`, `notes`, …) was **removed in the v2 refactor** — the importer will
ignore or reject unknown keys, so don't emit them.

Minimum viable record:

```json
{"contact_name": "Jane Doe", "business_name": "Doe Bakery", "email": "jane@doebakery.com"}
```

## 3. Data normalization

Do this **inside the scraper** — the CRM stores what you emit. Scraper output
that lands clean requires no manual cleanup on the Insert Leads page.

- **Trim whitespace** on every string; collapse internal runs of spaces.
- **Lowercase emails** (`EmailField` + dedupe keys are case-insensitive);
  strip `mailto:` prefixes.
- **URLs**: remove tracking parameters (`utm_*`, `gclid`, `fbclid`),
  fragment and trailing `?`, and normalize scheme (`https://`). For
  `website`, keep the bare origin, not a deep link.
- **Split the raw address** into `city`, `state_region`, `country`,
  `postal_code` instead of dumping everything into `business_address`.
  Example: `"12 Main St, Austin, TX 78701, USA"` →
  `business_address="12 Main St"`, `city="Austin"`, `state_region="TX"`,
  `postal_code="78701"`, `country="USA"`. Keep the full string in
  `business_address` if you can't split reliably — partial beats wrong.
- **Validate emails** with a real validator
  (`email.utils.parseaddr` + a regex, or `pydantic`/`validator` if you have
  it). Drop the address (keep the lead) rather than emitting garbage — a
  bad address makes the campaign engine count the lead as `invalid_email`.
- **Dedupe** within the run on the key
  `(email.lower(), business_name.casefold())`; if there is no email, dedupe
  on `(business_name.casefold(), phone)`.
- **Map source-site categories** to the CRM's `business_category` strings.
  Keep one mapping dict at the top of the script so the emitted values stay
  consistent with what `/api/leads/categories/` already returns (the Insert
  Leads filter dropdown is built from those distinct values):

```python
CATEGORY_MAP = {
    "Restaurant": "restaurant",
    "Cafe": "cafe",
    "Plumber": "plumbing",
    "General practitioner": "medical",
}
```

## 4. Error handling

The rule: **one bad record must never kill the run.**

- Wrap per-item parsing/normalization in `try/except Exception`. On failure,
  log a structured line and move to the next record:

```python
for i, raw in enumerate(records):
    try:
        lead = normalize(raw)
        out.write(json.dumps(lead) + "\n")
        ok += 1
    except Exception as exc:
        bad += 1
        print(f"ERROR record={i} reason={type(exc).__name__}: {exc}", flush=True)
```

- Use **non-zero exit codes only for fatal errors**: no input file,
  authentication failure, the target site blocking you entirely, output
  directory not writable. Record-level problems → keep exit `0`.
- **Partial results must still be written**: open the output file
  incrementally (append/flush per record or per batch) instead of writing
  everything at the very end, so a crash halfway still leaves usable data
  and a useful log.
- Print a final summary line — the runner's `log_tail` often shows only the
  end of the run:

```
SUMMARY total=250 ok=241 skipped=6 errors=3 exit=0
```

- Do **not** print secrets, token file contents, or raw HTTP response
  bodies with credentials — the log tail is stored in the database and
  shown in the UI.

## 5. Rate limiting

Scrapers run as a single subprocess with **concurrency = 1** by design — the
runner never parallelizes one scraper, and each `run` is its own process.
That doesn't excuse hammering a site:

- **Delay between requests**: sleep 1–3 s between page/detail fetches
  (`time.sleep(random.uniform(1.0, 3.0))` — jitter, not a fixed value).
- **Backoff on throttling**: on HTTP `429` or `503`, retry with exponential
  backoff + jitter (e.g. 5 s → 10 s → 20 s, max 3 attempts), and honor
  `Retry-After` when present. Treat persistent 429 as a fatal error (exit 1)
  rather than spinning.
- **robots.txt**: check `urllib.robotparser` for the target host and respect
  `Disallow` rules where applicable; skip checking only if you have a good
  reason and document it in the script docstring.
- **Identify yourself** with a realistic `User-Agent` and a `From` contact
  if the site asks for one.
- **Cache/resume**: keep a local seen-set of visited URLs so re-runs don't
  refetch everything.

## 6. Registering a scraper

A script on disk is invisible to the CRM until it is registered. Two pieces:

### a) The script (external directory)

Create `C:\Users\info\coding\sc_projects\scrapers\acme_leads.py` (or point
`SCRAPERS_DIR` elsewhere).

Minimal worked example — `acme_leads.py`:

```python
"""Scrape Acme directory listings into JSON for the CRM."""
import argparse, json, random, sys, time
from pathlib import Path

from your_scraper_lib import fetch_listing, normalize_listing  # your own code

def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--query", required=True)
    p.add_argument("--max-results", type=int, default=50)
    p.add_argument("--category", default="restaurant")
    args = p.parse_args()

    out_dir = Path(__file__).parent / "output"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"acme_{int(time.time())}.json"

    leads, errors = [], 0
    try:
        for raw in fetch_listing(args.query, limit=args.max_results):
            try:
                lead = normalize_listing(raw, category=args.category)
                lead["business_category"] = args.category
                leads.append(lead)
                print(f"lead ok: {lead['business_name']}", flush=True)
            except Exception as exc:
                errors += 1
                print(f"ERROR record reason={type(exc).__name__}: {exc}", flush=True)
            time.sleep(random.uniform(1.0, 2.0))   # rate limiting
    except Exception as exc:
        print(f"FATAL fetch failed: {type(exc).__name__}: {exc}", flush=True)
        return 1                                    # fatal → run marked failed

    out_path.write_text(json.dumps(leads, indent=2), encoding="utf-8")
    print(f"SUMMARY total={len(leads)} errors={errors} out={out_path}", flush=True)
    return 0                                        # success (even with errors)

if __name__ == "__main__":
    sys.exit(main())
```

### b) The registry entry (backend)

Add an entry to the backend's scraper registry (the registry data the
`/scrapers` page reads via `GET /api/scrapers/`). Each entry declares the
script's identity and its argument spec — the UI builds the run form from
it:

```python
# registry entry (shape served by GET /api/scrapers/)
{
    "id": 1,
    "name": "Acme Directory",
    "description": "Scrapes acme.example.com business listings by query.",
    "script": "acme_leads.py",            # resolved inside SCRAPERS_DIR
    "args_spec": [
        {"name": "query",        "label": "Search query",  "default": "",       "required": True},
        {"name": "max_results",  "label": "Max results",   "default": 50,       "required": False},
        {"name": "category",     "label": "Category",      "default": "restaurant", "required": False},
    ],
}
```

`args_spec` entries are exactly the shape of the frontend's
`ScraperArgSpec` (`name`, `label`, `default`, `required`) in
`frontend/src/lib/types.ts` — the runner converts them into the `--name
value` argv shown in §1, and the `/scrapers` page renders a labelled form
with defaults pre-filled.

### c) Run it

1. Restart the backend so the registry entry is loaded.
2. Open **`/scrapers`** — the scraper appears automatically with its
   description and argument form.
3. Fill the form → **Run** → `POST /api/scrapers/<id>/run/ {args}` returns
   `{run_id, status: "running"}`.
4. Watch status, exit code and the live `log_tail`; **Stop** calls
   `POST /api/scrapers/runs/<id>/stop/` (process terminated →
   `stopped`).
5. Import the produced JSON/CSV from `output/` via the Insert Leads flow.

Status lifecycle: `running → finished` (exit 0) · `running → failed`
(non-zero/spawn error) · `running → stopped` (user stop).

See also: [SCRAPERS.md](SCRAPERS.md) · [ARCHITECTURE.md](ARCHITECTURE.md#scraper-integration) · [API.md](API.md#scrapers) · [LEAD_MANAGEMENT.md](LEAD_MANAGEMENT.md)
