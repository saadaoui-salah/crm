# A Data Contract for Business Leads (and Why It Beats a Giant JSON Blob)

> **Platform:** Hashnode · **Audience:** Python/backend engineers · **Angle:**
> data structure decisions · **Canonical (planned):**
> `https://leadora.com/blog/how-to-build-a-web-scraper-that-collects-structured-business-data`
> **Product links:** 1.

Every lead-generation project starts with `{"data": {...}}` and ends with a migration. Here is the contract I use in Leadora and the reasoning behind each part.

## Split by meaning, not by source

The Lead model has three groups:

```python
# Contact - who you talk to
contact_name, job_title, email, phone, contact_type

# Business - who they are
business_name, company_name, website, business_category,
description, company_size, business_address,
city, state_region, country, postal_code

# System - what happened
stage, order, email_sent, email_seen, email_sent_at,
email_last_template, email_last_error, tracking fields
```

Why it matters: filters, templates and exports all cut across these groups. "All bakeries in Austin with an email" is a business-group filter plus a contact-group condition. If your fields are named after the scraper that found them (`gmaps_title`, `yelp_phone`), you cannot write that query without a mapping layer forever.

## Required vs optional is a product decision

- `contact_name` is required. When no person is known, use the business name. Never invent a human.
- `business_name` is required in spirit (the serializer may allow blank, but importers should set it).
- Every other field is optional and defaults to `""`, not `null`. Empty string means "unknown"; null means "not applicable". Pick one and stay consistent.

## Normalize at the boundary

The database should receive clean values:

| Field | Rule |
|---|---|
| `email` | lowercase, trimmed, validated; invalid → `""` (keep the lead) |
| `website` | bare origin, `https://` scheme, no tracking params |
| `phone` | digits + separators, max 50 |
| address | split into parts when reliable, else keep full string in `business_address` |
| `business_category` | mapped through one dictionary to canonical values |

The category mapping is not cosmetic: the category filter dropdown is built from the distinct values in the database. One spelling per category or the filter becomes soup.

## Dedupe is a schema concern

You cannot dedupe what you did not normalize. The keys I use:

```python
(email.lower(), business_name.casefold())         # when email exists
(business_name.casefold(), phone_digits)           # otherwise
website_domain                                     # always as a merge signal
```

Casefold, not lower, for names; strip `mailto:` and whitespace from emails; normalize domains before comparing. Then decide policy: keep the richest record, the newest, or merge fields.

## The migration lesson

In Leadora's v2 refactor I removed fields that were not earning their keep: rating, review count, budget, project type, priority, notes, due date, and a string `stage` that became a foreign key to a `Stage` table. The migration remapped existing rows instead of dropping data.

The lesson: every field you add is a promise to maintain it in scrapers, serializers, forms, filters, exports and migrations. Fewer, sharper fields age better.

## Validate in the serializer, not only in the model

Django model `clean()` is not called on `save()`. If you rely on it alone, the API will happily store invalid data. Validate in the DRF serializer (and keep model validation for admin/shell paths). Error messages should name the field.

## Checklist

- [ ] Fields grouped by meaning with stable names
- [ ] One sentinel for unknown (`""`)
- [ ] Normalization at ingestion
- [ ] Canonical category dictionary
- [ ] Documented dedupe keys
- [ ] Serializer validation with field-level errors
- [ ] Migration path for every rename

If this is the kind of problem you like, explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#python` `#django` `#dataengineering` `#opensource`
