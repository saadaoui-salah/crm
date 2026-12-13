# Support

This project is maintained by its author as an internal agency tool.
Support is provided on a best-effort basis through GitHub.

## Where to ask

| Type of question | Where |
|------------------|-------|
| Bug reports, reproducible errors | [Bug report issue](https://github.com/saadaoui-salah/crm/issues/new?template=bug_report.md) |
| Feature ideas | [Feature request issue](https://github.com/saadaoui-salah/crm/issues/new?template=feature_request.md) |
| New scraper requests | [New scraper issue](https://github.com/saadaoui-salah/crm/issues/new?template=new_scraper.md) |
| Usage questions, "how do I…?" | [GitHub Discussions](https://github.com/saadaoui-salah/crm/discussions) (or an issue if discussions are disabled) |
| Security vulnerabilities | Private email — see [SECURITY.md](SECURITY.md), **never** a public issue |
| Conduct concerns | **salahsaadaoui8@gmail.com** — see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |

Repository: <https://github.com/saadaoui-salah/crm>

## Before opening an issue

1. Search [existing issues](https://github.com/saadaoui-salah/crm/issues)
   for duplicates.
2. Check [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — most known
   issues (database locks, tracking pixel URL, signature asset 404s, CORS,
   port conflicts, build warnings) are already covered there.
3. Skim [docs/FAQ.md](docs/FAQ.md).

## What to include

For bugs, the issue template will ask for it, but the essentials are:

- what you did, what you expected, what happened instead,
- backend logs (redact anything sensitive — tokens, addresses, message
  bodies), and the failing request/response if relevant,
- versions: Python, Node, Django/DRF, and your OS,
- whether you run the Docker setup or the manual installation.

## Response expectations

- There is no guaranteed SLA. Issues are triaged when time allows.
- Pull requests fixing documented bugs with tests attached get priority —
  see [CONTRIBUTING.md](CONTRIBUTING.md).

See also: [README](README.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [FAQ](docs/FAQ.md)
