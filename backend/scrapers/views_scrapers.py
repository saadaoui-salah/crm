"""Scraper registry, launch, stop and run-history endpoints."""

from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ScraperRun
from .scraper_registry import (
    ScraperArgumentError,
    ScraperBusy,
    ScraperConfigurationError,
    definitions,
    get_definition,
)
from .scraper_runner import (
    LOG_DETAIL_TAIL_BYTES,
    ensure_stale_runs_marked,
    serialize_run,
    start_run,
    stop_run,
)


class ScraperListView(APIView):
    def get(self, request):
        return Response(
            {
                'scrapers': [
                    {
                        'id': entry['id'],
                        'name': entry['name'],
                        'description': entry['description'],
                        'args_spec': entry['args_spec'],
                    }
                    for entry in definitions()
                ]
            }
        )


class ScraperRunStartView(APIView):
    def post(self, request, scraper_id):
        definition = get_definition(scraper_id)
        if definition is None:
            return Response({'detail': 'Scraper not found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            run = start_run(definition, request.data.get('args'))
        except ScraperBusy as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        except ScraperArgumentError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except ScraperConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except FileNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {'run_id': run.pk, 'status': run.status}, status=status.HTTP_201_CREATED
        )


class ScraperRunListView(APIView):
    def get(self, request):
        ensure_stale_runs_marked()
        runs = ScraperRun.objects.all()[:100]
        return Response([serialize_run(run) for run in runs])


class ScraperRunDetailView(APIView):
    def get(self, request, run_id):
        run = ScraperRun.objects.filter(pk=run_id).first()
        if run is None:
            return Response({'detail': 'Run not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(serialize_run(run, LOG_DETAIL_TAIL_BYTES, include_items=True))


class ScraperRunStopView(APIView):
    def post(self, request, run_id):
        run = ScraperRun.objects.filter(pk=run_id).first()
        if run is None:
            return Response({'detail': 'Run not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not stop_run(run):
            return Response(
                {'detail': 'Run is not running.'}, status=status.HTTP_400_BAD_REQUEST
            )
        return Response({'status': ScraperRun.STATUS_STOPPED})
