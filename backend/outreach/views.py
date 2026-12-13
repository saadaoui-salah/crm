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
    normalized_email_key,
    render_template,
    smtp_mode,
    valid_email_address,
)
from .models import EmailTemplate
from leads.models import Lead
from .send_jobs import job_snapshot, start_send_job
from .serializers import BulkEmailSendSerializer, EmailTemplateSerializer
from .signature import (
    SIGNATURE_ASSET_DIR,
    signature_fragmented_bytes,
    signature_profile_bytes,
)

logger = logging.getLogger(__name__)

TRANSPARENT_GIF = (
    b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00'
    b'\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
)
PIXEL_HEADERS = {
    'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
    'Pragma': 'no-cache',
    'Expires': '0',
}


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
                logger.warning('Email tracking pixel update failed.', exc_info=True)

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

        service = None
        if batch and not smtp_mode():
            try:
                service = get_gmail_service()
            except GmailSendUnavailable:
                summary.update({'sent': 0, 'failed': 0, 'skipped': len(batch)})
                return Response(
                    {'detail': GMAIL_SEND_AUTHORIZATION_ERROR, 'summary': summary},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

        job_id = start_send_job(
            template,
            batch,
            delay_seconds=data['delay_seconds'],
            gmail_service=service,
        )
        summary.update({'sent': 0, 'failed': 0, 'skipped': 0})
        return Response(
            {
                'dry_run': False,
                'job_id': job_id,
                'total': len(batch),
                'state': 'running',
                'summary': summary,
            },
            status=status.HTTP_200_OK,
        )


class SendJobDetailView(APIView):
    def get(self, request, job_id):
        snapshot = job_snapshot(str(job_id))
        if snapshot is None:
            return Response({'detail': 'Send job not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(snapshot)
