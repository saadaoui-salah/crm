"""Subprocess lifecycle for scraper runs launched from the Scrapers page."""

from __future__ import annotations

import logging
import subprocess
import threading
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .models import ScraperRun
from .scraper_registry import (
    ScraperBusy,
    build_argv,
    get_definition,
    scrapers_dir,
    validate_args,
)

logger = logging.getLogger(__name__)

LOG_TAIL_BYTES = 8 * 1024
LOG_DETAIL_TAIL_BYTES = 64 * 1024
STOP_GRACE_SECONDS = 3

_LOCK = threading.Lock()
# run_id -> (Popen, log file handle)
_PROCESSES: dict[int, tuple[subprocess.Popen, object]] = {}

# Rows started before this process began cannot still be running after a restart.
PROCESS_STARTED_AT = timezone.now()
_STALE_MARKED = False


def log_directory() -> Path:
    directory = Path(settings.BASE_DIR) / 'logs' / 'scraper_runs'
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def read_log_tail(log_path: str, limit: int = LOG_TAIL_BYTES) -> str:
    if not log_path:
        return ''
    path = Path(log_path)
    try:
        with path.open('rb') as handle:
            handle.seek(0, 2)
            size = handle.tell()
            handle.seek(max(0, size - limit))
            data = handle.read()
    except OSError:
        return ''
    return data.decode('utf-8', errors='replace')


def has_running(scraper_id: int) -> bool:
    return ScraperRun.objects.filter(
        scraper_id=scraper_id, status=ScraperRun.STATUS_RUNNING
    ).exists()


def start_run(definition: dict, supplied_args: dict | None) -> ScraperRun:
    """Validate args, launch the process and start its monitor thread."""
    args = validate_args(definition, supplied_args)
    if has_running(definition['id']):
        raise ScraperBusy('Scraper is already running.')

    root = scrapers_dir()
    if definition.get('script'):
        cwd = root
        if not cwd.is_dir():
            raise FileNotFoundError(f'Scrapers directory not found: {cwd}')
    else:
        # In-repo scrapers run from the backend so ``leads`` imports resolve.
        cwd = Path(settings.BASE_DIR)
    argv = build_argv(definition, args)

    run = ScraperRun.objects.create(
        scraper_id=definition['id'],
        scraper_name=definition['name'],
        args=args,
        status=ScraperRun.STATUS_RUNNING,
    )
    log_path = log_directory() / f'run_{run.pk}.log'
    run.log_path = str(log_path)
    run.save(update_fields=['log_path'])

    handle = log_path.open('ab')
    try:
        process = subprocess.Popen(
            argv,
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except Exception:
        handle.close()
        run.status = ScraperRun.STATUS_FAILED
        run.finished_at = timezone.now()
        run.save(update_fields=['status', 'finished_at'])
        raise

    with _LOCK:
        _PROCESSES[run.pk] = (process, handle)

    thread = threading.Thread(
        target=_monitor, args=(run.pk, process, handle), daemon=True
    )
    thread.start()
    return run


def _monitor(run_id: int, process: subprocess.Popen, handle) -> None:
    exit_code = process.wait()
    try:
        handle.close()
    except OSError:
        pass
    with _LOCK:
        _PROCESSES.pop(run_id, None)
    status = ScraperRun.STATUS_FINISHED if exit_code == 0 else ScraperRun.STATUS_FAILED
    # Only transition from 'running': stop_run may already have set 'stopped'.
    ScraperRun.objects.filter(pk=run_id, status=ScraperRun.STATUS_RUNNING).update(
        status=status, exit_code=exit_code, finished_at=timezone.now()
    )


def stop_run(run: ScraperRun) -> bool:
    """Terminate (then kill) a running process. Returns False if not running."""
    if run.status != ScraperRun.STATUS_RUNNING:
        return False

    # Mark first so the monitor thread cannot overwrite it with 'failed'.
    ScraperRun.objects.filter(pk=run.pk, status=ScraperRun.STATUS_RUNNING).update(
        status=ScraperRun.STATUS_STOPPED, finished_at=timezone.now()
    )

    with _LOCK:
        entry = _PROCESSES.get(run.pk)
    if entry is None:
        return True
    process, _handle = entry
    if process.poll() is not None:
        return True
    try:
        process.terminate()
        try:
            process.wait(timeout=STOP_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
    except OSError:
        logger.warning('Failed to stop scraper run %s.', run.pk)
    return True


def mark_stale_runs() -> int:
    """After a restart no child process survives; mark leftover rows stopped."""
    return ScraperRun.objects.filter(
        status=ScraperRun.STATUS_RUNNING, started_at__lt=PROCESS_STARTED_AT
    ).update(status=ScraperRun.STATUS_STOPPED, finished_at=timezone.now())


def ensure_stale_runs_marked() -> int:
    """Run the stale-run cleanup at most once per process."""
    global _STALE_MARKED
    if _STALE_MARKED:
        return 0
    _STALE_MARKED = True
    return mark_stale_runs()


def serialize_run(run: ScraperRun, tail_limit: int = LOG_TAIL_BYTES) -> dict:
    return {
        'id': run.pk,
        'scraper_id': run.scraper_id,
        'scraper_name': run.scraper_name,
        'args': run.args or {},
        'status': run.status,
        'started_at': run.started_at,
        'finished_at': run.finished_at,
        'exit_code': run.exit_code,
        'log_tail': read_log_tail(run.log_path, tail_limit),
    }


def default_definition_or_none(scraper_id):
    return get_definition(scraper_id)
