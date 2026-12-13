---
name: New scraper
about: Request or propose a new lead scraper for the runner
labels: scraper
---

## Scraper name

<!-- e.g. "Acme Directory" — shown as the card on /scrapers -->

## Source site

<!-- URL / site the scraper reads, and what data is available there -->

## Arguments

<!-- Args for the run form (args_spec). One per line: name — label — default — required? -->

-
-

## Output format

- [ ] JSON
- [ ] CSV
- [ ] JSON Lines

<!-- Which Lead fields will it populate? Must cover contact_name and
business_name; list the mapping if it differs from the source fields -->

## Expected volume

<!-- Rough number of leads per run, update frequency -->

## Test run evidence

<!-- Required: paste a real run from /scrapers or the terminal -->

- Exit code:
- Log tail / output:

```
SUMMARY total=… errors=… out=…
```

- Sample output record:

```json
{ "contact_name": "…", "business_name": "…", "email": "…" }
```

## Notes

<!-- Rate-limiting behavior, robots.txt handling, known limitations -->
