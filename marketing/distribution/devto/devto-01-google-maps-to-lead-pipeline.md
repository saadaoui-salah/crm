# From Google Maps Listings to a Clean Lead Pipeline

> **Platform:** DEV Community · **Audience:** Python and web-scraping
> developers · **Angle:** practical tutorial · **Canonical (planned):**
> `https://leadora.com/blog/how-to-find-local-business-leads-google-maps`
> **Product links:** 1.

You searched Google Maps for "dentists in Austin", collected 300 listings, and now you have a JSON file that is almost useful. Almost is the problem: mixed address formats, duplicate businesses, missing emails, and a category field with four spellings of "dentist".

Here is a small pipeline that turns raw listings into records a CRM can actually use. It is generic Python; the patterns apply whether you scrape, use an API, or export by hand.

## 1. Decide the record shape first

```python
from dataclasses import dataclass

@dataclass
class Lead:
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
```

Business identity and contact details are separate groups. That split pays off the moment you filter ("has email"), render a template ("[Company Name]"), or export for a different tool.

## 2. Normalize every field at ingestion

```python
import re
from email.utils import parseaddr
from urllib.parse import urlsplit, urlunsplit

def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()

def norm_email(value: str) -> str:
    _, addr = parseaddr(value or "")
    addr = addr.strip().lower()
    return addr if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", addr) else ""

def norm_site(value: str) -> str:
    value = clean(value)
    if not value:
        return ""
    if not value.startswith(("http://", "https://")):
        value = "https://" + value
    parts = urlsplit(value)
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))  # bare origin

CATEGORY = {"Dentist": "dentist", "Dental clinic": "dentist", "Dental office": "dentist"}

def norm_category(value: str) -> str:
    value = clean(value)
    return CATEGORY.get(value, value.lower())
```

Rules that saved me the most cleanup time:
- Invalid email → empty string, not a guess.
- Website → origin only, no UTM junk.
- Category → one mapping dict, canonical lowercase values.

## 3. Split the address, carefully

```python
def split_address(raw: str) -> dict:
    raw = clean(raw)
    parts = [p.strip() for p in raw.split(",")]
    out = {"business_address": raw, "city": "", "state_region": "",
           "country": "", "postal_code": ""}
    if len(parts) >= 3:
        out["city"] = parts[-3]
        tail = parts[-2].split()
        out["state_region"] = tail[0] if tail else ""
        if tail and tail[-1].isdigit():
            out["postal_code"] = tail[-1]
        out["country"] = parts[-1]
    return out
```

Partial beats wrong: if the pattern does not match, keep the full string in `business_address` and leave the parts empty.

## 4. Deduplicate with a deterministic key

```python
def key(lead: Lead) -> tuple:
    name = lead.business_name.casefold()
    if lead.email:
        return ("email", lead.email, name)
    return ("name_phone", name, re.sub(r"\D", "", lead.phone))
```

Dedupe *after* normalization, never before. Merge duplicates by keeping the record with the most non-empty fields.

## 5. Organize what you found

A clean list is still a list. Give every lead a state:

```
New → Qualified → Contacted → Replied → Won / Lost
```

Then work segments, not the whole list: "has email and never contacted", "has phone but no website", "opened but did not reply".

This is exactly what Leadora, an open-source lead generation CRM, does with its lead pool and kanban: filter server-side, bulk-move selected leads into a stage, drag cards between editable stages, and see email status badges on each card.

## 6. Keep it responsible

- Respect the site's terms and robots.txt; prefer official APIs where available.
- Rate limit politely and identify your client.
- Collect business contact data you need, not personal profiles.
- Honour opt-outs and know the outreach law for your region.

## Result

Raw listing → normalized record → deduped set → staged pipeline. The code above is deliberately boring; boring is what survives contact with real data.

If you want to see the full app around this pipeline, explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#python` `#webdev` `#opensource` `#tutorial`
