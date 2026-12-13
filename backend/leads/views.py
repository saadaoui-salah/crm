import logging

from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .email_campaigns import (
    GMAIL_SEND_AUTHORIZATION_ERROR,
    GmailSendUnavailable,
    get_gmail_service,
    new_tracking_token,
    normalized_email_key,
    render_html_email,
    render_template,
    safe_gmail_error,
    send_rendered_message,
    tracking_image_url,
    valid_email_address,
)
from .models import STAGE_KEYS, EmailTemplate, Lead
from .serializers import BulkEmailSendSerializer, EmailTemplateSerializer, LeadSerializer
from .signature import (
    SIGNATURE_ASSET_DIR,
    render_signature_text,
    signature_fragmented_bytes,
    signature_profile_bytes,
)

logger = logging.getLogger(__name__)

STAGE_KEYS_SET = set(STAGE_KEYS)

TRANSPARENT_GIF = (
    b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00'
    b'\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
)
PIXEL_HEADERS = {
    'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
    'Pragma': 'no-cache',
    'Expires': '0',
}


class ReorderError(ValueError):
    """Raised when a reorder payload is invalid; mapped to HTTP 400."""


class LeadListCreateView(generics.ListCreateAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    pagination_class = None


class LeadDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    pagination_class = None


class EmailTemplateListCreateView(generics.ListCreateAPIView):
    queryset = EmailTemplate.objects.all()
    serializer_class = EmailTemplateSerializer
    pagination_class = None


class EmailTemplateDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = EmailTemplate.objects.all()
    serializer_class = EmailTemplateSerializer
    pagination_class = None


class EmailTrackingPixelView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, token, image_format='gif'):
        token = str(token or '')[:64]
        if token:
            try:
                with transaction.atomic():
                    lead = (
                        Lead.objects.select_for_update()
                        .filter(email_tracking_token=token)
                        .first()
                    )
                    if lead is not None:
                        updates = {'email_open_count': F('email_open_count') + 1}
                        if not lead.email_seen:
                            updates['email_seen'] = True
                            updates['email_seen_at'] = timezone.now()
                        Lead.objects.filter(pk=lead.pk).update(**updates)
            except Exception:
                logger.warning('Email tracking pixel update failed.')

        if image_format == 'gif' and request.GET.get('profile') == '1':
            image = signature_fragmented_bytes()
            if image:
                return HttpResponse(image, content_type='image/gif', headers=PIXEL_HEADERS)
        if image_format == 'jpg':
            image = signature_profile_bytes()
            if image:
                return HttpResponse(image, content_type='image/jpeg', headers=PIXEL_HEADERS)
            return HttpResponse(status=404)
        return HttpResponse(TRANSPARENT_GIF, content_type='image/gif', headers=PIXEL_HEADERS)


class SignatureAssetView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    ASSETS = {
        'profile.jpg': ('profile.jpg', 'image/jpeg'),
        'avatar.jpg': ('avatar.jpg', 'image/jpeg'),
        'icon-globe.png': ('icon-globe.png', 'image/png'),
        'icon-instagram.png': ('icon-instagram.png', 'image/png'),
        'icon-linkedin.png': ('icon-linkedin.png', 'image/png'),
        'icon-facebook.png': ('icon-facebook.png', 'image/png'),
        'icon-youtube.png': ('icon-youtube.png', 'image/png'),
        'icon-x.png': ('icon-x.png', 'image/png'),
        'icon-globe.gif': ('icon-globe.gif', 'image/gif'),
        'icon-instagram.gif': ('icon-instagram.gif', 'image/gif'),
        'icon-linkedin.gif': ('icon-linkedin.gif', 'image/gif'),
        'icon-facebook.gif': ('icon-facebook.gif', 'image/gif'),
        'icon-youtube.gif': ('icon-youtube.gif', 'image/gif'),
        'icon-x.gif': ('icon-x.gif', 'image/gif'),
        'brand-mark.png': ('brand-mark.png', 'image/png'),
        'portrait-cutout.png': ('portrait-cutout.png', 'image/png'),
        'profile-fragmented.gif': ('profile-fragmented.gif', 'image/gif'),
    }

    def get(self, request, asset_name):
        entry = self.ASSETS.get(asset_name)
        if entry is None:
            return HttpResponse(status=404)
        filename, content_type = entry
        path = SIGNATURE_ASSET_DIR / filename
        if not path.is_file():
            return HttpResponse(status=404)
        return HttpResponse(
            path.read_bytes(),
            content_type=content_type,
            headers={'Cache-Control': 'public, max-age=86400'},
        )


def _eligible_leads(requested_leads, only_not_seen, only_unsent):
    summary = {
        'requested': len(requested_leads),
        'no_email': 0,
        'invalid_email': 0,
        'already_seen': 0,
        'already_sent': 0,
        'duplicate_email': 0,
        'eligible': 0,
    }
    seen_addresses = set()
    eligible = []
    for lead in requested_leads:
        address = str(lead.email or '').strip()
        if not address:
            summary['no_email'] += 1
            continue
        if not valid_email_address(address):
            summary['invalid_email'] += 1
            continue
        key = normalized_email_key(address)
        if key in seen_addresses:
            summary['duplicate_email'] += 1
            continue
        seen_addresses.add(key)
        if only_not_seen and lead.email_seen:
            summary['already_seen'] += 1
            continue
        if only_unsent and lead.email_sent:
            summary['already_sent'] += 1
            continue
        eligible.append(lead)
    summary['eligible'] = len(eligible)
    return eligible, summary


class BulkEmailSendView(APIView):
    def post(self, request):
        serializer = BulkEmailSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        template = get_object_or_404(EmailTemplate, pk=data['template_id'])

        if data['selection'] == 'all':
            requested_leads = list(Lead.objects.order_by('email_seen', 'id'))
        else:
            ordered_ids = list(dict.fromkeys(data['lead_ids']))
            by_id = {lead.pk: lead for lead in Lead.objects.filter(pk__in=ordered_ids)}
            unknown_ids = [lead_id for lead_id in ordered_ids if lead_id not in by_id]
            if unknown_ids:
                shown = ', '.join(str(value) for value in unknown_ids[:20])
                suffix = '…' if len(unknown_ids) > 20 else ''
                return Response(
                    {'lead_ids': [f'Unknown lead ID(s): {shown}{suffix}']},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            requested_leads = [by_id[lead_id] for lead_id in ordered_ids]

        eligible, summary = _eligible_leads(
            requested_leads, data['only_not_seen'], data['only_unsent']
        )
        batch = eligible[: data['limit']]
        summary['batch'] = len(batch)
        summary['truncated'] = len(eligible) > len(batch)

        if data['dry_run']:
            previews = []
            for lead in batch[:3]:
                subject, body = render_template(template, lead)
                previews.append(
                    {
                        'lead_id': lead.pk,
                        'email': lead.email,
                        'subject': subject,
                        'body': body,
                    }
                )
            return Response(
                {
                    'dry_run': True,
                    'summary': summary,
                    'recipients': [
                        {
                            'lead_id': lead.pk,
                            'email': lead.email,
                            'name': lead.business_name or lead.contact_name,
                        }
                        for lead in batch
                    ],
                    'preview': previews,
                },
                status=status.HTTP_200_OK,
            )

        results = []
        sent_count = 0
        failed_count = 0
        skipped_count = 0
        auth_blocked = False

        if batch:
            try:
                service = get_gmail_service()
            except GmailSendUnavailable:
                summary.update({'sent': 0, 'failed': 0, 'skipped': len(batch)})
                return Response(
                    {'detail': GMAIL_SEND_AUTHORIZATION_ERROR, 'summary': summary},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            for lead in batch:
                if auth_blocked:
                    skipped_count += 1
                    results.append(
                        {
                            'lead_id': lead.pk,
                            'email': lead.email,
                            'status': 'skipped',
                            'reason': GMAIL_SEND_AUTHORIZATION_ERROR,
                        }
                    )
                    continue

                token = new_tracking_token()
                subject, body = render_template(template, lead)
                plain_body = body + render_signature_text()
                html_body = render_html_email(body, tracking_image_url(token))

                try:
                    response = send_rendered_message(
                        service,
                        to_email=lead.email,
                        subject=subject,
                        plain_body=plain_body,
                        html_body=html_body,
                    )
                except Exception as exc:
                    reason = safe_gmail_error(exc)
                    Lead.objects.filter(pk=lead.pk).update(
                        email_last_error=reason[:500]
                    )
                    if reason == GMAIL_SEND_AUTHORIZATION_ERROR:
                        auth_blocked = True
                    failed_count += 1
                    results.append(
                        {
                            'lead_id': lead.pk,
                            'email': lead.email,
                            'status': 'failed',
                            'error': reason,
                        }
                    )
                    continue

                with transaction.atomic():
                    Lead.objects.filter(pk=lead.pk).update(
                        email_sent=True,
                        email_seen=False,
                        email_seen_at=None,
                        email_sent_at=timezone.now(),
                        email_last_template=template.name,
                        email_last_error='',
                        email_tracking_token=token,
                        email_message_id=str(response.get('id') or '')[:500],
                        email_thread_id=str(response.get('threadId') or '')[:500],
                        email_send_count=F('email_send_count') + 1,
                    )
                sent_count += 1
                results.append(
                    {
                        'lead_id': lead.pk,
                        'email': lead.email,
                        'status': 'sent',
                        'message_id': str(response.get('id') or '')[:500],
                    }
                )

        summary.update({'sent': sent_count, 'failed': failed_count, 'skipped': skipped_count})
        http_status = status.HTTP_200_OK
        if sent_count == 0 and failed_count > 0 and auth_blocked:
            http_status = status.HTTP_502_BAD_GATEWAY
        return Response(
            {'dry_run': False, 'summary': summary, 'results': results},
            status=http_status,
        )


def _reorder_stages(stages_payload):
    if not isinstance(stages_payload, dict):
        raise ReorderError("'stages' must be an object mapping stage keys to lists of lead IDs.")

    unknown_stages = sorted(str(key) for key in stages_payload if key not in STAGE_KEYS_SET)
    if unknown_stages:
        raise ReorderError(
            'Unknown stage key(s): %s. Known stages: %s.'
            % (', '.join(unknown_stages), ', '.join(STAGE_KEYS))
        )

    submitted_ids = []
    for stage_key, id_list in stages_payload.items():
        if not isinstance(id_list, list):
            raise ReorderError("Stage '%s' must map to a list of lead IDs." % stage_key)
        for lead_id in id_list:
            if isinstance(lead_id, bool) or not isinstance(lead_id, int):
                raise ReorderError(
                    "Stage '%s' contains a non-integer lead ID: %r. IDs must be integers."
                    % (stage_key, lead_id)
                )
            submitted_ids.append(lead_id)

    seen_ids = set()
    duplicate_ids = set()
    for lead_id in submitted_ids:
        if lead_id in seen_ids:
            duplicate_ids.add(lead_id)
        seen_ids.add(lead_id)
    if duplicate_ids:
        raise ReorderError('Duplicate lead ID(s): %s.' % ', '.join(str(i) for i in sorted(duplicate_ids)))

    with transaction.atomic():
        existing_ids = set(Lead.objects.values_list('id', flat=True))

        unknown_ids = sorted(set(submitted_ids) - existing_ids)
        if unknown_ids:
            raise ReorderError('Unknown lead ID(s): %s.' % ', '.join(str(i) for i in unknown_ids))

        missing_ids = sorted(existing_ids - set(submitted_ids))
        if missing_ids:
            raise ReorderError(
                'Missing lead ID(s): %s. Every lead must appear exactly once.' % ', '.join(str(i) for i in missing_ids)
            )

        for stage_key, id_list in stages_payload.items():
            for position, lead_id in enumerate(id_list):
                Lead.objects.filter(pk=lead_id).update(stage=stage_key, order=position)


class LeadReorderView(APIView):
    def post(self, request):
        body = request.data
        if not isinstance(body, dict) or 'stages' not in body:
            return Response(
                {'detail': "Request body must include 'stages': {stage_key: [lead_id, ...], ...}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            _reorder_stages(body['stages'])
        except ReorderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(LeadSerializer(Lead.objects.all(), many=True).data, status=status.HTTP_200_OK)
