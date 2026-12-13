# How to Build a Web Scraper That Collects Structured Business Data

## SEO package

- **SEO title:** How to Build a Web Scraper for Structured Business Data (Python)
- **Meta description:** A production-minded Python web scraping pipeline for business data: define a record contract, extract, validate, normalize, deduplicate, isolate errors, and emit structured JSON safely and responsibly.
- **URL slug:** `how-to-build-a-web-scraper-that-collects-structured-business-data`
- **Primary keyword:** web scraper for business data python
- **Secondary keywords:** structured data scraping, scrapy business listings, normalize scraped data, deduplicate scraped records, python web scraping pipeline, data validation scraping, scraper output json, lead data normalization
- **Search intent:** Informational / technical tutorial
- **Target audience:** Python developers, web-scraping engineers
- **Reading time:** ~14 minutes
- **Outline:**
  1. The architecture of a scraper that produces usable data
  2. Step 1 – Define the record contract first
  3. Step 2 – Extract raw records
  4. Step 3 – Validate
  5. Step 4 – Normalize
  6. Step 5 – Deduplicate
  7. Step 6 – Isolate errors and keep partial output
  8. Step 7 – Choose your output format
  9. Step 8 – Rate limit and back off
  10. Step 9 – Test the pipeline without hitting the network
  11. Responsible scraping
  12. Running the scraper from a CRM (the Leadora contract)
  13. FAQ

---

A beginner scraper extracts a title and prints it. A scraper that actually feeds a business database has to answer harder questions: what is a valid record, what happens when one listing is malformed, how do you avoid the same business twice, and what does the next tool in the chain receive?

This tutorial builds a small but production-minded pipeline in plain Python. The example target is fictional (`https://example.com/directory`), the code is generic, and at the end I show how Leadora's scraper runner expects such scripts to behave if you want to run them from a CRM.

## The architecture of a scraper that produces usable data

```
fetch pages ──► extract raw items ──► validate ──► normalize ──► dedupe ──► emit JSONL
                    │                                            │
                    └──────────── error log (per record) ◄───────┘
```

Five properties matter:

1. **A stable record contract** (field names and types).
2. **Per-record isolation** (one bad record never kills the run).
3. **Incremental output** (a crash leaves partial data).
4. **Deterministic normalization** (same input → same output).
5. **Polite fetching** (rate limits, robots.txt, honest user agent).

## Step 1 – Define the record contract first

Write the output shape before writing any parsing code. Use a dataclass with defaults, and mirror the target system's field names:

```python
from dataclasses import dataclass, field, asdict
from typing import Optional

@dataclass
class BusinessLead:
    business_name: str
    contact_name: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    business_category: str = ""
    business_address: str = ""
    city: str = ""
    state_region: str = ""
    country: str = ""
    postal_code: str = ""
    description: str = ""
    source_url: str = ""
```

Rules:
- Required fields first (`business_name`).
- Never invent values; use `""` for unknown.
- No source-site-specific names (`rating_stars_2`) unless your consumer wants them.
- Document the contract in the script docstring.

Leadora's Lead contract follows the same pattern: contact fields, business fields, and system fields kept separate, with `contact_name` and `business_name` required and everything else optional.

## Step 2 – Extract raw records

Keep extraction dumb: turn HTML into dictionaries, nothing else.

```python
import re
from html.parser import HTMLParser

class ListingParser(HTMLParser):
    """Toy parser: collects <li class='listing'> text into raw dicts."""
    def __init__(self):
        super().__init__()
        self.items, self._current, self._in_listing = [], {}, False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li" and "listing" in attrs.get("class", ""):
            self._in_listing, self._current = True, {}
        if self._in_listing and tag in {"h3", "a", "span"}:
            self._field = {"h3": "name", "a": "website", "span": "phone"}[tag]

    def handle_data(self, data):
        if self._in_listing and getattr(self, "_field", None):
            self._current.setdefault(self._field, []).append(data.strip())

    def handle_endtag(self, tag):
        if tag == "li" and self._in_listing:
            self.items.append({k: " ".join(v) for k, v in self._current.items()})
            self._in_listing = False
        self._field = None

def extract(html: str) -> list[dict]:
    parser = ListingParser()
    parser.feed(html)
    return parser.items
```

In real life you may use Scrapy selectors, BeautifulSoup or lxml. The principle stands: extraction produces *raw* dicts; cleaning happens later, in one place.

## Step 3 – Validate

Validation rejects records that would poison the database.

```python
import re
from email.utils import parseaddr

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

def valid_email(value: str) -> str:
    _, addr = parseaddr(value or "")
    addr = addr.strip().lower()
    if not addr or not EMAIL_RE.match(addr):
        return ""          # drop the address, keep the lead
    return addr

def valid_website(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    return value
```

Decisions worth making explicitly:
- Invalid email → empty string (keep the lead), never a guessed address.
- Invalid URL → empty or best-effort scheme, never a fabricated domain.
- Missing business name → reject the record (it is the identity).

## Step 4 – Normalize

Normalization is deterministic: same input, same output, every time.

```python
import unicodedata

def clean_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    return re.sub(r"\s+", " ", value).strip()

def normalize_phone(value: str) -> str:
    digits = re.sub(r"[^\d+]", "", value or "")
    return digits[:50]

def split_address(raw: str) -> dict:
    """Best effort: '12 Main St, Austin, TX 78701, USA' -> parts.
    Unreliable split is worse than a single field: keep the full string."""
    parts = [clean_text(p) for p in (raw or "").split(",")]
    out = {"business_address": raw.strip(), "city": "",
           "state_region": "", "country": "", "postal_code": ""}
    if len(parts) >= 2:
        out["city"] = parts[-2] if len(parts) >= 3 else parts[-1]
    if len(parts) >= 3:
        tail = parts[-1].split()
        if tail and tail[-1].isdigit():
            out["postal_code"] = tail[-1]
        if len(tail) >= 2:
            out["state_region"] = tail[0]
    return out

CATEGORY_MAP = {
    "Restaurant": "restaurant",
    "Cafe": "cafe",
    "Plumber": "plumbing",
}

def normalize_category(raw: str) -> str:
    raw = clean_text(raw)
    return CATEGORY_MAP.get(raw, raw.lower())
```

Two rules:
1. **One mapping table** for categories, at the top of the module. Your CRM's category filter is built from distinct values, so consistency matters more than perfection.
2. **Partial beats wrong.** If an address split is unreliable, keep the full string and leave parts empty.

## Step 5 – Deduplicate

Dedupe inside the run with a deterministic key, and keep a seen-set:

```python
def dedupe_key(lead: dict) -> tuple:
    email = (lead.get("email") or "").lower()
    name = (lead.get("business_name") or "").casefold()
    if email:
        return ("email", email, name)
    return ("name_phone", name, normalize_phone(lead.get("phone", "")))

def dedupe(records: list[dict]) -> list[dict]:
    seen, unique = set(), []
    for record in records:
        key = dedupe_key(record)
        if key in seen:
            continue
        seen.add(key)
        unique.append(record)
    return unique
```

If you merge multiple sources, normalize *before* dedupe. Keep the most complete record when two collide (count non-empty fields and keep the richer one).

## Step 6 – Isolate errors and keep partial output

The rule from Leadora's scraper documentation applies to every scraper: **one bad record must never kill the run.**

```python
import json, traceback
from pathlib import Path

def process(raw_items, out_path: Path) -> tuple[int, int]:
    ok = errors = 0
    with out_path.open("w", encoding="utf-8") as out:
        for i, raw in enumerate(raw_items):
            try:
                lead = validate_and_normalize(raw)       # your steps 3–4
                out.write(json.dumps(lead, ensure_ascii=False) + "\n")
                out.flush()
                ok += 1
            except Exception as exc:                      # noqa: BLE001
                errors += 1
                print(f"ERROR record={i} reason={type(exc).__name__}: {exc}", flush=True)
    print(f"SUMMARY total={len(raw_items)} ok={ok} errors={errors}", flush=True)
    return ok, errors
```

Exit codes:
- `0` = success, including partial success.
- Non-zero = fatal (no network, auth failure, output dir unwritable).

Fatal errors should print one clear line, not a traceback full of secrets.

## Step 7 – Choose your output format

| Format | When |
|---|---|
| **JSONL** (one object per line) | Best for streams and partial output; append-friendly |
| **JSON array** | Best for small, complete files consumed by an import script |
| **CSV** | Best for spreadsheets; loses types and nested values |

Write to a timestamped file (`output/leads_20261213_1045.json`) so runs never overwrite each other. Never print secrets, tokens or raw authenticated responses into the log; logs get stored and shown in UIs.

## Step 8 – Rate limit and back off

```python
import random, time, urllib.error, urllib.request

def fetch(url: str, attempts: int = 3) -> str:
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "LeadoraExampleBot/1.0 (+https://example.com/bot)"
            })
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 503) and attempt < attempts - 1:
                retry_after = int(exc.headers.get("Retry-After") or 0)
                time.sleep(retry_after or 5 * (2 ** attempt) + random.random())
                continue
            raise
        time.sleep(random.uniform(1.0, 3.0))       # jitter between requests
    raise RuntimeError("unreachable")
```

Also check `urllib.robotparser` for the target host before crawling, and cache pages you already fetched so re-runs are cheap.

## Step 9 – Test the pipeline without hitting the network

Keep parsing and normalization pure functions and test them with fixture HTML:

```python
def test_normalize_email_drops_invalid():
    assert valid_email("not-an-email") == ""
    assert valid_email("Hello@Example.COM ") == "hello@example.com"

def test_dedupe_keeps_first():
    rows = [{"business_name": "Doe", "email": "a@x.com"},
            {"business_name": "doe", "email": "A@X.com"}]
    assert len(dedupe(rows)) == 1
```

Network tests are flaky and rude; fixture tests are fast and honest.

## Responsible scraping

- **Read robots.txt and the site's terms.** Some sites forbid scraping entirely; public business data being visible does not make automated collection allowed under their terms. Where an official API exists (for example Google Places), it may be the compliant option.
- **Identify yourself** with a real User-Agent and contact.
- **Rate limit** with jitter; honour `Retry-After`.
- **Collect only what you need.** Business contact details for business outreach, not personal profiles or sensitive data.
- **Store securely.** Contact databases are still personal data under GDPR-style laws; encrypt backups, restrict access and honour deletion requests.

Not legal advice; check the rules for your jurisdiction and use case.

## Running the scraper from a CRM (the Leadora contract)

Leadora, an open-source lead generation CRM, runs scraper scripts from an external directory as subprocesses. If you want your script to run from its Scrapers page, the contract is:

- Standalone Python script, no CRM imports, `argparse` CLI arguments matching the registered `args_spec`.
- Print progress to stdout: that stream becomes the rolling log tail shown in the UI.
- Write results as JSON/JSONL/CSV to your own output directory.
- Exit `0` on success (including partial), non-zero only on fatal failure.
- Respect rate limits; runs are cancellable from the UI.

The CRM stores each execution as a `ScraperRun` row with status (`running`, `finished`, `failed`, `stopped`), exit code and log tail. That separation is a good pattern for any scraper project: the scraping code stays independent, and the CRM only orchestrates and records.

If you are building a scraper-heavy prospecting workflow, **explore the Leadora repository** at <https://github.com/saadaoui-salah/leadora> to see how the registry and runner are structured.

## FAQ

**Should I normalize in the scraper or in the database?**
Both, deliberately: normalize in the scraper so output is clean, and validate in the database so bad data cannot enter. Never rely on only one.

**JSON or CSV output?**
JSONL for pipelines and partial output; CSV for humans and spreadsheets.

**How do I scrape without getting blocked?**
Slow down, identify yourself, respect robots and terms, and use official APIs where they exist. Anything that promises to "bypass" protections is a bad idea and often a legal one.

**How many records per run?**
Whatever your rate limit and target site tolerate; bound it with a `--max-results` argument so a misconfiguration cannot run forever.

---

## Suggested images

| # | Where | Concept | Suggested prompt | Alt text |
|---|---|---|---|---|
| 1 | Hero | Pipeline diagram | "Minimal technical diagram: web page → parser → validator → normalizer → dedupe → JSONL file, dark green background with mint arrows, flat vector, no text" | Web scraping pipeline from page to structured JSON |
| 2 | Step 6 | Error isolation | "Diagram of a conveyor belt where one red item drops into an error bin while the rest continue, green palette, minimal" | Per-record error isolation in a scraping pipeline |
| 3 | Rate limits | Backoff chart | "Simple exponential backoff curve illustration, clean line chart, green on dark" | Exponential backoff between retries |
| 4 | Runner | Scraper run log | Real screenshot from Leadora's Scrapers page | Leadora scraper run with status and log tail |

## Internal links

- `/blog/how-to-find-local-business-leads-google-maps` (Article 1)
- `/blog/why-i-built-an-open-source-crm-for-lead-generation` (Article 2)
- `/blog/how-to-manage-business-leads-without-spreadsheets` (Article 3)
- GitHub: <https://github.com/saadaoui-salah/leadora>

## External sources

- Scrapy documentation: <https://docs.scrapy.org/>
- robots.txt specification: <https://www.robotstxt.org/robotstxt.html>
- Python `urllib.request`: <https://docs.python.org/3/library/urllib.request.html>
- Python `email.utils`: <https://docs.python.org/3/library/email.utils.html>
- Google Places API: <https://developers.google.com/maps/documentation/places/web-service/overview>
- EU data protection: <https://commission.europa.eu/law/law-topic/data-protection_en>

## CTA

**Explore the Leadora repository and contribute to the project** → <https://github.com/saadaoui-salah/leadora>
