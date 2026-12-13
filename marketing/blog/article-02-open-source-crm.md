# Why I Built an Open-Source CRM for Lead Generation

## SEO package

- **SEO title:** Why I Built an Open-Source CRM for Lead Generation (And What It Does)
- **Meta description:** The story behind Leadora, an open-source lead generation CRM built with Django, React and SQLite: the problem, the architecture, what works today, what's still missing, and how to contribute.
- **URL slug:** `why-i-built-an-open-source-crm-for-lead-generation`
- **Primary keyword:** open source crm for lead generation
- **Secondary keywords:** open source lead management software, self hosted crm, django react crm, crm for freelancers, lead generation crm open source
- **Search intent:** Informational / evaluative
- **Target audience:** Developers, founders, open-source enthusiasts
- **Reading time:** ~9 minutes
- **Outline:**
  1. The problem: prospecting lives in three disconnected tools
  2. Why another CRM?
  3. Why open source and self-hosted?
  4. What Leadora actually is (architecture)
  5. What exists today
  6. What does not exist yet
  7. Deliberate trade-offs
  8. How developers can contribute
  9. What's next
  10. FAQ

---

Almost every small agency's prospecting stack looks the same: a scraper or a lead database that produces a file, a spreadsheet where the leads are tracked, and an email client where the outreach gets lost. Three tools, three copies of the same business name, and no single place where you can answer "did we ever contact this bakery, and what happened?"

Leadora is my attempt to put those three jobs into one self-hosted application: **collect prospects, organize them on a pipeline, and reach out with tracked email**. It is open source (MIT) and built to run on your own machine. This post explains the problem, the architecture, what works today, what does not, and how to contribute.

## The problem: prospecting lives in three disconnected tools

The workflow that motivated the project is the one described in the repository's own README:

- A **scraper** produces business data (names, categories, addresses, phones, websites).
- A **spreadsheet** holds the list, with ad-hoc columns for status and notes.
- A **mail client** sends the messages, where opens and replies disappear into an inbox.

The failure modes are predictable:

1. **Duplicates everywhere.** The same business appears three times with two spellings.
2. **No state.** A spreadsheet cell called "contacted" does not know who replied or who opened.
3. **Lost follow-ups.** Nothing tells you which prospects were contacted two weeks ago and deserve a second message.
4. **No filterable pool.** "All restaurants with a website but no email" is a pivot table away, and pivot tables are where momentum goes to die.

A CRM is supposed to fix this, but most CRMs start at "a deal exists" and assume a human typed it in. They are not built around the reality of prospecting: thousands of imported records, contact fields that are half-empty, and a scraper that produces the raw material.

## Why another CRM?

Because the gap I kept hitting was not "another place to store contacts". It was the join between **discovery** and **management**:

- Discovery tools produce lists and stop there.
- CRMs assume the list already exists and is clean.
- Outreach tools assume the CRM already has stages and owners.

Leadora is a lead-generation CRM: the lead pool, the pipeline and the email sender are the same system, sharing the same records. A scraped prospect and a "customer" are the same row, moving through stages you define.

## Why open source and self-hosted?

Three honest reasons:

1. **Prospecting data is sensitive.** Business contact data, email history and open-tracking events should not require uploading your pipeline to a subscription service. Leadora runs locally with a SQLite database file you own and can back up.
2. **Extensibility beats a feature list.** Scrapers differ per person and per source. A registry-based scraper runner lets you plug in your own scripts instead of waiting for a vendor to integrate your data source.
3. **Transparency.** You can read the code that decides who gets emailed, how errors are handled, and what is stored. That matters for a tool that sends messages on your behalf.

## What Leadora actually is

Two processes talk over a JSON REST API; all state lives in SQLite.

```
React 19 SPA (Vite, TypeScript, Tailwind, dnd-kit)
        │  fetch JSON
        ▼
Django 6 + Django REST Framework  ──►  SQLite (db.sqlite3)
        │
        ├─ background threads: bulk email jobs, scraper subprocess monitor
        ├─ Gmail API (OAuth2) or SMTP
        └─ external scraper scripts (SCRAPERS_DIR)
```

The backend is a single Django app, `leads`, with models for `Stage`, `Lead`, `EmailTemplate`, `EmailSignature` and `ScraperRun`. The API surface is documented in `docs/API.md`: leads, stages, email templates, bulk send, tracking pixel, signature settings, scrapers. The frontend is a React SPA with routes for the pipeline, scrapers, emails, lead pool, signatures and templates.

Three design choices are worth calling out:

- **Stages are rows, not columns.** The kanban stages are database records, so users can create, rename, recolor, reorder and delete them. A stage that still holds leads cannot be deleted.
- **Scrapers are subprocesses, not imports.** The runner validates arguments against a registry spec, launches `python …` from an external directory, and captures stdout into a rolling log tail. A broken scraper cannot crash the API.
- **Email sending is a job.** A bulk send returns immediately with a job id; the frontend polls progress. Each send gets a tracking token, and the per-lead pixel records opens.

## What exists today

Implemented and tested in the repository:

- Lead pool with server-side pagination and filters (category, has email/website/phone, search).
- Kanban pipeline with drag-and-drop, per-column pagination, and editable stages.
- Bulk move from pool to stage.
- Email templates with placeholders (`[Company Name]`, `[First Name]`, `[Website]`, `[Email]`, `[Phone]`, `[Business Category]`, `[Address]`).
- Dry-run previews, eligibility checks and bulk send with configurable delay.
- Open tracking, per-lead email status, and a signature editor with uploads.
- Scraper runner with run history, stop control and log tails.
- Docker Compose setup and CI for backend and frontend.
- A documented API and an MIT license.

That is a working local application, not a landing page.

## What does not exist yet

I would rather be explicit than let a reader discover these later:

- **No authentication or multi-user support.** The API is open; it must stay bound to localhost or sit behind a protective proxy.
- **SQLite only.** PostgreSQL support is planned, not implemented.
- **No CSV import/export in the UI.** Data enters through the API or scraper output.
- **No scheduled campaigns or multi-step sequences.** The pipeline stages are the follow-up state machine.
- **Scraper scripts are external.** A fresh clone ships the runner and registry, not the spiders.
- **No checked-in screenshots or demo video yet.**
- **Open tracking needs a public tracking base URL.** The localhost default only works for test sends to yourself.

These are the real limits of the current version. Roadmap items are ideas, not commitments.

## Deliberate trade-offs

- **SQLite over PostgreSQL (for now):** zero setup, a single file, easy backup, and a 20-second busy timeout so background email/scraper writes do not collide with API writes. The cost is concurrency headroom, which a single-user local app does not need yet.
- **No auth (for now):** it keeps local setup trivial. The cost is that the app trusts anything that can reach it, which is why the docs insist on localhost binding.
- **In-memory send jobs:** progress is simple and fast, but jobs do not survive a backend restart.
- **External scraper directory:** keeps the CRM lean and lets scraper code be its own project with its own dependencies.

## How developers can contribute

The repository has `CONTRIBUTING.md`, issue templates (bug, feature, new scraper), a PR template, and a code of conduct. Useful entry points:

- **New scraper integrations.** Write a standalone script, register its `args_spec`, open a "new scraper" issue with a sample run.
- **CSV import/export.** A planned, well-scoped feature that many users would feel immediately.
- **PostgreSQL support.** A settings/database-layer change with real test work.
- **UI polish and accessibility.** The frontend uses shadcn-style Radix components; small improvements are welcome.
- **Documentation.** If a step confused you during setup, that is a doc bug.

Before a PR: run the backend test suite and the frontend build; keep one concern per PR. The repo's README and `docs/` explain the rest.

## What's next

Near-term, I want the boring-but-vital things: authentication, CSV import/export, PostgreSQL, and real screenshots/demo material. After that, scheduled follow-up sequences and more scraper integrations.

If you run a small agency or freelance business and this workflow sounds familiar, I would genuinely like to know how you handle it today. And if you are a developer who likes Django, React, or scraping, the repository is open: **explore the Leadora repository and contribute to the project** at <https://github.com/saadaoui-salah/leadora>.

## FAQ

**Is Leadora free?**
Yes, MIT licensed. Self-hosted, no subscription.

**Do I need Google Maps API access?**
No. Scrapers are external scripts; you choose your sources. The registry ships with a Google Maps entry that points at the external scrapers project.

**Can I use it for my agency?**
That is the target audience, but read the limitations first: no auth/multi-user yet, SQLite only, no scheduled sequences.

**Does it work on macOS/Linux?**
Yes, but the default scraper and Gmail token paths are Windows-flavoured; set `SCRAPERS_DIR` and `GMAIL_SEND_TOKEN_PATH` to your own paths.

**Can I contribute content or docs?**
Yes. Documentation fixes and marketing-ready screenshots are listed as wanted contributions.

---

## Suggested images

| # | Where | Concept | Suggested prompt | Alt text |
|---|---|---|---|---|
| 1 | Hero | Three disconnected tools converging | "Editorial flat illustration: a spreadsheet, a scraper gear and an envelope drifting apart, then merging into one green app window, dark forest background, mint accents, no text" | Prospecting tools converging into one CRM |
| 2 | Architecture | System diagram | Build a real Mermaid diagram from the architecture section (no AI image needed) | Leadora architecture: React SPA, Django API, SQLite, background jobs |
| 3 | Features | Real screenshots | Pipeline and lead pool from the running app | Leadora kanban pipeline and lead pool |
| 4 | Roadmap | Roadmap visual | "Minimal roadmap line graphic, green check marks for implemented items and hollow circles for planned ones, no text" | Leadora roadmap: implemented versus planned features |

## Internal links

- `/blog/how-to-find-local-business-leads-google-maps` (Article 1)
- `/blog/how-to-manage-business-leads-without-spreadsheets` (Article 3)
- `/blog/how-to-build-a-web-scraper-that-collects-structured-business-data` (Article 4)
- `/blog/how-to-automate-email-outreach-for-your-sales-pipeline` (Article 5)
- GitHub: <https://github.com/saadaoui-salah/leadora>

## External sources

- Django: <https://docs.djangoproject.com/>
- Django REST Framework: <https://www.django-rest-framework.org/>
- React: <https://react.dev/>
- dnd-kit: <https://dndkit.com/>
- SQLite: <https://sqlite.org/>
- Docker Compose: <https://docs.docker.com/compose/>

## CTA

**Explore the Leadora repository and contribute to the project** → <https://github.com/saadaoui-salah/leadora>
