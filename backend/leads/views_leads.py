"""Lead list/create, detail, filters, pool, categories, bulk-move, reorder."""

from django.db import transaction
from django.db.models import Max, Q
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Lead, Stage
from .serializers import LeadSerializer

TRUE_VALUES = {'true', '1', 'yes'}
FALSE_VALUES = {'false', '0', 'no'}

BOOL_FILTERS = (
    ('has_email', 'email'),
    ('has_website', 'website'),
    ('has_phone', 'phone'),
)


class ReorderError(ValueError):
    """Raised when a reorder payload is invalid; mapped to HTTP 400."""


class InvalidQuery(ValueError):
    """Raised when a query-string filter is malformed; mapped to HTTP 400."""


def apply_lead_filters(queryset, params):
    """Apply stage/category/has_*/search filters; raise InvalidQuery on bad input."""
    stage = params.get('stage')
    if stage not in (None, ''):
        try:
            stage_id = int(str(stage).strip())
        except (TypeError, ValueError):
            raise InvalidQuery("'stage' must be a stage id (integer).")
        queryset = queryset.filter(stage_id=stage_id)

    category = params.get('category')
    if category:
        queryset = queryset.filter(business_category=category)

    for flag, field in BOOL_FILTERS:
        raw = params.get(flag)
        if raw in (None, ''):
            continue
        value = str(raw).strip().lower()
        if value in TRUE_VALUES:
            queryset = queryset.exclude(**{field: ''})
        elif value in FALSE_VALUES:
            queryset = queryset.filter(**{field: ''})

    search = params.get('search')
    if search:
        queryset = queryset.filter(
            Q(contact_name__icontains=search)
            | Q(business_name__icontains=search)
            | Q(company_name__icontains=search)
            | Q(email__icontains=search)
        )
    return queryset


def parse_positive_int(params, name, default):
    raw = params.get(name)
    if raw in (None, ''):
        return default
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        raise InvalidQuery(f"'{name}' must be a positive integer.")
    if value < 1:
        raise InvalidQuery(f"'{name}' must be a positive integer.")
    return value


class LeadListCreateView(generics.ListCreateAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    pagination_class = None

    def get_queryset(self):
        try:
            return apply_lead_filters(Lead.objects.all(), self.request.query_params)
        except InvalidQuery as exc:
            raise ValidationError({'detail': str(exc)})


class LeadDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    pagination_class = None


class LeadPoolView(APIView):
    """Server-side paginated lead pool, newest first."""

    def get(self, request):
        try:
            page = parse_positive_int(request.query_params, 'page', 1)
            page_size = parse_positive_int(request.query_params, 'page_size', 50)
            queryset = apply_lead_filters(Lead.objects.all(), request.query_params)
        except InvalidQuery as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        count = queryset.count()
        start = (page - 1) * page_size
        results = list(queryset.order_by('-created_at', '-id')[start:start + page_size])
        return Response(
            {'count': count, 'results': LeadSerializer(results, many=True).data}
        )


class LeadCategoriesView(APIView):
    """Distinct, non-empty business_category values, sorted."""

    def get(self, request):
        values = (
            Lead.objects.exclude(business_category='')
            .order_by()  # drop Meta.ordering: it would defeat DISTINCT
            .values_list('business_category', flat=True)
            .distinct()
        )
        return Response(sorted(values))


class LeadBulkMoveView(APIView):
    """Move leads to a stage, appending each to the end of that stage."""

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        raw_ids = body.get('lead_ids')
        if not isinstance(raw_ids, list):
            return Response(
                {'detail': 'lead_ids is required and must be a list of ids.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        lead_ids = []
        for value in raw_ids:
            if isinstance(value, bool) or not isinstance(value, int):
                return Response(
                    {'detail': 'lead_ids must be a list of integer lead ids.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            lead_ids.append(value)
        lead_ids = list(dict.fromkeys(lead_ids))

        raw_stage = body.get('stage')
        if isinstance(raw_stage, bool):
            raw_stage = None
        try:
            stage_id = int(str(raw_stage).strip())
        except (TypeError, ValueError):
            return Response(
                {'detail': "'stage' must be a stage id (integer)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target = Stage.objects.filter(pk=stage_id).first()
        if target is None:
            return Response(
                {'detail': 'Stage not found.'}, status=status.HTTP_400_BAD_REQUEST
            )

        updated = 0
        with transaction.atomic():
            base = Lead.objects.filter(stage_id=target.pk).aggregate(
                max_order=Max('order')
            )['max_order']
            position = 0 if base is None else base + 1
            leads = {lead.pk: lead for lead in Lead.objects.filter(pk__in=lead_ids)}
            for lead_id in lead_ids:
                lead = leads.get(lead_id)
                if lead is None:
                    continue
                Lead.objects.filter(pk=lead_id).update(
                    stage_id=target.pk, order=position
                )
                position += 1
                updated += 1
        return Response({'updated': updated})


def _reorder_stages(stages_payload):
    if not isinstance(stages_payload, dict):
        raise ReorderError("'stages' must be an object mapping stage ids to lists of lead IDs.")

    stage_objects = {}
    for key in stages_payload:
        if isinstance(key, bool):
            raise ReorderError('Unknown stage ID(s): %s.' % key)
        try:
            stage_id = int(str(key).strip())
        except (TypeError, ValueError):
            raise ReorderError('Unknown stage ID(s): %s.' % key)
        stage_objects[key] = stage_id

    existing_stages = {stage.pk: stage for stage in Stage.objects.all()}
    unknown_stages = sorted(
        {stage_id for stage_id in stage_objects.values() if stage_id not in existing_stages}
    )
    if unknown_stages:
        raise ReorderError(
            'Unknown stage ID(s): %s.' % ', '.join(str(value) for value in unknown_stages)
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
            stage = existing_stages[stage_objects[stage_key]]
            for position, lead_id in enumerate(id_list):
                Lead.objects.filter(pk=lead_id).update(stage_id=stage.pk, order=position)


class LeadReorderView(APIView):
    def post(self, request):
        body = request.data
        if not isinstance(body, dict) or 'stages' not in body:
            return Response(
                {'detail': "Request body must include 'stages': {stage_id: [lead_id, ...], ...}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            _reorder_stages(body['stages'])
        except ReorderError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(LeadSerializer(Lead.objects.all(), many=True).data, status=status.HTTP_200_OK)
