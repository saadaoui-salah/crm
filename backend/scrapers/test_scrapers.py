import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase, APITransactionTestCase

from .models import ScraperRun
from .scraper_runner import parse_log_items
from .scraper_registry import (
    ScraperConfigurationError,
    build_argv,
    get_definition,
    resolve_repo_script,
    resolve_script,
)

SCRAPERS_URL = '/api/scrapers/'


class RegistryTests(APITestCase):
    def test_resolve_script_stays_inside_scrapers_dir(self):
        resolved = resolve_script('core/spiders/google_maps.py')
        self.assertEqual(resolved.name, 'google_maps.py')
        with self.assertRaises(ScraperConfigurationError):
            resolve_script('../outside.py')

    def test_resolve_repo_script_stays_inside_repository(self):
        resolved = resolve_repo_script('scrapers/google_maps/run.py')
        self.assertTrue(resolved.is_file())
        with self.assertRaises(ScraperConfigurationError):
            resolve_repo_script('../../outside.py')

    def test_build_argv_for_repo_scraper(self):
        definition = get_definition(1)
        argv = build_argv(
            definition,
            {
                'query': 'coffee shops',
                'max_places': 5,
                'download_images': True,
                'enrich_contacts': False,
            },
        )
        self.assertEqual(argv[0], sys.executable)
        self.assertTrue(
            argv[1].endswith(str(Path('scrapers') / 'google_maps' / 'run.py'))
        )
        self.assertIn('--query', argv)
        self.assertIn('coffee shops', argv)
        self.assertIn('--max_places', argv)
        self.assertIn('5', argv)
        self.assertIn('--download_images', argv)
        self.assertIn('true', argv)
        self.assertIn('--enrich_contacts', argv)
        self.assertIn('false', argv)

    def test_list_returns_definitions(self):
        response = self.client.get(SCRAPERS_URL)
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        gmaps = next(entry for entry in payload['scrapers'] if entry['id'] == 1)
        self.assertEqual(gmaps['name'], 'Google Maps')
        self.assertTrue(gmaps['args_spec'])
        self.assertEqual(
            set(gmaps),
            {'id', 'name', 'description', 'args_spec'},
        )

    def test_run_unknown_scraper_returns_404(self):
        response = self.client.post('/api/scrapers/999/run/', {'args': {}}, format='json')
        self.assertEqual(response.status_code, 404)

    def test_run_rejects_unknown_argument(self):
        response = self.client.post(
            '/api/scrapers/1/run/', {'args': {'bogus': 'x'}}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('bogus', response.json()['detail'])

    def test_run_rejects_missing_required_argument(self):
        definition = {
            'id': 99,
            'name': 'Needs Arg',
            'description': '',
            'script': 'core/spiders/google_maps.py',
            'command': ['{python}'],
            'arg_style': 'flag',
            'args_spec': [{'name': 'required_arg', 'label': 'Required', 'default': None, 'required': True}],
        }
        with patch('scrapers.scraper_registry.SCRAPER_DEFINITIONS', [definition]):
            response = self.client.post('/api/scrapers/99/run/', {'args': {}}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('required_arg', response.json()['detail'])

    def test_double_run_returns_409(self):
        ScraperRun.objects.create(scraper_id=1, scraper_name='Google Maps', status='running')
        response = self.client.post('/api/scrapers/1/run/', {'args': {}}, format='json')
        self.assertEqual(response.status_code, 409)

    def test_stop_non_running_run_returns_400(self):
        run = ScraperRun.objects.create(
            scraper_id=1, scraper_name='Google Maps', status='finished', exit_code=0
        )
        response = self.client.post(f'/api/scrapers/runs/{run.pk}/stop/')
        self.assertEqual(response.status_code, 400)

    def test_runs_list_includes_log_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'run.log'
            log.write_text('first line\nlast line\n', encoding='utf-8')
            run = ScraperRun.objects.create(
                scraper_id=1, scraper_name='Google Maps', status='finished',
                exit_code=0, log_path=str(log),
            )
            response = self.client.get('/api/scrapers/runs/')
        self.assertEqual(response.status_code, 200)
        entry = next(item for item in response.json() if item['id'] == run.pk)
        self.assertIn('last line', entry['log_tail'])
        self.assertEqual(
            set(entry),
            {
                'id', 'scraper_id', 'scraper_name', 'args', 'status',
                'started_at', 'finished_at', 'exit_code', 'log_tail',
            },
        )


class LogItemParsingTests(APITestCase):
    def test_parses_item_dicts_and_skips_crawl_stats(self):
        log = (
            '2026-01-01 [scrapy.core.scraper] DEBUG: Scraped from <200 https://x>\n'
            "{'name': 'Black Fox Coffee',\n"
            " 'phone': None,\n"
            " 'rating': 4.5}\n"
            "{'downloader/request_count': 2,\n"
            " 'start_time': '2026-01-01'}\n"
        )
        items = parse_log_items(log)
        self.assertEqual(len(items), 1)
        self.assertEqual(
            items[0],
            {'name': 'Black Fox Coffee', 'phone': None, 'rating': 4.5},
        )

    def test_respects_limit_and_stringifies_nested_values(self):
        log = '\n'.join("{'id': %d,\n 'tags': ['a', 'b']}" % index for index in range(5))
        items = parse_log_items(log, limit=2)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]['id'], 0)
        self.assertEqual(items[0]['tags'], "['a', 'b']")

    def test_parses_json_lines(self):
        log = '{"name": "Json listing", "phone": null, "tags": ["a"]}'
        items = parse_log_items(log)
        self.assertEqual(items[0]['name'], 'Json listing')
        self.assertIsNone(items[0]['phone'])

    def test_ignores_scrapy_startup_and_settings_dumps(self):
        log = (
            "{'lxml': '6.1.0',\n"
            " 'Twisted': '26.4.0',\n"
            " 'Platform': 'Windows'}\n"
            "{'BOT_NAME': 'leadora_google_maps',\n"
            " 'LOG_LEVEL': 'INFO'}\n"
            "{'name': 'Real listing',\n"
            " 'phone': '555'}\n"
        )
        items = parse_log_items(log)
        self.assertEqual([item['name'] for item in items], ['Real listing'])

    def test_ignores_truncated_first_item(self):
        log = " 'website': 'https://x.com/'}\n{'name': 'Complete'}"
        items = parse_log_items(log)
        self.assertEqual([item['name'] for item in items], ['Complete'])



@override_settings()
class ProcessLifecycleTests(APITransactionTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.settings_override = override_settings(
            SCRAPERS_DIR=str(self.root), BASE_DIR=str(self.root)
        )
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

    def _register(self, script_name: str, source: str, scraper_id: int = 42):
        (self.root / script_name).write_text(source, encoding='utf-8')
        definition = {
            'id': scraper_id,
            'name': f'Fake {script_name}',
            'description': 'test scraper',
            'script': script_name,
            'command': ['{python}'],
            'arg_style': 'flag',
            'args_spec': [],
        }
        patcher = patch('scrapers.scraper_registry.SCRAPER_DEFINITIONS', [definition])
        patcher.start()
        self.addCleanup(patcher.stop)

    def _wait(self, run_id, statuses=('finished', 'failed', 'stopped'), timeout=15):
        deadline = time.time() + timeout
        while time.time() < deadline:
            run = ScraperRun.objects.get(pk=run_id)
            if run.status in statuses:
                return run
            time.sleep(0.05)
        self.fail(f'run {run_id} did not reach {statuses}')

    def test_successful_script_transitions_to_finished(self):
        self._register('ok.py', "print('hello from fake')\n")
        response = self.client.post('/api/scrapers/42/run/', {'args': {}}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        run = self._wait(response.json()['run_id'])
        self.assertEqual(run.status, 'finished')
        self.assertEqual(run.exit_code, 0)
        detail = self.client.get(f'/api/scrapers/runs/{run.pk}/').json()
        self.assertIn('hello from fake', detail['log_tail'])

    def test_failing_script_transitions_to_failed(self):
        self._register('bad.py', "import sys\nprint('boom')\nsys.exit(3)\n")
        response = self.client.post('/api/scrapers/42/run/', {'args': {}}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        run = self._wait(response.json()['run_id'])
        self.assertEqual(run.status, 'failed')
        self.assertEqual(run.exit_code, 3)

    def test_stop_marks_run_stopped(self):
        self._register('slow.py', 'import time\ntime.sleep(30)\n')
        response = self.client.post('/api/scrapers/42/run/', {'args': {}}, format='json')
        run_id = response.json()['run_id']
        stop = self.client.post(f'/api/scrapers/runs/{run_id}/stop/')
        self.assertEqual(stop.status_code, 200, stop.content)
        self.assertEqual(stop.json()['status'], 'stopped')
        run = self._wait(run_id, statuses=('stopped',))
        self.assertEqual(run.status, 'stopped')
