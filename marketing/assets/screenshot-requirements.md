# Screenshot Requirements

> Never fabricate a product screenshot. The repository has **no screenshots
> checked in yet**; the README lists planned filenames under
> `docs/assets/screenshots/`. Capture these from the running app and commit
> them there before publishing articles that reference them.

## Required real screenshots

| # | Filename | Page | What it must show | Used in |
|---|---|---|---|---|
| 1 | `pipeline.png` | `/pipeline` | Kanban columns with several stage colors, lead cards with email status badges, filters visible | Articles 2, 3; Medium pipeline; Indie Hackers intro |
| 2 | `lead-pool.png` | `/leads` | Filter bar (category, has email/website/phone, search), paginated table, selection checkboxes, bulk-move control | Articles 1, 3; DEV pipeline post |
| 3 | `lead-form.png` | Lead create/edit dialog | Contact and business fields grouped | Article 3 |
| 4 | `scrapers.png` | `/scrapers` | Scraper card with argument form, run history table, status badges | Articles 1, 2, 4; Hashnode scraper post |
| 5 | `scraper-run-log.png` | Scraper run detail | Status, exit code and log tail | Article 4; DEV error-handling post |
| 6 | `email-campaign.png` | `/emails` | Template selection, dry-run preview panel, progress bar of a send job | Article 5; Medium outreach |
| 7 | `email-dry-run.png` | `/emails` dry run | Eligibility summary and rendered preview | Article 5; DEV bulk-email post |
| 8 | `signature.png` | `/signatures` | Settings fields, upload controls and live HTML preview card | Article 5 |
| 9 | `templates.png` | `/templates` | Template list with placeholders in the body | Article 5 |

## Capture rules

- Run the app locally (`docker compose up --build`) with **demo data**, not real
  contact data.
- Browser window 1440×900, light theme unless the page is dark by design.
- Hide bookmarks/extensions; no personal email, tokens or real leads visible.
- Crop to the app, keep the sidebar if it adds context.
- PNG, full resolution, filenames exactly as above.
- Add a short caption in the article: "The Leadora pipeline page."

## When a screenshot is not available

1. Use a diagram (see `image-prompts.md`), or
2. Write the description in prose and add a note:
   `> 📷 Screenshot placeholder: pipeline.png – capture from the running app.`

Never describe a screenshot as if it exists, and never generate a fake UI image.

## Data hygiene

The SQLite database contains real contact data in the working copy. Screenshots
must use seeded demo data and must not show real emails, addresses or names.
