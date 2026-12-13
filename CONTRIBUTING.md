# Contributing

Thanks for helping improve Leadora CRM. This project is a local-first agency
tool; contributions should keep it simple, tested and free of secrets.

## Getting set up

Follow [docs/INSTALLATION.md](docs/INSTALLATION.md), then verify the baseline
before changing anything:

```bash
cd backend && python manage.py test     # must pass
cd frontend && npm run build            # must pass (tsc -b && vite build)
```

## Branch and pull-request flow

1. Fork and branch from `main`: `git checkout -b fix/short-description`.
2. Make focused changes — one concern per PR.
3. Add or update tests for behavior you change (`backend/leads/tests.py`,
   `test_email_templates.py`, `test_email_campaigns.py`).
4. Run the full suite and the frontend build (see above).
5. Open a PR against `main` and fill in the
   [PR template](.github/PULL_REQUEST_TEMPLATE.md).
6. Address review feedback; a maintainer merges when the checklist is green.

Use the issue templates before starting non-trivial work —
[bug report](.github/ISSUE_TEMPLATE/bug_report.md),
[feature request](.github/ISSUE_TEMPLATE/feature_request.md), or
[new scraper](.github/ISSUE_TEMPLATE/new_scraper.md).

## Code style

- **Python**: follow Django/DRF conventions already used in the app; keep
  modules focused. Files must stay **under 500 lines** — split views into
  `views_*.py` modules the way `views_leads.py` / `views_stages.py` do.
  Type-annotate new Python code where practical.
- **TypeScript/React**: strict TypeScript, function components, shared types
  in `src/lib/types.ts`, all HTTP calls through `src/lib/api.ts` (never raw
  `fetch` in components). Keep files under 500 lines.
- **CSS**: Tailwind CSS 4 utility classes with the existing shadcn-style
  components; no one-off styling frameworks.
- **Docs**: keep the tables in [docs/API.md](docs/API.md) and
  [CHANGELOG.md](CHANGELOG.md) in sync with endpoint changes; add a
  "See also" cross-link when you add a doc.

## Secrets policy — hard rules

- **Never commit** `.env` files, OAuth tokens, credentials, or database
  files. `.gitignore` already excludes `.env*`, `*_token.json`, `token.json`,
  `credentials.json` and `db.sqlite3` — do not weaken it.
- Gmail token files (`gmail_token.json`, `gmail_send_token.json`) live
  **outside** the repository, in the scrapers directory. Configure their
  locations via environment variables instead (see
  [docs/CONFIGURATION.md](docs/CONFIGURATION.md)).
- Never log or return token contents, raw Gmail responses, or full error
  payloads — follow the sanitization helpers in `email_campaigns.py`.

## Commit messages

Imperative, scoped subjects; reference the issue when one exists:
`Add stage reorder endpoint`, `Fix pixel seen-count race`.

## Reporting bugs

Use the bug-report issue template and include reproduction steps, expected vs
actual behavior, and your environment (OS, Python, Node versions). For
security issues, follow [SECURITY.md](SECURITY.md) instead — do not open a
public issue.

See also: [Code of Conduct](CODE_OF_CONDUCT.md) · [Architecture](docs/ARCHITECTURE.md) · [Support](SUPPORT.md)
