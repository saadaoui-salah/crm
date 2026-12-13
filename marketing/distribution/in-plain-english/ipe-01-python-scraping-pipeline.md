# Build a Python Web Scraping Pipeline with Normalization and Dedupe

> **Platform:** In Plain English · **Audience:** Python developers and technical
> learners · **Angle:** educational tutorial · **Canonical (planned):**
> `https://leadora.com/blog/how-to-build-a-web-scraper-that-collects-structured-business-data`
> **Product links:** 1.
>
> Submission note: In Plain English requires an author account and editorial
> approval before publishing (verified on plainenglish.io/write-for-us,
> 2026-12-13).

Most scraping tutorials stop at `print(title)`. Real scrapers have three more stages: validation, normalization and deduplication. In this tutorial we build a small, testable pipeline as a proper Python module.

## Project layout

```
leadpipe/
├── pipeline.py     # pure functions: parse, normalize, dedupe
├── cli.py          # argparse entry point
└── tests/
    └── test_pipeline.py
```

Keeping the logic pure (no network, no global state) is what makes it testable.

## Step 1 – The record

```python
# pipeline.py
from dataclasses import dataclass, asdict

@dataclass
class Business:
    business_name: str
    contact_name: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    business_category: str = ""
    city: str = ""
    country: str = ""

    def to_dict(self) -> dict:
        return asdict(self)
```

A dataclass gives you named fields, defaults and a free `dict` conversion for JSON output.

## Step 2 – Normalize

```python
import re
from email.utils import parseaddr
from urllib.parse import urlsplit, urlunsplit

def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()

def norm_email(value: str) -> str:
    _, addr = parseaddr(value or "")
    addr = addr.strip().lower()
    ok = re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", addr)
    return addr if ok else ""

def norm_website(value: str) -> str:
    value = clean(value)
    if not value:
        return ""
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    parts = urlsplit(value)
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))

def norm_phone(value: str) -> str:
    return re.sub(r"[^\d+]", "", value or "")[:50]
```

Each function is small, pure and individually testable. That is the whole trick.

## Step 3 – Parse raw items into records

```python
def to_business(raw: dict) -> Business:
    name = clean(raw.get("name", ""))
    if not name:
        raise ValueError("missing business_name")
    return Business(
        business_name=name,
        contact_name=clean(raw.get("contact") or name),   # never invent a person
        email=norm_email(raw.get("email", "")),
        phone=norm_phone(raw.get("phone", "")),
        website=norm_website(raw.get("website", "")),
        business_category=clean(raw.get("category", "")).lower(),
        city=clean(raw.get("city", "")),
        country=clean(raw.get("country", "")),
    )
```

Raising on a missing name lets the caller decide what to do with the bad record instead of silently storing junk.

## Step 4 – Deduplicate

```python
def dedupe(records: list[Business]) -> list[Business]:
    seen, out = set(), []
    for record in records:
        key = (record.email, record.business_name.casefold())
        if record.email == "":
            key = (record.business_name.casefold(), record.phone)
        if key in seen:
            continue
        seen.add(key)
        out.append(record)
    return out
```

Normalize *before* dedupe. A key computed from messy values is a broken key.

## Step 5 – Isolate errors in the loop

```python
def process(raw_items: list[dict]) -> tuple[list[Business], int]:
    good, errors = [], 0
    for i, raw in enumerate(raw_items):
        try:
            good.append(to_business(raw))
        except Exception as exc:               # noqa: BLE001
            errors += 1
            print(f"ERROR record={i} reason={type(exc).__name__}: {exc}")
    return dedupe(good), errors
```

One bad record must not kill the batch. Print the index so you can find it later.

## Step 6 – The CLI

```python
# cli.py
import argparse, json
from pathlib import Path
from pipeline import process

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, default=Path("output/leads.jsonl"))
    args = parser.parse_args()

    raw = json.loads(args.input.read_text(encoding="utf-8"))
    records, errors = process(raw)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")

    print(f"SUMMARY ok={len(records)} errors={errors} out={args.out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
```

JSONL output survives partial writes and is easy to stream later.

## Step 7 – Tests

```python
# tests/test_pipeline.py
from pipeline import Business, dedupe, norm_email, norm_website

def test_email_normalization():
    assert norm_email(" A@B.co ") == "a@b.co"
    assert norm_email("not-an-email") == ""

def test_website_origin():
    assert norm_website("example.com/page?utm_source=x") == "https://example.com"

def test_dedupe_case_insensitive():
    rows = [Business("Doe", email="a@x.com"), Business("doe", email="A@X.com")]
    assert len(dedupe(rows)) == 1
```

Run with `python -m pytest`. No network, no flakiness.

## Where this goes next

The same structure scales: add a fetcher module that returns raw HTML, a parser per source, and a writer that loads records into a CRM via its API. Keep each stage pure and the pipeline stays testable.

If you want to see these ideas in a real application, Leadora is an open-source lead generation CRM that separates scraping from the CRM itself and stores leads under a documented contract. Explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

Happy building!
