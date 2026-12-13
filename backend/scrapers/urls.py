from django.urls import path

from .views_scrapers import (
    ScraperListView,
    ScraperRunDetailView,
    ScraperRunListView,
    ScraperRunStartView,
    ScraperRunStopView,
)

urlpatterns = [
    path('scrapers/', ScraperListView.as_view(), name='scraper-list'),
    path('scrapers/runs/', ScraperRunListView.as_view(), name='scraper-run-list'),
    path('scrapers/runs/<int:run_id>/', ScraperRunDetailView.as_view(), name='scraper-run-detail'),
    path('scrapers/runs/<int:run_id>/stop/', ScraperRunStopView.as_view(), name='scraper-run-stop'),
    path('scrapers/<int:scraper_id>/run/', ScraperRunStartView.as_view(), name='scraper-run-start'),
]
