# I'm building an open-source lead-gen CRM in public – what would you actually use it for?

> **Platform:** Indie Hackers · **Angle:** building in public / validation ·
> **Rules:** genuine discussion post, no link drop in the body (put the repo in
> a comment if asked). **Status:** ready to post as-is.

Hey IH,

I'm building Leadora, an open-source lead generation CRM. I'm posting early on purpose: I would rather shape it around real workflows than guess.

**The problem I'm attacking:** prospecting for small agencies lives in three disconnected tools - a scraper producing business lists, a spreadsheet tracking them, and an inbox where outreach happens. Nobody can answer "did we contact this place, and what happened?" without opening all three.

**What exists today (honestly):**

- A Django REST API + React UI, SQLite, self-hosted, MIT.
- A lead pool with filters (category, has email/website/phone, search).
- A kanban pipeline with editable stages.
- A scraper runner that executes external scraper scripts and shows run status/logs.
- Templated bulk email with a dry-run preview, pacing and open tracking.
- A signature editor.

**What doesn't exist yet:** authentication, multi-user, CSV import/export, PostgreSQL, scheduled sequences, screenshots. All roadmap.

**What I keep going back and forth on:**

1. **Who is it for first?** A solo freelancer prospecting their own clients, or a 2–5 person agency where two people share the pipeline? The second needs auth; the first doesn't care.
2. **What's the killer workflow?** "Scrape → filter → pipeline → email" in one place is the thesis. But maybe the real pain is just the middle: cleaning and organizing a giant messy list.
3. **Import.** Is CSV import the feature that makes it usable for you, or do you live in an API anyway?

If you prospect for clients, I'd love to know: what does your current process look like, and what's the most annoying step? Not looking for stars - looking for the workflow you'd actually use.

I'll answer every comment with specifics.
