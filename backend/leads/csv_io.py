"""CSV import/export for leads.

Export writes one row per lead with the pipeline stage as its name. Import
accepts the same headers back (round-trip) plus common aliases used by
scraper exports (``name``, ``category``, ``address``, …). Read-only columns
such as ``id`` or email tracking fields are ignored on import.
"""

from __future__ import annotations

import csv
import io
import re

from django.db import transaction

from .models import Lead, Stage
from .serializers import LeadSerializer

MAX_IMPORT_ROWS = 20000
MAX_RECORDED_ERRORS = 50

WRITABLE_FIELDS = (
    'contact_name',
    'job_title',
    'email',
    'phone',
    'linkedin_url',
    'contact_type',
    'business_name',
    'company_name',
    'website',
    'business_category',
    'description',
    'company_size',
    'business_address',
    'city',
    'state_region',
    'country',
    'postal_code',
)

EXPORT_FIELDS = (
    'id',
    *WRITABLE_FIELDS,
    'stage',
    'order',
    'email_sent',
    'email_seen',
    'email_sent_at',
    'email_seen_at',
    'email_last_template',
    'email_last_error',
    'email_send_count',
    'email_open_count',
    'created_at',
    'updated_at',
)

# Synonyms seen in scraper CSV output, applied after header normalization.
HEADER_ALIASES = {
    'name': 'business_name',
    'business': 'business_name',
    'company': 'company_name',
    'category': 'business_category',
    'address': 'business_address',
    'phone_number': 'phone',
    'telephone': 'phone',
    'tel': 'phone',
    'url': 'website',
    'website_url': 'website',
    'email_address': 'email',
    'contact': 'contact_name',
    'linkedin': 'linkedin_url',
    'linkedin_profile': 'linkedin_url',
    'job': 'job_title',
    'title': 'job_title',
}


class CsvImportError(ValueError):
    """Raised for unreadable CSV input; mapped to HTTP 400."""


def normalize_header(raw) -> str:
    header = str(raw or '').strip().lstrip('\ufeff').lower()
    header = re.sub(r'[^a-z0-9]+', '_', header).strip('_')
    return HEADER_ALIASES.get(header, header)


def _export_value(lead: Lead, field: str):
    if field == 'stage':
        return lead.stage.name
    value = getattr(lead, field)
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    return value


def export_leads_csv(queryset) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(EXPORT_FIELDS)
    for lead in queryset.select_related('stage').iterator(chunk_size=500):
        writer.writerow([_export_value(lead, field) for field in EXPORT_FIELDS])
    return buffer.getvalue()


def decode_csv_bytes(data: bytes) -> str:
    for encoding in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CsvImportError('Could not decode the CSV file; use UTF-8.')


def _decode_upload(file_obj) -> str:
    return decode_csv_bytes(file_obj.read())


def _row_payload(row: dict) -> dict:
    payload = {}
    for raw_key, value in row.items():
        if raw_key is None or value is None:
            continue
        key = normalize_header(raw_key)
        text = str(value).strip()
        if key in WRITABLE_FIELDS and text:
            payload[key] = text
    return payload


def _stage_lookup():
    return {stage.name.strip().casefold(): stage for stage in Stage.objects.all()}


def import_leads_from_text(text: str, default_stage: Stage | None = None, progress=None) -> dict:
    """Create leads from CSV text; returns processed/created/skipped/errors."""
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CsvImportError('The CSV file is empty or has no header row.')

    stages = _stage_lookup()
    fallback_stage = default_stage or Stage.objects.order_by('position', 'id').first()
    created = 0
    skipped = 0
    processed = 0
    errors: list[str] = []

    with transaction.atomic():
        for line_number, row in enumerate(reader, start=2):
            processed += 1
            if processed > MAX_IMPORT_ROWS:
                raise CsvImportError(
                    f'CSV has more than {MAX_IMPORT_ROWS} rows; split the file first.'
                )
            payload = _row_payload(row)
            if not payload:
                continue

            stage_name = ''
            for raw_key, value in row.items():
                if raw_key is not None and value and normalize_header(raw_key) == 'stage':
                    stage_name = str(value).strip()
                    break
            stage = stages.get(stage_name.casefold()) if stage_name else None
            if stage is None:
                stage = fallback_stage
            if stage is None:
                raise CsvImportError('No stages configured; create a stage first.')
            payload['stage'] = stage.pk

            if not payload.get('contact_name'):
                payload['contact_name'] = payload.get('business_name', '')
            if not payload.get('contact_name'):
                skipped += 1
                if len(errors) < MAX_RECORDED_ERRORS:
                    errors.append(
                        f'Row {line_number}: contact_name (or business_name) is required.'
                    )
                if progress:
                    progress(created, skipped, errors, processed)
                continue

            serializer = LeadSerializer(data=payload)
            if not serializer.is_valid():
                skipped += 1
                if len(errors) < MAX_RECORDED_ERRORS:
                    details = '; '.join(
                        f'{field}: {", ".join(messages) if isinstance(messages, list) else messages}'
                        for field, messages in serializer.errors.items()
                    )
                    errors.append(f'Row {line_number}: {details}')
                if progress:
                    progress(created, skipped, errors, processed)
                continue
            serializer.save()
            created += 1
            if progress:
                progress(created, skipped, errors, processed)

    return {
        'processed': processed,
        'created': created,
        'skipped': skipped,
        'errors': errors,
    }


def import_leads_csv(file_obj, default_stage: Stage | None = None) -> dict:
    """Create leads from a CSV upload; returns processed/created/skipped/errors."""
    return import_leads_from_text(_decode_upload(file_obj), default_stage=default_stage)

