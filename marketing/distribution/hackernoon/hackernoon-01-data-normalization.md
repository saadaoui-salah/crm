# Why Data Normalization Decides Whether Your Lead Generation Works

> **Platform:** HackerNoon · **Audience:** technology professionals, founders,
> engineers · **Angle:** original engineering insight · **Canonical (planned):**
> `https://leadora.com/blog/how-to-build-a-web-scraper-that-collects-structured-business-data`
> **Product links:** 1.
>
> HackerNoon editorial note: check current submission requirements before
> publishing; this draft is formatted as an original opinion/engineering story.

Every lead-gen project demos well on the first 100 rows. The demo is a table of business names with some emails. It looks like a product.

Then real data arrives: 15,000 rows from a scraper that ran across three cities. The same bakery appears four times, two phone formats, one website with a tracking parameter, a category field containing both "Cafe" and "café", and 800 emails that look valid but are `mailto:null@null`.

At that point the bottleneck is not the scraper, the CRM UI or the email sender. It is normalization: the unglamorous layer that decides whether every other feature can trust a row.

## Duplicates are a data-model problem

Most teams try to fix duplicates in the UI ("merge" button) or in the scraper (a `set()` of names). Both are too late or too weak.

A duplicate is defined by a key. If the key is computed from unnormalized values, it is wrong:

```
"Doe Bakery"  + "info@doebakery.com"
"doe bakery"  + "INFO@DoeBakery.com "
"Doe Bakery " + "mailto:info@doebakery.com"
```

Three rows, one business. Normalize first (trim, collapse spaces, casefold names, lowercase emails, strip `mailto:`), then key:

```python
(email.lower(), business_name.casefold())
```

No merge button can undo a key that was computed too early.

## Categories are a filter in disguise

The category field looks like free text. It is not: it drives segmentation. In a CRM, the category filter dropdown is usually built from the distinct values in the database. If the scraper emits `Restaurant`, `restaurant`, `Restaurants` and `Food & Drink`, the dropdown has four entries for one concept and every count is wrong.

The fix is one mapping dictionary at the ingestion boundary, reviewed like code:

```python
CATEGORY_MAP = {"Restaurant": "restaurant", "Diner": "restaurant", "Cafe": "cafe"}
```

Boring, centralized, testable. The alternative is a data cleanup project every quarter.

## Addresses: partial beats wrong

Splitting `"12 Main St, Austin, TX 78701, USA"` into street/city/region/postal/country is easy until it is not: PO boxes, apartment numbers, countries where the postal code comes before the city, addresses with commas inside the street name.

The rule I use: attempt the split, validate the result, and fall back to keeping the full string in the address field with empty parts. A wrong city is worse than an unsplit address, because it silently breaks geographic filters.

## Normalization is a contract, not a script

The durable version of this work is a documented record contract:

- Field names and types grouped by meaning (contact / business / system).
- One sentinel for unknown (`""`), consistently.
- Explicit normalization rules per field.
- Dedupe keys written down.
- Validation at the API boundary, not only in the database.

Once the contract exists, scrapers, importers, the UI and exports all agree. When a new source appears, it maps to the contract instead of inventing fields.

## What it buys you

- Filters that return the truth ("all restaurants in Austin with email").
- Templates that do not render "Hi there" for every recipient whose contact name was really the business name (or worse, "Hi Doe Bakery!").
- Email eligibility that does not waste sends on invalid or duplicate addresses.
- Exports that another tool can actually read.
- Migrations you can trust, because every field has a meaning.

The scraper gets the attention. Normalization gets the results.

## The Leadora context

Leadora is an open-source lead generation CRM (Django, React, SQLite, MIT) built around this idea: a lead pool with a documented contract, server-side filters, a kanban pipeline, and templated outreach with eligibility checks. Its v2 refactor even removed fields that were not earning their keep (rating, budget, notes, source) and remapped existing rows instead of dropping them.

If you are working on the same class of problem, explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#data-engineering` `#web-scraping` `#lead-generation` `#open-source`
