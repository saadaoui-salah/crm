"""CSV import/export endpoints for leads."""

from django.http import HttpResponse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .csv_io import export_leads_csv
from .import_jobs import job_snapshot, start_import_job
from .models import Lead, Stage
from .views_leads import InvalidQuery, apply_lead_filters

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class LeadExportView(APIView):
    """Download leads as CSV, honoring the same filters as the pool."""

    def get(self, request):
        try:
            queryset = apply_lead_filters(Lead.objects.all(), request.query_params)
        except InvalidQuery as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        content = export_leads_csv(queryset.order_by('-created_at', '-id'))
        response = HttpResponse(content, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="leads.csv"'
        return response


class LeadImportView(APIView):
    """Start a background import from a multipart CSV upload (field ``file``)."""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get('file')
        if upload is None:
            return Response(
                {'detail': "CSV file is required (multipart field 'file')."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if upload.size > MAX_UPLOAD_BYTES:
            return Response(
                {'detail': 'CSV file is larger than 20 MB.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stage_id = None
        raw_stage = request.data.get('stage')
        if raw_stage not in (None, ''):
            try:
                stage_id = int(raw_stage)
            except (TypeError, ValueError):
                stage_id = None
            if stage_id is None or not Stage.objects.filter(pk=stage_id).exists():
                raise ValidationError({'stage': 'Stage not found.'})

        job_id = start_import_job(upload.read(), upload.name or 'leads.csv', stage_id)
        return Response(
            {'job_id': job_id, 'state': 'running'}, status=status.HTTP_202_ACCEPTED
        )


class LeadImportJobView(APIView):
    def get(self, request, job_id):
        snapshot = job_snapshot(str(job_id))
        if snapshot is None:
            return Response({'detail': 'Import job not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(snapshot)
