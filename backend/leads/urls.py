from django.urls import path

from .views_leads import (
    LeadBulkMoveView,
    LeadCategoriesView,
    LeadDetailView,
    LeadListCreateView,
    LeadPoolView,
    LeadReorderView,
)
from .views_csv import LeadExportView, LeadImportJobView, LeadImportView
from .views_stages import StageDetailView, StageListCreateView, StageReorderView

urlpatterns = [
    path('leads/', LeadListCreateView.as_view(), name='lead-list-create'),
    path('leads/import/', LeadImportView.as_view(), name='lead-import'),
    path('leads/import-jobs/<str:job_id>/', LeadImportJobView.as_view(), name='lead-import-job'),
    path('leads/export/', LeadExportView.as_view(), name='lead-export'),
    path('leads/pool/', LeadPoolView.as_view(), name='lead-pool'),
    path('leads/categories/', LeadCategoriesView.as_view(), name='lead-categories'),
    path('leads/bulk-move/', LeadBulkMoveView.as_view(), name='lead-bulk-move'),
    path('leads/reorder/', LeadReorderView.as_view(), name='lead-reorder'),
    path('leads/<int:pk>/', LeadDetailView.as_view(), name='lead-detail'),
    path('stages/', StageListCreateView.as_view(), name='stage-list-create'),
    path('stages/reorder/', StageReorderView.as_view(), name='stage-reorder'),
    path('stages/<int:pk>/', StageDetailView.as_view(), name='stage-detail'),
]
