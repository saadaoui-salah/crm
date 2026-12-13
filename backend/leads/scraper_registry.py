"""Registry of the scraper entry points exposed on the Scrapers page.

The scripts themselves live in an external project directory
(``settings.SCRAPERS_DIR``); this module only describes how to launch them.
Every resolved script path must stay inside that directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

DEFAULT_SCRAPERS_DIR = r'C:\Users\info\coding\sc_projects\scrapers'

# Executable used for every launch; '{python}' is replaced at build time.
PYTHON = '{python}'

# arg_style controls how validated arguments become CLI arguments:
#   'scrapy' -> -a name=value        (Scrapy spider arguments)
#   'flag'   -> --name value / --name (argparse-style flags)
SCRAPER_DEFINITIONS = [
    {
        'id': 1,
        'name': 'Google Maps',
        'description': (
            'Crawl Google Maps business listings (rating, website, phone, address, '
            'categories) with optional contact enrichment from business websites.'
        ),
        'script': 'core/spiders/google_maps.py',
        'command': [PYTHON, '-m', 'scrapy', 'crawl', 'google_maps'],
        'arg_style': 'scrapy',
        'args_spec': [
            {'name': 'query', 'label': 'Search query', 'default': 'coffee shops', 'required': True},
            {'name': 'location', 'label': 'Location', 'default': 'Austin, TX', 'required': False},
            {'name': 'max_places', 'label': 'Max listings', 'default': 50, 'required': False},
            {'name': 'max_pages', 'label': 'Max search pages (20 each)', 'default': 5, 'required': False},
            {'name': 'download_images', 'label': 'Download cover images', 'default': False, 'required': False},
            {'name': 'enrich_contacts', 'label': 'Enrich contacts from websites', 'default': True, 'required': False},
        ],
    },
    {
        'id': 2,
        'name': 'Google Maps Discovery',
        'description': (
            'Playwright probe that records Google Maps network traffic, HTML and '
            'screenshots for a search. Useful for debugging the Maps spider.'
        ),
        'script': 'discovery/gmaps_discover.py',
        'command': [PYTHON],
        'arg_style': 'flag',
        'args_spec': [
            {'name': 'query', 'label': 'Search query', 'default': 'coffee shops', 'required': True},
            {'name': 'location', 'label': 'Location', 'default': 'Austin, TX', 'required': False},
            {'name': 'hl', 'label': 'Language', 'default': 'en', 'required': False},
            {'name': 'gl', 'label': 'Country', 'default': 'us', 'required': False},
            {'name': 'headful', 'label': 'Show browser window', 'default': False, 'required': False},
        ],
    },
]


class ScraperConfigurationError(ImproperlyConfigured):
    """The registry entry or scrapers directory is invalid."""


class ScraperArgumentError(ValueError):
    """Caller supplied missing, unknown or invalid arguments."""


class ScraperBusy(Exception):
    """The same scraper already has a running process."""


def scrapers_dir() -> Path:
    configured = getattr(settings, 'SCRAPERS_DIR', '') or DEFAULT_SCRAPERS_DIR
    return Path(configured)


def definitions() -> list[dict]:
    return SCRAPER_DEFINITIONS


def get_definition(scraper_id) -> dict | None:
    try:
        wanted = int(scraper_id)
    except (TypeError, ValueError):
        return None
    return next((entry for entry in definitions() if entry['id'] == wanted), None)


def resolve_script(relative_path: str) -> Path:
    """Resolve a registry script path, refusing anything outside SCRAPERS_DIR."""
    root = scrapers_dir().resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ScraperConfigurationError(
            f'Scraper script escapes the scrapers directory: {relative_path}'
        ) from exc
    return candidate


def _coerce(spec: dict, value):
    default = spec.get('default')
    if isinstance(default, bool):
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ('1', 'true', 'yes', 'on')
    if isinstance(default, int) and not isinstance(default, bool):
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise ScraperArgumentError(f"{spec['name']} must be an integer.") from exc
    if default is None and isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    return str(value)


def validate_args(definition: dict, supplied: dict | None) -> dict:
    """Return normalized args; reject unknown names and missing required ones."""
    supplied = dict(supplied or {})
    specs = {spec['name']: spec for spec in definition['args_spec']}
    unknown = sorted(set(supplied) - set(specs))
    if unknown:
        raise ScraperArgumentError(f"Unknown argument(s): {', '.join(unknown)}")

    normalized = {}
    for name, spec in specs.items():
        if name in supplied and supplied[name] not in (None, ''):
            normalized[name] = _coerce(spec, supplied[name])
        elif spec.get('default') is not None:
            normalized[name] = spec['default']
        elif spec.get('required'):
            raise ScraperArgumentError(f"Missing required argument: {name}")
    return normalized


def build_argv(definition: dict, args: dict) -> list[str]:
    """Build the full argv list for subprocess.Popen (never a shell string)."""
    script = None
    if definition.get('script'):
        script = resolve_script(definition['script'])
        if not script.is_file():
            raise ScraperConfigurationError(f'Scraper script not found: {definition["script"]}')

    argv = []
    for part in definition.get('command', [PYTHON]):
        argv.append(sys.executable if part == PYTHON else part)
    if script is not None and argv == [sys.executable]:
        argv.append(str(script))

    style = definition.get('arg_style', 'flag')
    specs = {spec['name']: spec for spec in definition['args_spec']}
    for name, value in args.items():
        spec = specs[name]
        if style == 'scrapy':
            argv.extend(['-a', f'{name}={value}'])
        elif isinstance(spec.get('default'), bool):
            if value:
                argv.append(f'--{name}')
        else:
            argv.extend([f'--{name}', str(value)])
    return argv
