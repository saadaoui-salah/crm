## Description

<!-- What does this PR change, and why? Link related issues: Fixes #123 -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Refactor / internal cleanup
- [ ] Documentation
- [ ] Scraper or data-related change

## Checklist

- [ ] `python manage.py test` passes (from `backend/`)
- [ ] `npm run build` passes (`tsc -b && vite build`, from `frontend/`)
- [ ] New/changed behavior has tests where practical
- [ ] No secrets committed — no `.env`, token files (`*_token.json`),
      credentials, or `db.sqlite3`; `.gitignore` untouched or only tightened
- [ ] All touched files stay under 500 lines
- [ ] API changes are reflected in [docs/API.md](docs/API.md) and noted in
      [CHANGELOG.md](CHANGELOG.md)
- [ ] No unrelated files or formatting churn included

## Screenshots (UI changes)

<!-- Before/after for Pipeline, Emails, Scrapers, etc. -->

## Notes for the reviewer

<!-- Risk areas, follow-ups, mid-refactor caveats -->
