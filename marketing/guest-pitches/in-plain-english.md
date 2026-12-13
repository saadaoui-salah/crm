# Guest-post pitch – In Plain English

1. **Publication name:** In Plain English (plainenglish.io).
2. **Website URL:** https://plainenglish.io/
3. **Target audience:** Python developers, software engineers, technical learners, aspiring and experienced developers.
4. **Relevant content categories (verified on plainenglish.io/write-for-us, 2026-12-13):** JavaScript/TypeScript/React/Node and frontend; Python, data science, ML; AWS/cloud/DevOps; AI tooling; APIs, databases, backend; developer career and productivity.

5. **Current submission policy (researched 2026-12-13):**
   - Free author account via Google or GitHub; complete your profile; read the Style Guide.
   - **Publishing is enabled only after editorial approval** (the dashboard shows this explicitly).
   - Articles are submitted from the dashboard; the editorial team reviews for quality and fit.
   - Preferred length: **1,000+ words, 1,500+ is better for depth**.
   - Content must be original and useful, programming/tech-related.
   - Paid guest posts and syndication are also offered through their submission platform (`dotdotpr.com` / Circuit) – optional, not required for an author-account submission.

6. **Are guest contributions accepted?** Yes – both community author submissions (free, reviewed) and paid guest-post/syndication options.

7. **Submission method:** Author dashboard at plainenglish.io after account approval; paid placements via `dotdotpr.com`. A Leadora account already exists (`salah-saadaoui`), currently at "Newcomer" level, so publishing access must be earned/approved first.

8. **Three original article ideas:**
   1. *"A Data Contract for Business Leads in Django"* – grouping fields by meaning, sentinels, serializer validation, migrations.
   2. *"Testing a Scraper Without Hitting the Network"* – pure parsing/normalization functions, fixtures, dedupe tests, no flaky network tests.
   3. *"Building a Bulk-Email Job in Django with Progress Polling"* – thread worker, per-item transactions, sanitized errors, a polling endpoint.

9. **Recommended article idea:** #2 – testing a scraper offline. It is educational, code-heavy, platform-appropriate, and useful even to readers who never touch Leadora.

10. **Short pitch email:**

> **Subject:** Pitch: testing a scraper without hitting the network
>
> Hi In Plain English team,
>
> I'm Salah Saadaoui, a developer building Leadora, an open-source lead-generation CRM in Django and React. I write about the unglamorous parts of scraping pipelines.
>
> I'd like to submit **"Testing a Scraper Without Hitting the Network"** – a step-by-step piece showing how to keep parsing, normalization and dedupe as pure functions, test them with HTML/JSON fixtures, and avoid flaky network tests. It includes a small runnable example and a pytest setup.
>
> It will be 1,500+ words, original, and self-contained: readers learn a testing approach whether or not they use Leadora. One contextual link to my open-source project at most.
>
> Would this fit? I'm happy to follow your style guide.

11. **Proposed outline:**
   - Why network tests are flaky and rude
   - Separating I/O from logic (fetch → parse → normalize → dedupe)
   - Fixture strategy (saved HTML, JSONL samples, edge cases)
   - Testing normalization rules (email, URL, phone, address)
   - Testing dedupe keys and merge policy
   - Testing error isolation in the loop
   - Running it in CI
   - What still needs an integration test

12. **Why the topic fits In Plain English:** It is a Python backend tutorial with real code, aimed at working developers, in a category the publication explicitly welcomes (Python, APIs, backend). It teaches testing rather than promoting a product.

**Status:** Account exists; publish access pending approval. Ready to submit once the article is drafted.
