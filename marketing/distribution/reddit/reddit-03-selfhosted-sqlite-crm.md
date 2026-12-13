# Reddit draft – r/selfhosted

> **Subreddit:** r/selfhosted · **Audience:** self-hosters ·
> **Angle:** architecture discussion · **Rule check:** many threads allow
> project sharing with a clear disclosure; read the rules and use the
> appropriate flair. Link only if the subreddit allows project posts.

**Title:** Would you self-host a lead-gen CRM on SQLite, or is Postgres a hard requirement?

**Body:**

I maintain Leadora, an open-source, self-hosted lead generation CRM (Django + React, MIT). It's local-first: one SQLite file, no external services, `docker compose up` and you're running. Disclosure: it's my project.

The design fits a single-user local app: SQLite with a busy timeout handles the API plus background email/scraper writes fine, and a single file is trivial to back up.

But I keep wondering where the self-hosting community draws the line:

- **SQLite or nothing?** For a single-user app I'll defend SQLite. For a team, Postgres.
- **No auth yet** - acceptable for localhost-only, or a dealbreaker even for a trial?
- **External scrapers**: the CRM runs scraper scripts from a mounted directory rather than bundling spiders. Is that a plus (bring your own) or friction?
- **What do you require before you'll run a random self-hosted app?** Docker, auth, Postgres, backup docs, a healthcheck?

I'm genuinely trying to learn what makes a self-hosted app trustworthy enough to install. If you'd self-host this, what would you check first? If you wouldn't, what's missing?
