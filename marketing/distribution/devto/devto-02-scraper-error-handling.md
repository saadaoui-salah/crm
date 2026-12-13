# The Scraper Error-Handling Checklist I Wish I'd Had

> **Platform:** DEV Community · **Audience:** scraping engineers · **Angle:**
> problem solving · **Canonical (planned):**
> `https://leadora.com/blog/how-to-build-a-web-scraper-that-collects-structured-business-data`
> **Product links:** 1.

A scraper that crashes on record 47 and writes nothing has wasted 46 good records. A scraper that logs the failure, keeps going, and leaves a usable partial file is a tool. The difference is error handling, and it is the least tutorialized part of scraping.

This is the checklist I use when building scrapers for a CRM pipeline.

## 1. Per-record isolation

```python
for i, raw in enumerate(items):
    try:
        lead = normalize(raw)
        out.write(json.dumps(lead) + "\n")
        out.flush()
        ok += 1
    except Exception as exc:                      # noqa: BLE001
        errors += 1
        print(f"ERROR record={i} reason={type(exc).__name__}: {exc}", flush=True)
```

Catch `Exception`, not just `ValueError`. One malformed listing should never kill the run. Always include the record index in the message: it is your only handle for debugging later.

## 2. Fatal vs non-fatal

| Situation | Exit code |
|---|---|
| Output directory not writable | non-zero |
| Authentication failed | non-zero |
| Site blocking you entirely after retries | non-zero |
| 6 of 250 records failed | **0** (partial success) |

Print one clear fatal line, not a traceback full of headers and tokens.

## 3. Write incrementally

```python
with out_path.open("w", encoding="utf-8") as out:
    ...
```

Flush per record or per batch. If the process is killed, the file still contains everything written so far. A JSON array needs careful closing to stay valid; JSONL does not, which is one reason pipelines prefer it.

## 4. Retry only what deserves retrying

```python
import random, time, urllib.error

def fetch(url, attempts=3):
    for attempt in range(attempts):
        try:
            return get(url)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < attempts - 1:
                wait = int(exc.headers.get("Retry-After") or 0)
                time.sleep(wait or 5 * 2 ** attempt + random.random())
                continue
            raise
```

Retry throttling and transient 5xx with exponential backoff + jitter. Do not retry 400/401/403/404: they will never succeed.

## 5. Respect the target

- Sleep 1–3 s with jitter between requests.
- Check robots.txt once per host.
- Send an honest User-Agent.
- Cache pages so a re-run is cheap.

## 6. Make the log a UI

Progress lines are not noise:
```
page 3/10: 30 leads
lead ok: Doe Bakery
ERROR record=17 reason=ValueError: missing business_name
SUMMARY total=250 ok=241 errors=9
```
A summary line at the end is what you will read when the run failed halfway and the tail buffer only kept the last few KB.

## 7. Test the pure parts

```python
def test_invalid_email_is_dropped():
    assert norm_email("nope") == ""
    assert norm_email(" A@B.co ") == "a@b.co"

def test_dedupe_keeps_one():
    rows = [mk(email="a@x.com"), mk(email="A@X.COM")]
    assert len(dedupe(rows)) == 1
```

Parsing and normalization are pure functions: test them with fixtures, no network required.

## 8. Never log secrets

Tokens, authorization headers, cookies and raw authenticated responses must never reach stdout. If your scraper runs inside a CRM's runner, the stdout tail is stored in the database and displayed in a browser.

## Bonus: the contract if you run inside a CRM

Leadora runs external scraper scripts as subprocesses and records each run (`running`, `finished`, `failed`, `stopped`) with exit code and log tail. Its documented contract matches this checklist: standalone script, argparse args, stdout progress, JSON/CSV output, exit 0 on partial success, respect rate limits.

Explore the Leadora repository and contribute to the project if you want to see the runner: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#python` `#webscraping` `#testing` `#tutorial`
