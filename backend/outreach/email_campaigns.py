"""Rendering, validation, and Gmail sending helpers for email campaigns.

Never sends anything itself in tests; callers inject/mock `_gmail_service`.
Secrets (OAuth tokens, credentials, raw Gmail responses) are never logged or
returned to clients. Nothing in here mutates kanban `stage`.
"""

from __future__ import annotations

import base64
import html
import logging
import os
import re
import uuid
from email.message import EmailMessage

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email

from .signature import render_signature_html

logger = logging.getLogger(__name__)

# --- Constants -------------------------------------------------------------

GMAIL_SEND_SCOPE = 'https://www.googleapis.com/auth/gmail.send'
GMAIL_SEND_AUTHORIZATION_ERROR = 'Gmail send authorization unavailable'
GMAIL_TOKEN_PATH_ENV = 'GMAIL_SEND_TOKEN_PATH'
DEFAULT_GMAIL_TOKEN_PATH = r'C:\Users\info\coding\sc_projects\scrapers\gmail_send_token.json'

EMAIL_TRACKING_BASE_URL_ENV = 'EMAIL_TRACKING_BASE_URL'
DEFAULT_EMAIL_TRACKING_BASE_URL = 'http://127.0.0.1:8000'

MAX_TEMPLATE_SUBJECT_LENGTH = 500
MAX_TEMPLATE_BODY_LENGTH = 10000
MAX_RENDERED_SUBJECT_LENGTH = 500
MAX_RENDERED_BODY_LENGTH = 50000
MAX_EMAIL_LENGTH = 254
MAX_ERROR_LENGTH = 300
MAX_BULK_EMAILS = 500

# Statuses
STATUS_SENT = 'sent'
STATUS_FAILED = 'failed'
STATUS_SKIPPED = 'skipped'

# Selections accepted by POST /api/email/send-bulk/
SELECTIONS = {'all', 'selected', 'not_seen', 'not_sent', 'sent_not_seen', 'seen', 'failed'}
NOT_SEEN_SELECTIONS = {'not_seen'}

# --- Placeholders ------------------------------------------------------------

PLACEHOLDERS = (
    '[Company Name]',
    '[First Name]',
    '[Website]',
    '[Email]',
    '[Phone]',
    '[Business Category]',
    '[Address]',
    '[Project Title]',
)

FIRST_NAME_FALLBACK = 'there'

_CRLF_RE = re.compile(r'[\r\n]+')
_SENSITIVE_RE = re.compile(
    r'(?i)\b(token|secret|password|passwd|api[-_ ]?key|apikey|authorization|'
    r'bearer|credential|credentials|private[-_ ]?key|client[-_ ]?secret|'
    r'refresh[-_ ]?token|access[-_ ]?token)\b[=:\s]+\S+'
)
_BEARER_RE = re.compile(r'(?i)\bbearer\s+\S+')
_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')


class GmailSendUnavailable(Exception):
    """Shared Gmail authorization/config problem; no lead was attempted."""


# --- Sanitization ------------------------------------------------------------


def clean_inline(value, max_length: int | None = None) -> str:
    """Strip CR/LF + trim; optionally clamp length. Prevents header injection."""
    text = _CRLF_RE.sub(' ', str(value or '')).strip()
    if max_length is not None:
        text = text[:max_length]
    return text


def sanitize_subject(value) -> str:
    """Single-line subject, length-clamped to a safe rendered maximum."""
    return clean_inline(value, MAX_RENDERED_SUBJECT_LENGTH)


def sanitize_error_message(message, max_length: int = MAX_ERROR_LENGTH) -> str:
    """Scrub secrets / raw responses / PII noise from an error message."""
    text = _CRLF_RE.sub(' ', str(message or '')).strip()
    text = _BEARER_RE.sub('Bearer REDACTED', text)
    text = _SENSITIVE_RE.sub(r'\1 REDACTED', text)
    text = _EMAIL_RE.sub('[email]', text)
    if len(text) > max_length:
        text = text[:max_length].rstrip() + '…'
    return text or 'Unknown error'


def safe_gmail_error(exc: Exception) -> str:
    """Map any Gmail exception to a short sanitized message; never raw output."""
    if isinstance(exc, GmailSendUnavailable):
        return GMAIL_SEND_AUTHORIZATION_ERROR
    status_code = getattr(exc, 'status_code', None)
    resp = getattr(exc, 'resp', None)
    if resp is not None and status_code is None:
        status_code = getattr(resp, 'status', None)
    if status_code in (401, 403):
        return GMAIL_SEND_AUTHORIZATION_ERROR
    if status_code == 429:
        return 'Gmail rate limit exceeded; not retried'
    return 'Gmail send failed'


# --- Recipient validation ----------------------------------------------------


def trimmed_email(value) -> str:
    return str(value or '').strip()


def normalized_email_key(value) -> str:
    return trimmed_email(value).casefold()


def valid_email_address(value) -> bool:
    address = trimmed_email(value)
    if not address or len(address) > MAX_EMAIL_LENGTH:
        return False
    if re.search(r'[\r\n\t ]', address):
        return False
    if '@' not in address:
        return False
    try:
        validate_email(address)
    except DjangoValidationError:
        return False
    return True


# --- Template rendering ------------------------------------------------------


def _lead_company_name(lead) -> str:
    return (
        clean_inline(getattr(lead, 'business_name', ''))
        or clean_inline(getattr(lead, 'company_name', ''))
        or clean_inline(getattr(lead, 'contact_name', ''))
    )


def rendered_first_name(lead) -> str:
    """First word of contact_name ONLY when it looks like a person's name.

    Scraped leads have contact_name == business_name == company; we never
    invent a personal name. Falls back to 'there'.
    """
    contact = clean_inline(getattr(lead, 'contact_name', ''))
    if not contact:
        return FIRST_NAME_FALLBACK
    nc = contact.casefold()
    business = clean_inline(getattr(lead, 'business_name', '')).casefold()
    company = clean_inline(getattr(lead, 'company_name', '')).casefold()
    known_names = {name for name in (business, company) if name}
    for known in known_names:
        if nc == known or known in nc or nc in known:
            return FIRST_NAME_FALLBACK
    first_token = contact.split()[0].strip(',;:').strip()
    if not first_token:
        return FIRST_NAME_FALLBACK
    # Don't invent a name from business-like first words.
    return first_token


def placeholder_values(lead) -> dict[str, str]:
    return {
        '[Company Name]': _lead_company_name(lead),
        '[First Name]': rendered_first_name(lead),
        '[Website]': clean_inline(getattr(lead, 'website', '')),
        '[Email]': trimmed_email(getattr(lead, 'email', '')).replace('\r', '').replace('\n', ''),
        '[Phone]': clean_inline(getattr(lead, 'phone', '')),
        '[Business Category]': clean_inline(getattr(lead, 'business_category', '')),
        '[Address]': clean_inline(getattr(lead, 'business_address', '')),
        '[Project Title]': clean_inline(getattr(lead, 'project_title', '')),
    }


def render_text(template_text: str, lead) -> str:
    """Replace placeholders; placeholder VALUES can't inject CR/LF."""
    rendered = str(template_text or '')
    for key, value in placeholder_values(lead).items():
        rendered = rendered.replace(key, value)
    return rendered


def render_subject(template_subject: str, lead) -> str:
    subject = render_text(clean_inline(template_subject), lead)
    return sanitize_subject(subject)


def render_body(template_body: str, lead) -> str:
    body = str(template_body or '').replace('\r\n', '\n').replace('\r', '\n')
    rendered = render_text(body, lead)
    if len(rendered) > MAX_RENDERED_BODY_LENGTH:
        rendered = rendered[:MAX_RENDERED_BODY_LENGTH]
    return rendered


def plain_body_to_html(text: str) -> str:
    """Escape HTML and convert newlines to <br>; lists not required."""
    normalized = str(text or '').replace('\r\n', '\n').replace('\r', '\n')
    escaped = html.escape(normalized)
    return escaped.replace('\n', '<br>\n')


def render_template(template, lead) -> tuple[str, str]:
    """Return (rendered_subject, rendered_plain_body)."""
    subject = render_subject(getattr(template, 'subject', ''), lead)
    body = render_body(getattr(template, 'body', ''), lead)
    return subject, body


def tracking_base_url() -> str:
    configured = os.environ.get(EMAIL_TRACKING_BASE_URL_ENV, '').strip()
    return (configured or DEFAULT_EMAIL_TRACKING_BASE_URL).rstrip('/')


def tracking_pixel_url(token: str) -> str:
    return f'{tracking_base_url()}/api/email-tracking/{token}.gif'


def tracking_image_url(token: str) -> str:
    """Serves the animated signature portrait through the tracking endpoint."""
    return f'{tracking_base_url()}/api/email-tracking/{token}.gif?profile=1'


def new_tracking_token() -> str:
    return uuid.uuid4().hex


# --- Signature ----------------------------------------------------------------


def render_html_email(rendered_plain_body: str, tracking_url: str) -> str:
    asset_base_url = f'{tracking_base_url()}/api/email-signature'
    return (
        '<!DOCTYPE html>\n'
        '<html><head>'
        '<meta name="color-scheme" content="light dark">'
        '<meta name="supported-color-schemes" content="light dark">'
        '</head><body style="margin:0; padding:0; background-color:#ffffff;">\n'
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;'
        'line-height:1.5;color:#111827;">'
        + plain_body_to_html(rendered_plain_body)
        + '</div>\n'
        + render_signature_html(tracking_url, asset_base_url)
        + '\n</body></html>'
    )


# --- Gmail sending ------------------------------------------------------------


def _gmail_token_path() -> str:
    return os.environ.get(GMAIL_TOKEN_PATH_ENV, '').strip() or DEFAULT_GMAIL_TOKEN_PATH


def get_gmail_service():
    """Build an authorized Gmail client; raise GmailSendUnavailable on any issue.

    Token file contents are never read by callers, printed, or logged.
    """
    token_path = _gmail_token_path()
    if not os.path.exists(token_path):
        raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR)
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except Exception as exc:  # pragma: no cover - dependency guard
        raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR) from exc

    try:
        credentials = Credentials.from_authorized_user_file(token_path)
    except Exception as exc:
        raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR) from exc

    scopes = set(getattr(credentials, 'scopes', None) or [])
    scopes.update(getattr(credentials, 'granted_scopes', None) or [])
    if scopes and GMAIL_SEND_SCOPE not in scopes:
        raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR)
    if not scopes:
        # Can't verify scope locally; let Gmail itself enforce it.
        logger.info('Gmail token scope list unavailable; relying on server-side scope checks.')

    if not credentials.valid:
        if getattr(credentials, 'expired', False) and getattr(credentials, 'refresh_token', None):
            try:
                credentials.refresh(Request())  # in-memory only; token file untouched
            except Exception as exc:
                raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR) from exc
        else:
            raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR)

    try:
        return build('gmail', 'v1', credentials=credentials, cache_discovery=False)
    except Exception as exc:
        raise GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR) from exc


def send_rendered_message(service, *, to_email: str, subject: str, plain_body: str, html_body: str) -> dict:
    """Send one message; returns Gmail response dict. No From spoofing."""
    address = trimmed_email(to_email).lower()
    message = EmailMessage()
    message['To'] = address
    message['Subject'] = sanitize_subject(subject)
    # Deliberately NO From / In-Reply-To headers; Gmail uses the authorized account.
    message.set_content(plain_body)
    message.add_alternative(html_body, subtype='html')
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode('ascii')
    response = service.users().messages().send(userId='me', body={'raw': raw}).execute()
    return response if isinstance(response, dict) else {}


def smtp_mode() -> bool:
    from django.conf import settings

    return str(getattr(settings, 'EMAIL_SEND_MODE', 'gmail-api')).strip().lower() == 'smtp'


def build_email_message(*, to_email: str, subject: str, plain_body: str, html_body: str) -> EmailMessage:
    """Compose the To/Subject/plain+html message shared by SMTP and tests."""
    address = trimmed_email(to_email).lower()
    message = EmailMessage()
    message['To'] = address
    message['Subject'] = sanitize_subject(subject)
    message.set_content(plain_body)
    message.add_alternative(html_body, subtype='html')
    return message


def send_smtp_message(*, to_email: str, subject: str, plain_body: str, html_body: str) -> dict:
    """Send through SMTP (any provider). Credentials are never logged."""
    import smtplib

    from django.conf import settings

    message = build_email_message(
        to_email=to_email, subject=subject, plain_body=plain_body, html_body=html_body
    )
    from_address = str(getattr(settings, 'EMAIL_USERNAME', '') or '').strip()
    if from_address:
        message['From'] = from_address

    host = getattr(settings, 'EMAIL_HOST', '')
    port = int(getattr(settings, 'EMAIL_PORT', 587) or 587)
    timeout = int(getattr(settings, 'EMAIL_TIMEOUT', 30) or 30)
    with smtplib.SMTP(host, port, timeout=timeout) as server:
        if getattr(settings, 'EMAIL_USE_TLS', True):
            server.starttls()
        if from_address:
            server.login(from_address, getattr(settings, 'EMAIL_PASSWORD', ''))
        server.send_message(message)
    return {}


def send_email_message(*, to_email: str, subject: str, plain_body: str, html_body: str, gmail_service=None) -> dict:
    """Dispatch one message to the configured transport (SMTP or Gmail API)."""
    if smtp_mode():
        return send_smtp_message(
            to_email=to_email, subject=subject, plain_body=plain_body, html_body=html_body
        )
    return send_rendered_message(
        gmail_service,
        to_email=to_email,
        subject=subject,
        plain_body=plain_body,
        html_body=html_body,
    )


def log_sanitized(message: str, exc: Exception) -> None:
    try:
        safe_detail = sanitize_error_message(str(exc))
    except Exception:
        safe_detail = exc.__class__.__name__
    logger.warning('%s: %s', message, safe_detail)
