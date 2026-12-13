# How a Django Bulk-Email Job Reports Progress Without Blocking the API

> **Platform:** DEV Community · **Audience:** Django developers · **Angle:**
> practical architecture · **Canonical (planned):**
> `https://leadora.com/blog/how-to-automate-email-outreach-for-your-sales-pipeline`
> **Product links:** 1.

Sending 300 emails inside one HTTP request is a trap: the request times out, the user sees a spinner, and if anything fails you cannot tell what was sent. This is how Leadora, an open-source lead generation CRM, structures bulk sends instead. It is a small pattern you can copy into any Django project.

## The shape

```
POST /api/email/send-bulk/
    ├── validate request (template, selection, limit, delay)
    ├── run eligibility checks (no/invalid/duplicate email, already sent/seen)
    ├── dry_run? → return summary + up to 3 rendered previews
    └── create job id, start daemon thread, return {job_id, total, state}

GET /api/email/send-jobs/<job_id>/
    └── {state, sent, failed, total, errors[]}
```

The request does almost nothing; the worker does the rest; the UI polls.

## The job store

```python
import threading, uuid
from collections import OrderedDict

_LOCK = threading.Lock()
_JOBS: "OrderedDict[str, dict]" = OrderedDict()
MAX_JOBS = 50

def start_job(leads, delay_seconds=5):
    job_id = uuid.uuid4().hex
    job = {"state": "running", "sent": 0, "failed": 0,
           "total": len(leads), "errors": []}
    with _LOCK:
        _JOBS[job_id] = job
        while len(_JOBS) > MAX_JOBS:      # bounded memory
            _JOBS.popitem(last=False)
    threading.Thread(target=_run, args=(job_id, leads, delay_seconds),
                     daemon=True).start()
    return job_id
```

In-memory is the right first version for a single-user local app: no broker, no extra service. The honest cost: jobs disappear on restart. If you need durability, replace the dict with a database table or a queue (Celery/RQ) and keep the same polling API.

## The worker

```python
def _run(job_id, leads, delay_seconds):
    job = _JOBS[job_id]
    try:
        for index, lead in enumerate(leads):
            try:
                _send_one(lead)
            except Exception as exc:            # one bad recipient ≠ dead batch
                reason = safe_error(exc)        # sanitized, never raw response
                Lead.objects.filter(pk=lead.pk).update(email_last_error=reason[:500])
                job["failed"] += 1
                if len(job["errors"]) < 50:
                    job["errors"].append(f"{lead.email}: {reason}")
                if is_auth_error(exc):
                    break                       # no point trying the rest
            else:
                job["sent"] += 1
            if delay_seconds and index < len(leads) - 1:
                time.sleep(delay_seconds)
    finally:
        job["state"] = "failed" if job["sent"] == 0 and job["failed"] else "done"
```

Key decisions:

- **Per-lead transaction.** Each success updates one lead atomically; a later failure cannot roll back earlier sends.
- **Sanitized errors.** Raw Gmail/SMTP exceptions can contain addresses, tokens or server responses. Map them to short reasons (`Gmail send authorization unavailable`, `Gmail rate limit exceeded`) before storing.
- **Break on shared failure.** If authorization is gone, every remaining send would fail; stop.
- **Delay between sends.** Pacing is a deliverability feature, not a nicety. The delay is configurable (0–3600 s).

## Eligibility before the job

Do not create a job that is doomed:

```python
eligible, seen_emails = [], set()
for lead in leads:
    addr = lead.email.strip().lower()
    if not addr or not valid_email_address(addr):       continue
    if addr in seen_emails:                              continue   # duplicate
    if only_unsent and lead.email_sent:                  continue
    if only_not_seen and lead.email_seen:                continue
    seen_emails.add(addr)
    eligible.append(lead)
```

Return the counts in a dry run first (`requested`, `no_email`, `invalid_email`, `already_sent`, `already_seen`, `duplicate_email`, `eligible`, `batch`, `truncated`), with a few rendered previews. Sending without a preview is guessing.

## The polling endpoint

```python
def snapshot(job_id):
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        return {"state": job["state"], "sent": job["sent"],
                "failed": job["failed"], "total": job["total"],
                "errors": list(job["errors"])}
```

Return `404` for unknown ids and let the frontend poll every few seconds while `state == "running"`.

## What I'd add next

- Persist jobs in a table so progress survives restarts.
- Server-sent events instead of polling.
- A per-recipient retry policy for transient failures.
- A real queue with a worker process for multi-user deployments.

None of these changes the API contract, which is the point of separating "job id + snapshot" from the transport.

If you want the surrounding app (templates, tracking pixel, signature rendering), explore the Leadora repository and contribute to the project: <https://github.com/saadaoui-salah/leadora>.

## Tags

`#django` `#python` `#webdev` `#tutorial`
