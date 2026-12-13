# Image Prompts and Visual Direction

> Use these prompts for diagrams and illustrations only. Never generate a fake
> product screenshot: real UI screenshots come from the running app (see
> `screenshot-requirements.md`).

## Brand direction

- Palette: deep forest `#0B2F24`, green `#16A34A`, mint `#A7F3D0`, off-white `#F8FAF7`.
- Type: Plus Jakarta Sans for any text set in a designed image.
- Style: flat vector / editorial diagram, generous whitespace, thin mint arrows,
  rounded corners, no gradients, no glossy 3D, no stock-photo people.
- Every image must have a purpose (explain a flow, a structure or a decision).

## 1. Lead generation workflow (Article 1 hero)

**Prompt:** "Minimal editorial vector illustration on a deep forest-green background (#0B2F24): a map pin becomes a structured table row, which becomes a kanban card. Three connected scenes, mint (#A7F3D0) and green (#16A34A) accents, thin line arrows, flat geometric style, generous negative space, no text, no logos."

**Alt text:** Diagram of a local prospecting workflow from map search to organized pipeline.
**Use:** Article 1 hero, Indie Hackers intro if a screenshot is not allowed.

## 2. CRM pipeline diagram (Article 3)

**Prompt:** "Clean flat diagram of seven kanban columns connected left to right, each column with a small colored header dot, cards as rounded rectangles, dark green background, mint and green palette, thin outlines, no text."

**Alt text:** Leadora pipeline stages from new inquiry to won or lost.
**Use:** Article 3 stage section, Medium stage article.

## 3. Scraper architecture (Articles 1 and 4)

**Prompt:** "Technical flat diagram: a browser page flows into a parser, then a validator, normalizer, dedupe step, and a JSONL file; a separate branch drops failed records into an error bin. Dark green background, mint arrows, small geometric icons, no text."

**Alt text:** Modular scraping architecture with per-record error isolation.
**Use:** Article 4 hero, Hashnode scraper post.

## 4. Data collection process (Article 4)

**Prompt:** "Minimal horizontal process diagram: search → fetch → extract → validate → normalize → dedupe → emit; each step a small rounded square icon, connected by thin mint lines on forest green, no text."

**Alt text:** The seven-step data collection process.
**Use:** Article 4 step 1.

## 5. Email outreach workflow (Article 5)

**Prompt:** "Circular flat diagram of an outreach loop: filter, write, preview, send paced, track, follow up, returning to the pipeline. Forest-green background, mint arrows, small envelope and funnel icons, no text."

**Alt text:** Automated email outreach loop from prospect filter to follow-up.
**Use:** Article 5 hero, Medium outreach article.

## 6. Follow-up state machine (Articles 3 and 5)

**Prompt:** "Simple state machine diagram: three stage boxes with arrows labelled by icons (email, clock, reply), a stop icon for opt-out. Dark green, mint lines, minimal."

**Alt text:** Follow-up workflow mapped to pipeline stages.
**Use:** Article 5 step 6, Medium pipeline article.

## 7. Spreadsheet vs pipeline (Article 3)

**Prompt:** "Split composition: a tangled grid of spreadsheet cells on the left dissolving into a tidy set of kanban columns on the right. Flat vector, forest green and mint, no text."

**Alt text:** Moving from spreadsheet lead tracking to a pipeline.
**Use:** Article 3 hero.

## 8. Open-source versus SaaS (Article 2)

**Prompt:** "Two minimal app windows: one with a cloud icon and a subscription tag, one with a small server and a database file; the self-hosted one highlighted in green. Flat, dark forest background, no text."

**Alt text:** Self-hosted versus subscription CRM.
**Use:** Article 2 section "Why open source and self-hosted".

## Rules for generated images

- No fake UI, no fake charts with numbers, no fake testimonials or logos.
- No text rendered inside images (localization and legibility problems); add
  captions in the article instead.
- Keep one illustration style across the whole campaign.
- Export 1600×900 (hero) or 1200×800 (inline), 72 dpi.
- File naming: `article-01-hero.png`, `article-04-pipeline.png`, …
