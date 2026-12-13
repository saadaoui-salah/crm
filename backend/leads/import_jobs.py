"""Background CSV import jobs, mirroring the bulk-email send jobs.

The request registers a job and returns; a daemon thread imports the rows,
and the frontend polls ``GET /api/leads/import-jobs/<job_id>/``. Jobs live in
memory only.
"""

from __future__ import annotations

import threading
import uuid
from collections import OrderedDict

from django.conf import settings

from .csv_io import CsvImportError, decode_csv_bytes, import_leads_from_text
from .models import Stage

MAX_JOBS = 50
PROGRESS_EVERY = 100

_LOCK = threading.Lock()
_JOBS: 'OrderedDict[str, dict]' = OrderedDict()


def _store_job(job_id: str, job: dict) -> None:
    with _LOCK:
        _JOBS[job_id] = job
        while len(_JOBS) > MAX_JOBS:
            _JOBS.popitem(last=False)


def job_snapshot(job_id: str) -> dict | None:
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        return {
            'state': job['state'],
            'file_name': job['file_name'],
            'processed': job['processed'],
            'created': job['created'],
            'skipped': job['skipped'],
            'errors': list(job['errors']),
        }


def _run_job(job_id: str, data: bytes, stage_id: int | None) -> None:
    job = _JOBS[job_id]

    def progress(created, skipped, errors, processed):
        if processed % PROGRESS_EVERY:
            return
        job['processed'] = processed
        job['created'] = created
        job['skipped'] = skipped
        job['errors'] = list(errors)

    try:
        text = decode_csv_bytes(data)
        stage = Stage.objects.filter(pk=stage_id).first() if stage_id else None
        result = import_leads_from_text(text, default_stage=stage, progress=progress)
    except CsvImportError as exc:
        job.update(state='failed', errors=[str(exc)])
        return
    except Exception as exc:  # noqa: BLE001 - the job must record any failure
        job.update(state='failed', errors=[f'Import failed: {type(exc).__name__}'])
        return

    job.update(
        state='finished',
        processed=result['processed'],
        created=result['created'],
        skipped=result['skipped'],
        errors=result['errors'],
    )


def start_import_job(data: bytes, file_name: str, stage_id: int | None = None) -> str:
    """Register and (optionally inline) run a CSV import; returns its id."""
    job_id = uuid.uuid4().hex
    job = {
        'state': 'running',
        'file_name': file_name,
        'processed': 0,
        'created': 0,
        'skipped': 0,
        'errors': [],
    }
    _store_job(job_id, job)

    if getattr(settings, 'LEAD_IMPORT_JOBS_INLINE', False):
        _run_job(job_id, data, stage_id)
        return job_id

    thread = threading.Thread(target=_run_job, args=(job_id, data, stage_id), daemon=True)
    thread.start()
    return job_id
