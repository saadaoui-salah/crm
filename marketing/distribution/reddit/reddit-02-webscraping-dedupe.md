# Reddit draft – r/webscraping

> **Subreddit:** r/webscraping · **Audience:** scraping engineers ·
> **Angle:** technical question sharing a concrete approach ·
> **Rule check before posting:** no self-promo in most threads; code/approach
> first. No product link unless asked.

**Title:** How do you dedupe business records across multiple scraped sources?

**Body:**

I'm cleaning business listing data scraped from several sources (same business, different spellings, phone formats, with and without website). Curious how others do it.

What I currently do:

1. Normalize first: trim/collapse whitespace, lowercase emails, strip `mailto:`, reduce URLs to their origin, canonicalize phone to digits.
2. Key with email + casefolded name when an email exists; otherwise name + phone.
3. Keep the record with the most non-empty fields when two collide.

Where it gets fuzzy:

- Same business, two locations (franchise) - should stay separate, but name+email collide.
- Different businesses sharing a generic email (`info@gmail.com`).
- Name changes after a rebrand.
- One source has `"Doe Bakery LLC"`, another `"Doe Bakery"`.

Do you use fuzzy matching (rapidfuzz?) or strictly deterministic keys? Do you merge into one record or keep source-specific rows with a canonical id? Any war stories about deduping too aggressively?

I'd rather learn from your scars than invent worse ones.
