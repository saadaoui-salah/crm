# Leadora – Organic Content Marketing Strategy

> Companion to `project-profile.md` (verified facts) and
> `keyword-research.md` / `content-calendar.md`. All product claims in this
> strategy are limited to what the repository implements today.

## 1. Positioning

**Tagline:** Find Leads. Manage Prospects. Grow Your Business.

**One-line positioning:** Leadora is an open-source lead generation CRM that
combines prospect discovery, lead management and email outreach automation in
one self-hosted app.

**Category:** open-source CRM for lead generation and prospecting.

**Differentiators we can honestly claim:**
- Self-hosted and local-first: the database is a SQLite file on your machine.
- One workflow from discovery to outreach: scraper runner → lead pool → kanban
  pipeline → templated email with tracking.
- Extensible by design: scraper definitions live in a registry; scripts are
  external and run as subprocesses.
- Developer-friendly: Django REST API + React SPA, MIT license, documented API.

**What we do not claim:** the fastest, the most secure, the best-rated, an
all-in-one AI platform, enterprise readiness, or any customer result.

## 2. Audiences and their jobs-to-be-done

| Audience | Real problem | Leadora angle | Content that serves them |
|---|---|---|---|
| **Freelancers & agencies** (A) | Finding local prospects, keeping lists organized, tracking who was contacted | Discovery + pipeline + outreach in one self-hosted tool | Workflow tutorials, spreadsheet-replacement guides, local prospecting |
| **Developers & OSS contributors** (B) | Building reusable scrapers, normalizing multi-source data, dedupe, extensible CRM design | Registry-based scraper runner, clear data contract, documented architecture | Engineering deep-dives, scraper tutorials, contribution guides |
| **Founders & small businesses** (C) | Managing prospects in spreadsheets; consistent follow-up; pipeline discipline | Kanban stages as the follow-up state machine; templates; tracking | Business-process articles, founder build-in-public posts, discussions |

Secondary audience: open-source enthusiasts and GitHub visitors evaluating a
Django/React CRM they could run locally or contribute to.

## 3. Funnel and content roles

```
Awareness  → educational SEO articles + HackerNoon/Hashnode/DEV posts + Reddit discussions
Interest   → Indie Hackers build-in-public updates, Medium founder stories, guest posts
Evaluation → official blog tutorials with real workflow screenshots, docs, GitHub README
Adoption   → one contextual CTA per article: install, try, or contribute
```

Rules:
- Every article must be useful if the reader never touches Leadora.
- One contextual CTA per article, no repeated star requests.
- Product mentions stay illustrative, never the point of the article.
- Roadmap items are always labelled "planned".

## 4. Platform strategy and individual angles

This mirrors the brief exactly. Each platform gets a different title,
introduction, structure, depth and CTA.

### A. Leadora official blog – https://leadora.com/blog (highest priority)
- **Angle:** SEO-focused educational content and product documentation.
- **Audience:** freelancers, agencies, small businesses, developers.
- **Role:** canonical home of every original article; all syndication points
  here (canonical URL when the platform supports it).
- **Cadence:** one substantial original article per week.
- **Format:** full SEO package (title, meta, slug, keywords, outline, images,
  internal links, sources, CTA).

### B. Hashnode – https://hashnode.com/
- **Angle:** developer tutorials, engineering decisions, building in public.
- **Audience:** Python developers, backend engineers, web developers, OSS
  enthusiasts.
- **Publication prepared:** `leadora.hashnode.dev` (account `@leadora`).
- **Format:** technical, detailed, code examples, architecture reasoning.
- **Cadence:** every other week, canonical URL pointing to the blog article.

### C. DEV Community – https://dev.to/
- **Angle:** practical technical tutorials and problem solving.
- **Audience:** software developers, Python developers, web-scraping engineers.
- **Account prepared:** `salahsaadaoui` on dev.to.
- **Format:** step-by-step tutorials with code, diagrams, screenshots; value
  even if the reader never uses Leadora.
- **Cadence:** every other week (alternating with Hashnode).

### D. Medium – https://medium.com/
- **Angle:** founder stories, business problems, product development.
- **Audience:** freelancers, entrepreneurs, founders, developers, small
  business owners.
- **Format:** accessible, story-driven, conversational, less technical.
- **Cadence:** every other week, distinct article (not a copy of the blog post).

### E. HackerNoon – https://hackernoon.com/
- **Angle:** original engineering stories and technical insights.
- **Audience:** technology professionals, founders, developers, engineers.
- **Format:** detailed, insightful, technically accurate, diagrams.
- **Cadence:** when a topic genuinely fits (max 1–2 per month); check editorial
  requirements before submitting.

### F. In Plain English – https://plainenglish.io/
- **Angle:** educational programming tutorials.
- **Audience:** Python developers, software engineers, technical learners.
- **Format:** step-by-step, code, explanations.
- **Cadence:** when a tutorial fits (1–2 per month); publication review applies.
  Verified policy: author account, then editorial approval; paid guest-post
  options exist via dotdotPR/Circuit (see `guest-pitches/in-plain-english.md`).

### G. Indie Hackers – https://www.indiehackers.com/
- **Angle:** building in public, validating the idea, founder experience.
- **Audience:** indie hackers, bootstrapped founders, solo developers.
- **Format:** honest discussion posts with real progress, questions and
  trade-offs; never copied articles.
- **Cadence:** one founder update per week.

### H. HubSpot Blog – https://blog.hubspot.com/ (guest-post pitching)
- **Angle:** sales education, lead management, business workflows.
- **Audience:** sales professionals, marketing teams, agencies, SMBs.
- **Policy (verified 2026-12-13):** accepts pitches through its editorial
  guidelines; no guaranteed placement; one company link max; published articles
  stay exclusive to HubSpot. See `guest-pitches/hubspot.md`.

### I. Close Blog – https://www.close.com/blog (guest-post pitching)
- **Angle:** CRM workflows, sales productivity, prospect management.
- **Audience:** sales teams, small businesses, agencies, founders.
- **Policy:** no public guest-post program was found during research; treat as
  an aspirational editorial target. See `guest-pitches/close.md`.

### J. Apollo Blog – https://www.apollo.io/blog (guest-post pitching)
- **Angle:** B2B prospecting, sales operations, lead generation.
- **Audience:** B2B sales teams, sales professionals, agencies, business
  developers.
- **Policy:** no public contributor program was found during research; treat as
  an aspirational editorial target. See `guest-pitches/apollo.md`.

### K. Sales Hacker – https://www.saleshacker.com/ (editorial pitching)
- **Angle:** sales productivity, prospecting, sales operations.
- **Audience:** sales professionals, sales managers, revenue teams.
- **Policy:** the site returned an access error during research and no current
  contributor policy could be verified; treat as an aspirational editorial
  target until confirmed. See `guest-pitches/sales-hacker.md`.

### Reddit (community distribution, not a publishing platform)
- Use as community-specific discussions, not link drops.
- Candidate subreddits by topic: r/webscraping, r/Python, r/django,
  r/smallbusiness, r/freelance, r/SaaS, r/selfhosted, r/opensource.
- Read each subreddit's rules before posting; many restrict self-promotion.
- Cadence: 1–2 discussions per week, always genuinely useful first.

## 5. Red lines (brand voice and compliance)

**Voice:** human, clear, specific, educational, technically accurate,
transparent. Professional but not corporate.

**Never:** generic AI marketing language, fake statistics, invented features,
aggressive selling, repeated star requests, keyword stuffing, testimonials
that do not exist.

**Web scraping content:** discuss public business data, rate limiting,
robots.txt, terms of service, privacy and data minimisation; never suggest
bypassing access controls or circumventing protections.

**Email outreach content:** discuss consent, anti-spam law (CAN-SPAM, GDPR),
sender reputation and deliverability; never encourage bulk unsolicited
messaging. Always add "not legal advice" when discussing law.

**No fabricated comparisons** between Leadora and other products.

## 6. Measurement plan

Track in a simple sheet (source column mandatory). Review weekly; decide monthly.

### SEO
- Organic impressions, clicks, average position (Search Console).
- Queries ranking 1–10 and 11–20 (opportunity list).
- Organic visitors and top landing pages (analytics).
- Indexed pages; canonical status of syndicated copies.

### Product adoption (the real goal)
- GitHub repository visitors, stars and forks (context, not the goal).
- New contributors (issues, PRs, discussions).
- Demo/site visits; install attempts (release downloads, clone traffic proxy).
- Actual users where measurable: installs reported, feedback emails, issues
  describing real use.
- Qualitative: "I tried it and X broke" is worth more than a star.

### Content performance
- Views, read ratio, referral traffic per platform.
- Comments and replies (especially Indie Hackers / Reddit).
- Backlinks (Search Console links report).
- Newsletter or community signups if offered later.

### Business outcomes
- Qualified leads and inbound conversations.
- User feedback items and feature requests.
- Potential customers / agencies who want onboarding help.
- Product adoption signals: repeat users, deployments, contributed scrapers.

**Rule:** impressions and stars are never reported as users. Report a
three-line summary each month: reach → intent → adoption.

## 7. Publishing operations

1. Write on the blog (canonical).
2. Publish the blog post.
3. Adapt per platform (never paste the same promo).
4. Add canonical URL where supported; otherwise write a distinct piece.
5. Log the publish in the calendar with URL and status.
6. Reply to comments for the first week.
7. Update the article when the product changes.

## 8. 90-day priorities

1. Ship the five original articles and the platform adaptations in the calendar.
2. Get early feedback from Indie Hackers and Reddit discussions before scaling.
3. Land one guest post (In Plain English or HubSpot pitch) after the first month.
4. Measure: if one topic brings repository visits but no installs, revise the CTA,
   not the whole strategy.
