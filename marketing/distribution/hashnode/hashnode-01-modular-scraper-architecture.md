# Designing a Modular Scraper Architecture: Registry, Subprocesses and Log Tails

> **Platform:** Hashnode · **Audience:** Python/backend engineers · **Angle:**
> engineering decisions · **Canonical (planned):**
> `https://leadora.com/blog/modular-scraper-architecture`
> **Product links:** 1 (repository at the end).

Most "add scraping to my app" tutorials import a spider into the web process and call it a day. That works until a scraper hangs, eats memory, or crashes the API workers that are also serving your users.

I build Leadora, an open-source lead generation CRM where scrapers are first-class citizens of the UI but deliberately *not* part of the web process. Here is the architecture and the reasoning behind it.

## The core decision: scrapers are external programs

```
Browser → Django API → scraper registry (metadata)
                          │
                          ▼
                    subprocess: python -m scrapy crawl google_maps -a query=...
                          │
                    stdout/stderr → rolling log tail → ScraperRun row
```

The CRM never imports scraper code. It:

1. reads a **registry** of scraper definitions,
2. validates user-supplied arguments against each definition's spec,
3. spawns the script as a **subprocess**,
4. monitors it in a background thread,
5. persists status, exit code and a log tail.

Why this pays off:

- **Fault isolation.** A broken spider cannot take down the API.
- **Independent dependencies.** Scraper code can use Scrapy, Playwright, whatever; the CRM only needs a Python executable.
- **Language freedom.** The contract is "a program that takes CLI args and prints progress", not "a Python module that imports our models".
- **Restart safety.** If the backend restarts, orphaned `running` rows are marked `stopped` on boot.

## The registry is declarative metadata

Each definition describes identity and inputs:

```python
{
    "id": 1,
    "name": "Google Maps",
    "description": "Crawl Google Maps business listings ...",
    "script": "core/spiders/google_maps.py",
    "command": ["{python}", "-m", "scrapy", "crawl", "google_maps"],
    "arg_style": "scrapy",          # or "flag"
    "args_spec": [
        {"name": "query", "label": "Search query", "default": "coffee shops", "required": True},
        {"name": "location", "label": "Location", "default": "Austin, TX", "required": False},
        {"name": "max_places", "label": "Max listings", "default": 50, "required": False},
    ],
}
```

The frontend renders a form from `args_spec`; the backend coerces types (`int`, `bool`, `str`) and rejects unknown or missing required arguments with a 400 *before* spawning anything. A bad argument should never become a failed run.

Two more details that matter:

- **Path containment.** The registry's script path is resolved and checked to stay inside `SCRAPERS_DIR`; a registry entry cannot point at an arbitrary file.
- **No shell.** Arguments are passed as an argv list to `subprocess.Popen`, never as a shell string, so a query like `"bakery; rm -rf /"` is just an argument.

## The run lifecycle

```
running ──exit 0──► finished
running ──exit ≠0─► failed
running ──stop────► stopped
```

Implementation notes:

- The `ScraperRun` row is created *before* spawning, so a spawn failure still has a record to mark `failed`.
- A monitor thread calls `process.wait()`, closes the log handle, and updates the row **only if it is still `running`** (so a user-triggered stop is not overwritten by the monitor).
- Stop sends `terminate()`, waits a grace period, then `kill()`.
- One running process per scraper definition; concurrent runs of *different* scrapers are fine.

## Log tails instead of full logs

The UI needs to show progress, not megabytes. The runner keeps a rolling tail (for example the last 8 KB for the list view, 64 KB for the detail view) read by seeking to the end of the log file. The script's stdout is the UI: `page 3/10: 30 leads` shows up live.

That creates one hard rule for scraper authors: **never print secrets**. Log tails are stored in the database and rendered in the browser.

## What I'd do differently next

- Move runs to a durable queue (Celery/RQ) instead of threads if multi-user support lands.
- Add a hard timeout per run, not only manual stop.
- Stream logs over SSE instead of polling.

None of these are needed for a single-user local app yet; all of them are cheap to add later because the boundary (subprocess + row) is already right.

## Takeaways

1. Keep scraping out of your web process; use the smallest possible contract.
2. Make the registry declarative so UI and validation share one source of truth.
3. Validate before spawning, contain paths, never use a shell.
4. Model runs as rows with an explicit state machine.
5. Treat stdout as a user-facing surface.

If you want to see the runner, registry and API in context, explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#python` `#django` `#webscraping` `#opensource` `#architecture`
