from rest_framework import serializers

from .email_campaigns import MAX_BULK_EMAILS
from .models import EmailSignature, EmailTemplate

MAX_TEMPLATE_BODY_LENGTH = 10000


class EmailTemplateSerializer(serializers.ModelSerializer):
    name = serializers.CharField(required=True, max_length=200)
    subject = serializers.CharField(required=True, max_length=500, allow_blank=False)
    body = serializers.CharField(required=False, allow_blank=True, max_length=MAX_TEMPLATE_BODY_LENGTH)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = EmailTemplate
        fields = ['id', 'name', 'subject', 'body', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class BulkEmailSendSerializer(serializers.Serializer):
    template_id = serializers.IntegerField(min_value=1)
    selection = serializers.ChoiceField(choices=['selected', 'all'], default='selected')
    lead_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        allow_empty=False,
        max_length=20000,
    )
    only_not_seen = serializers.BooleanField(default=True)
    only_unsent = serializers.BooleanField(default=True)
    limit = serializers.IntegerField(min_value=1, max_value=MAX_BULK_EMAILS, default=100)
    dry_run = serializers.BooleanField(default=False)
    delay_seconds = serializers.IntegerField(
        min_value=0, max_value=3600, required=False, default=5
    )

    def validate(self, attrs):
        if attrs['selection'] == 'selected' and not attrs.get('lead_ids'):
            raise serializers.ValidationError(
                {'lead_ids': 'lead_ids is required when selection is selected.'}
            )
        if attrs['selection'] != 'selected' and attrs.get('lead_ids'):
            raise serializers.ValidationError(
                {'lead_ids': 'lead_ids may only be used with selection=selected.'}
            )
        return attrs


class EmailSignatureSerializer(serializers.ModelSerializer):
    name = serializers.CharField(required=True, allow_blank=False, max_length=200)
    role = serializers.CharField(required=True, allow_blank=False, max_length=200)
    company = serializers.CharField(required=True, allow_blank=False, max_length=200)
    email = serializers.EmailField(required=True)

    class Meta:
        model = EmailSignature
        fields = ['name', 'role', 'company', 'email']
