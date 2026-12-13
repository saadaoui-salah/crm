from django.urls import path

from .views import (
    BulkEmailSendView,
    EmailTemplateDetailView,
    EmailTemplateListCreateView,
    EmailTrackingPixelView,
    SendJobDetailView,
    SignatureAssetView,
)
from .views_signature import (
    SignatureDetailView,
    SignaturePreviewView,
    SignatureUploadView,
)

urlpatterns = [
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
