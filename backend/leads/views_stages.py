"""Stage CRUD and reordering endpoints."""

from django.db import transaction
from django.db.models import Count
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Stage
from .serializers import StageSerializer

# Meta.ordering is dropped by Django on grouped (annotate) queries, so the
# position ordering is applied explicitly.
STAGE_ORDERING = ['position', 'id']


def annotated_stages():
    return Stage.objects.annotate(lead_count=Count('leads')).order_by(*STAGE_ORDERING)


class StageListCreateView(generics.ListCreateAPIView):
    serializer_class = StageSerializer
    pagination_class = None

    def get_queryset(self):
        return annotated_stages()


class StageDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StageSerializer
    pagination_class = None

    def get_queryset(self):
        return annotated_stages()

    def destroy(self, request, *args, **kwargs):
        stage = self.get_object()
        lead_count = stage.leads.count()
        if lead_count:
            return Response(
                {'detail': f'Stage has {lead_count} leads'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        self.perform_destroy(stage)
        return Response(status=status.HTTP_204_NO_CONTENT)


class StageReorderView(APIView):
    """Set position = index for every stage; payload must contain all ids."""

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        order = body.get('order')
        if not isinstance(order, list):
            return Response(
                {'detail': "'order' must be a list of stage ids."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        stage_ids = []
        for value in order:
            if isinstance(value, bool) or not isinstance(value, int):
                return Response(
                    {'detail': 'order must contain integer stage ids only.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            stage_ids.append(value)

        duplicates = sorted(
            {stage_id for stage_id in stage_ids if stage_ids.count(stage_id) > 1}
        )
        if duplicates:
            return Response(
                {'detail': 'Duplicate stage ID(s): %s.'
                           % ', '.join(str(i) for i in duplicates)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing_ids = set(Stage.objects.values_list('id', flat=True))
        unknown_ids = sorted(set(stage_ids) - existing_ids)
        if unknown_ids:
            return Response(
                {'detail': 'Unknown stage ID(s): %s.'
                           % ', '.join(str(i) for i in unknown_ids)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        missing_ids = sorted(existing_ids - set(stage_ids))
        if missing_ids:
            return Response(
                {'detail': 'Missing stage ID(s): %s. Every stage must appear exactly once.'
                           % ', '.join(str(i) for i in missing_ids)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            for position, stage_id in enumerate(stage_ids):
                Stage.objects.filter(pk=stage_id).update(position=position)

        stages = annotated_stages()
        return Response(StageSerializer(stages, many=True).data, status=status.HTTP_200_OK)
