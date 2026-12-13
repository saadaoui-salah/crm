# Why I Built Another CRM: The Case for Self-Hosted Lead Generation

> **Platform:** Medium · **Audience:** freelancers, founders, small business
> owners · **Angle:** founder story, accessible · **Canonical:** none
> (Medium does not support canonical links for this use; publish as a distinct
> story, not a copy).
> **Product links:** 1.

There is no shortage of CRMs. So "I built another one" deserves an explanation.

I built Leadora because the CRM was never the missing piece for the people I was watching. The missing piece was the join between finding prospects and doing something with them.

## The three-tool shuffle

Watch a small agency or freelancer prospect for an afternoon:

1. A scraper (or a copied list, or a paid data tool) produces business names, phones, websites.
2. The list lands in a spreadsheet. Columns get added: status, notes, "email sent?", "follow up??".
3. Outreach happens in an inbox. Replies are remembered. Opens are invisible.

Now ask the simple question: "Which of these 400 businesses did we contact, who replied, and who deserves a second message?" Nobody can answer it from the spreadsheet. The information exists, but in three disconnected places and one person's memory.

## What I wanted instead

One place where a prospect is a single record that moves:

- **Collected** from a scraper run.
- **Filtered** ("has email", "restaurant", "no website yet").
- **Moved** into a pipeline stage.
- **Emailed** with a template and a tracked send.
- **Followed up** based on what actually happened.

That is a lead-generation CRM, not a sales CRM. Most CRMs assume a deal already exists and a human typed it in. Prospecting reality is thousands of half-messy records and a scraper that keeps producing more.

## Why open source and self-hosted

Three reasons, honestly:

1. **The data is sensitive.** Business contacts, email history and open events should not require shipping your pipeline into a subscription. Self-hosting means a database file you own.
2. **Scrapers are personal.** Everyone's sources differ. A registry-based runner lets you plug your own scripts in instead of waiting for an integration.
3. **Transparency matters when software sends email on your behalf.** You can read exactly what is stored and what gets sent.

## What it actually is today

A working local app: Django REST backend, React frontend, SQLite. A lead pool with filters, a kanban pipeline with editable stages, templates with placeholders, dry-run previews, paced bulk sending, open tracking and a signature editor. Scraper runs are monitored from a dedicated page.

It is also honest about what it is not: no authentication yet, SQLite only, no CSV import/export, no scheduled sequences. Those are roadmap items, not marketing bullet points.

## The uncomfortable part

Open source is slower than shipping a SaaS. You have to document, you have to make the setup work on someone else's machine, and you have to say no to features that do not fit the core.

But the feedback loop is better. A user who can read the code gives you a bug report with a file and a line number. A user who can self-host trusts you with their real pipeline data.

## What's next

The boring things first: auth, CSV import/export, PostgreSQL, screenshots. Then scheduled follow-ups and more scrapers.

If you prospect for a living: I'm building Leadora in public and would love to hear how you currently manage your prospects. If you write code: the repository is open and contributions are welcome.

GitHub: <https://github.com/saadaoui-salah/leadora>

*Salah Saadaoui is the founder of Leadora, an open-source lead generation CRM.*
