# Which features would make an open-source CRM actually useful for a small agency?

> **Platform:** Indie Hackers · **Angle:** product feedback discussion ·
> **Rules:** question-led, no link drop in the body. **Status:** ready to post.
> **Note:** do not invent answers or claim feedback you have not received. If
> you get replies, edit the bottom section with the *actual* quotes and what
> you decided.

Context: I'm building Leadora, a self-hosted lead generation CRM (Django + React + SQLite, open source). It already has a lead pool with filters, a kanban pipeline with editable stages, a scraper runner, and templated email with a dry run, pacing and open tracking.

I know what a solo freelancer needs: fast setup, no auth, one file database. I'm much less sure about a 3–5 person agency. So, for people who've worked in one:

1. **Where do leads come from?** Multiple scrapers? Manual entry? A shared inbox? A form?
2. **Who touches a lead?** One owner, or does it move between people (setter → closer)?
3. **What must be shared?** Pipeline visibility, templates, sent history, suppression list?
4. **What breaks trust first?** Duplicates, wrong stage, double-sending, lost replies?
5. **What's a dealbreaker if it's missing?** Login/roles? CSV import? Scheduled follow-ups? Something else?

My current assumption is that authentication + CSV import are the first two things, and scheduled sequences come later because stages can act as a follow-up state machine. I could be completely wrong.

If you run or have run a small agency: what would make you self-host this instead of paying for a SaaS CRM? And what would make you close the tab immediately?

*(If this thread gets answers, I'll update this post with the real feedback and what I decided. No fake testimonials.)*
