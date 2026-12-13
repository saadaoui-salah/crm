# Leadora – Keyword Research

> **Honesty note:** no search-volume, CPC or keyword-difficulty numbers are
> quoted anywhere in this file because none were measured in this workspace.
> Before prioritizing, validate every term in Google Keyword Planner, Ahrefs or
> Semrush. SERP observations below come from live web searches run on
> 2026-12-13 and are summarized, not copied.

## Method

1. Define the search intent of a person with a real lead-generation problem.
2. Group candidate queries into intent clusters per article.
3. Skim the live results for each cluster and note what already exists.
4. Choose the gap: what the dominant results do not cover well.
5. Map the gap to one article with one primary keyword.

Targeting rule: realistic, relevant long-tail terms beat head terms we cannot
serve ("CRM" is a losing battle; "how to organize business leads without a
spreadsheet" is winnable and attracts the right reader).

---

## Article 1 – How to Find Local Business Leads Using Google Maps

| Field | Value |
|---|---|
| Primary keyword | `find local business leads using google maps` |
| Secondary keywords | `google maps lead generation`, `local business prospecting`, `how to find local business leads`, `google maps scraper for leads`, `business leads by city`, `local lead list`, `prospect local businesses`, `google maps business data` |
| Search intent | Informational + workflow ("show me how to do this") |
| Target audience | Freelancers, web agencies, local marketing businesses |
| Related questions | How do I find local businesses to pitch? Can I export Google Maps results? How do I get emails from Google Maps? How do I avoid duplicates in a lead list? Is scraping Google Maps legal? |

**SERP observation (2026-12-13):** the first page is dominated by lead-finder
tool vendors and agency landing pages, most of which funnel to their product.

**Content gap:** a tool-agnostic, honest workflow that covers data quality,
deduplication, responsible collection and how to organize the results (the
parts a tool pitch skips). Leadora can appear as one self-hosted option, not
the hero.

---

## Article 2 – Why I Built an Open-Source CRM for Lead Generation

| Field | Value |
|---|---|
| Primary keyword | `open source crm for lead generation` |
| Secondary keywords | `open source lead management software`, `self hosted crm`, `why build an open source crm`, `django react crm`, `lead generation crm open source`, `crm for freelancers`, `self hosted lead generation tool` |
| Search intent | Informational / evaluative (people comparing open-source options or curious about the build story) |
| Target audience | Developers, founders, open-source enthusiasts |
| Related questions | What is the best open-source CRM? Is there a free CRM for lead generation? Can I self-host a CRM? Why would someone build another CRM? |

**SERP observation (2026-12-13):** results mix "best open-source CRM" listicles
with GitHub repositories; few explain the design trade-offs of a self-hosted
lead-gen CRM built around scraping + outreach.

**Content gap:** a first-person engineering rationale grounded in the actual
architecture (Django + React + SQLite, external scraper runner, no auth yet),
with honest limitations and a contribution path. Note: the "best open-source
CRM" comparison topic is deliberately *not* one of the five articles.

---

## Article 3 – How to Manage Business Leads Without Spreadsheets

| Field | Value |
|---|---|
| Primary keyword | `how to manage business leads without spreadsheets` |
| Secondary keywords | `lead management for small business`, `organize business leads`, `sales pipeline stages`, `kanban crm`, `lead follow up process`, `replace excel crm`, `prospect tracking`, `small agency lead management` |
| Search intent | Informational + commercial investigation (looking for a better system) |
| Target audience | Freelancers, agencies, small businesses |
| Related questions | When should I move off Excel for lead management? What stages should my pipeline have? How do I track follow-ups? What should a lead record contain? |

**SERP observation (2026-12-13):** not re-queried live; typical results are CRM
vendor listicles and template downloads.

**Content gap:** a practical, vendor-neutral migration guide from spreadsheet
to pipeline with real stage design, record hygiene and a follow-up workflow,
ending with an honest look at a self-hosted kanban option.

---

## Article 4 – How to Build a Web Scraper That Collects Structured Business Data

| Field | Value |
|---|---|
| Primary keyword | `web scraper for business data python` |
| Secondary keywords | `structured data scraping`, `scrapy business listings`, `normalize scraped data`, `deduplicate scraped records`, `python web scraping pipeline`, `data validation scraping`, `scraper output json`, `lead data normalization` |
| Search intent | Informational / technical tutorial |
| Target audience | Python developers, web-scraping engineers |
| Related questions | How do I structure scraper output? Should I normalize data in the scraper or the database? How do I dedupe records from multiple sources? How do I handle scraper errors? How do I respect robots.txt? |

**SERP observation (2026-12-13):** not re-queried live; this space is saturated
with beginner Scrapy tutorials that stop at "extract the title".

**Content gap:** the production concerns: a stable record contract,
normalization, dedupe keys, per-record error isolation, partial output, rate
limiting and responsible scraping. Code examples are generic Python and stand
alone.

---

## Article 5 – How to Automate Email Outreach for Your Sales Pipeline

| Field | Value |
|---|---|
| Primary keyword | `automate email outreach` |
| Secondary keywords | `email outreach workflow`, `sales pipeline email template`, `bulk email personalization`, `email signature for outreach`, `follow up email sequence`, `email deliverability basics`, `cold email compliance`, `dry run email campaign` |
| Search intent | Informational + workflow |
| Target audience | Freelancers, agencies, sales professionals |
| Related questions | How do I automate cold email without spamming? How many emails can I send per day from Gmail? How do I personalize at scale? What does an email tracking pixel do? Do I need consent before emailing businesses? |

**SERP observation (2026-12-13):** dominated by "best cold email tools"
listicles and product comparison pages.

**Content gap:** a workflow-first guide: organize prospects → write → preview
(dry run) → pace → follow up → measure, plus deliverability and compliance
basics. Product mentions are limited to what Leadora actually implements.

---

## Cross-cutting clusters (later calendar slots, not in the first five)

| Cluster | Example queries | Fits |
|---|---|---|
| Scraper architecture | `modular web scraper architecture`, `scraper registry pattern` | Hashnode/HackerNoon |
| Data quality | `data normalization for leads`, `deduplicate business records` | DEV/In Plain English |
| Self-hosting | `self hosted crm docker`, `local first crm` | Hashnode/Reddit r/selfhosted |
| Agency workflows | `prospecting workflow for agencies`, `client lead list` | Medium/official blog |
| Open-source building | `open source side project lessons`, `indie hacker crm` | Indie Hackers |

## Tracking

Every keyword gets a row in a tracking sheet with: article, platform, URL,
publish date, impressions, clicks, average position, and a monthly note.
Revisit after 30 days; rewrite titles that get impressions but no clicks.
