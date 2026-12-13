from django.urls import path

from .views import (
    BulkEmailSendView,
    EmailTemplateDetailView,
    EmailTemplateListCreateView,
    EmailTrackingPixelView,
    SendJobDetailView,
    SignatureAssetView,
)
from .views_leads import (
    LeadBulkMoveView,
    LeadCategoriesView,
    LeadDetailView,
    LeadListCreateView,
    LeadPoolView,
    LeadReorderView,
)
from .views_scrapers import (
    ScraperListView,
    ScraperRunDetailView,
    ScraperRunListView,
    ScraperRunStartView,
    ScraperRunStopView,
)
from .views_signature import (
    SignatureDetailView,
    SignaturePreviewView,
    SignatureUploadView,
)
from .views_stages import StageDetailView, StageListCreateView, StageReorderView

urlpatterns = [
    path('leads/', LeadListCreateView.as_view(), name='lead-list-create'),
    path('leads/pool/', LeadPoolView.as_view(), name='lead-pool'),
    path('leads/categories/', LeadCategoriesView.as_view(), name='lead-categories'),
    path('leads/bulk-move/', LeadBulkMoveView.as_view(), name='lead-bulk-move'),
    path('leads/reorder/', LeadReorderView.as_view(), name='lead-reorder'),
    path('leads/<int:pk>/', LeadDetailView.as_view(), name='lead-detail'),
    path('stages/', StageListCreateView.as_view(), name='stage-list-create'),
    path('stages/reorder/', StageReorderView.as_view(), name='stage-reorder'),
    path('stages/<int:pk>/', StageDetailView.as_view(), name='stage-detail'),
    path('scrapers/', ScraperListView.as_view(), name='scraper-list'),
    path('scrapers/runs/', ScraperRunListView.as_view(), name='scraper-run-list'),
    path('scrapers/runs/<int:run_id>/', ScraperRunDetailView.as_view(), name='scraper-run-detail'),
    path('scrapers/runs/<int:run_id>/stop/', ScraperRunStopView.as_view(), name='scraper-run-stop'),
    path('scrapers/<int:scraper_id>/run/', ScraperRunStartView.as_view(), name='scraper-run-start'),
    path('email-templates/', EmailTemplateListCreateView.as_view(), name='email-template-list-create'),
    path('email-templates/<int:pk>/', EmailTemplateDetailView.as_view(), name='email-template-detail'),
    path('email/send-bulk/', BulkEmailSendView.as_view(), name='email-send-bulk'),
    path('email/send-jobs/<str:job_id>/', SendJobDetailView.as_view(), name='email-send-job'),
    path('email-tracking/<str:token>.gif', EmailTrackingPixelView.as_view(), name='email-tracking-pixel'),
    path(
        'email-tracking/<str:token>.jpg',
        EmailTrackingPixelView.as_view(),
        {'image_format': 'jpg'},
        name='email-tracking-image',
    ),
    path('email-signature/<str:asset_name>', SignatureAssetView.as_view(), name='email-signature-asset'),
    path('signature/', SignatureDetailView.as_view(), name='signature-detail'),
    path('signature/preview/', SignaturePreviewView.as_view(), name='signature-preview'),
    path('signature/upload/', SignatureUploadView.as_view(), name='signature-upload'),
]
