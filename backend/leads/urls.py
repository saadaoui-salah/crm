from django.urls import path

from .views import (
    BulkEmailSendView,
    EmailTemplateDetailView,
    EmailTemplateListCreateView,
    EmailTrackingPixelView,
    LeadDetailView,
    LeadListCreateView,
    LeadReorderView,
    SignatureAssetView,
)

urlpatterns = [
    path('leads/', LeadListCreateView.as_view(), name='lead-list-create'),
    path('leads/reorder/', LeadReorderView.as_view(), name='lead-reorder'),
    path('leads/<int:pk>/', LeadDetailView.as_view(), name='lead-detail'),
    path('email-templates/', EmailTemplateListCreateView.as_view(), name='email-template-list-create'),
    path('email-templates/<int:pk>/', EmailTemplateDetailView.as_view(), name='email-template-detail'),
    path('email/send-bulk/', BulkEmailSendView.as_view(), name='email-send-bulk'),
    path('email-tracking/<str:token>.gif', EmailTrackingPixelView.as_view(), name='email-tracking-pixel'),
    path(
        'email-tracking/<str:token>.jpg',
        EmailTrackingPixelView.as_view(),
        {'image_format': 'jpg'},
        name='email-tracking-image',
    ),
    path('email-signature/<str:asset_name>', SignatureAssetView.as_view(), name='email-signature-asset'),
]
