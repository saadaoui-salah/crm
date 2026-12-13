"""Background bulk-email jobs with a configurable delay between messages.

The HTTP request starts a job and returns immediately; the frontend polls
``GET /api/email/send-jobs/<job_id>/`` for progress. Jobs live in memory only.
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .email_campaigns import (
    GMAIL_SEND_AUTHORIZATION_ERROR,
    new_tracking_token,
    render_html_email,
    render_template,
    safe_gmail_error,
    send_email_message,
    tracking_image_url,
)
from leads.models import Lead
from .signature import render_signature_text

MAX_JOBS = 50
MAX_RECORDED_ERRORS = 50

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
            'sent': job['sent'],
            'failed': job['failed'],
            'total': job['total'],
            'errors': list(job['errors']),
        }


def _send_one(lead, template, gmail_service) -> dict:
    token = new_tracking_token()
    subject, body = render_template(template, lead)
    plain_body = body + render_signature_text()
    html_body = render_html_email(body, tracking_image_url(token))
    response = send_email_message(
        to_email=lead.email,
        subject=subject,
        plain_body=plain_body,
        html_body=html_body,
        gmail_service=gmail_service,
    )
    with transaction.atomic():
        Lead.objects.filter(pk=lead.pk).update(
            email_sent=True,
            email_seen=False,
            email_seen_at=None,
            email_sent_at=timezone.now(),
            email_last_template=template.name,
            email_last_error='',
            email_tracking_token=token,
            email_message_id=str((response or {}).get('id') or '')[:500],
            email_thread_id=str((response or {}).get('threadId') or '')[:500],
            email_send_count=F('email_send_count') + 1,
        )
    return response or {}


def _run_job(job_id: str, template, leads, delay_seconds: int, gmail_service) -> None:
    job = _JOBS[job_id]
    total = len(leads)
    try:
        for index, lead in enumerate(leads):
            try:
                _send_one(lead, template, gmail_service)
            except Exception as exc:  # noqa: BLE001 - one bad recipient must not stop the batch
                reason = safe_gmail_error(exc)
                Lead.objects.filter(pk=lead.pk).update(email_last_error=reason[:500])
                job['failed'] += 1
                if len(job['errors']) < MAX_RECORDED_ERRORS:
                    job['errors'].append(f'{lead.email}: {reason}')
                if reason == GMAIL_SEND_AUTHORIZATION_ERROR:
                    break
            else:
                job['sent'] += 1
            if delay_seconds and index < total - 1:
                time.sleep(delay_seconds)
    finally:
        job['state'] = 'failed' if job['sent'] == 0 and job['failed'] > 0 else 'done'


def start_send_job(template, leads, delay_seconds: int = 5, gmail_service=None) -> str:
    """Register and (optionally inline) run a job; returns its id."""
    job_id = uuid.uuid4().hex
    leads = list(leads)
    job = {
        'state': 'running',
        'sent': 0,
        'failed': 0,
        'total': len(leads),
        'errors': [],
    }
    _store_job(job_id, job)

    if getattr(settings, 'EMAIL_SEND_JOBS_INLINE', False):
        _run_job(job_id, template, leads, delay_seconds, gmail_service)
        return job_id

    thread = threading.Thread(
        target=_run_job,
        args=(job_id, template, leads, delay_seconds, gmail_service),
        daemon=True,
    )
    thread.start()
    return job_id
