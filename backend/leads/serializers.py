from decimal import Decimal

from django.db import transaction
from django.db.models import Max
from rest_framework import serializers

from .email_campaigns import MAX_BULK_EMAILS
from .models import PRIORITIES, PROJECT_TYPES, SOURCES, STAGES, EmailTemplate, Lead

RATING_MIN = Decimal('0')
RATING_MAX = Decimal('5')


class NullableDecimalField(serializers.DecimalField):
    """DecimalField that treats blank string input as null."""

    def validate_empty_values(self, data):
        if isinstance(data, str) and data.strip() == '':
            return (True, None)
        return super().validate_empty_values(data)


class NullableIntegerField(serializers.IntegerField):
    """IntegerField that treats blank string input as null."""

    def validate_empty_values(self, data):
        if isinstance(data, str) and data.strip() == '':
            return (True, None)
        return super().validate_empty_values(data)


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


class LeadSerializer(serializers.ModelSerializer):
    contact_name = serializers.CharField(required=True, max_length=200)
    business_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=50)
    company = serializers.CharField(required=False, allow_blank=True, max_length=200)
    address = serializers.CharField(required=False, allow_blank=True, max_length=500)
    business_category = serializers.CharField(required=False, allow_blank=True, max_length=200)
    website = serializers.CharField(required=False, allow_blank=True, max_length=500)
    google_maps_url = serializers.CharField(required=False, allow_blank=True, max_length=2048)
    project_title = serializers.CharField(required=True, max_length=300)
    project_type = serializers.ChoiceField(choices=PROJECT_TYPES, required=False)
    budget = serializers.IntegerField(required=False, min_value=0)
    source = serializers.ChoiceField(choices=SOURCES, required=False)
    priority = serializers.ChoiceField(choices=PRIORITIES, required=False)
    stage = serializers.ChoiceField(choices=STAGES, required=False)
    order = serializers.IntegerField(read_only=True)
    rating = NullableDecimalField(
        max_digits=3,
        decimal_places=1,
        min_value=RATING_MIN,
        max_value=RATING_MAX,
        required=False,
        allow_null=True,
    )
    reviews_count = NullableIntegerField(required=False, min_value=0, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    email_sent = serializers.BooleanField(read_only=True)
    email_seen = serializers.BooleanField(read_only=True)
    email_sent_at = serializers.DateTimeField(read_only=True, allow_null=True)
    email_seen_at = serializers.DateTimeField(read_only=True, allow_null=True)
    email_last_template = serializers.CharField(read_only=True)
    email_last_error = serializers.CharField(read_only=True)
    email_tracking_token = serializers.CharField(read_only=True)
    email_status = serializers.SerializerMethodField()
    email_send_count = serializers.IntegerField(read_only=True)
    email_open_count = serializers.IntegerField(read_only=True)
    email_message_id = serializers.CharField(read_only=True)
    email_thread_id = serializers.CharField(read_only=True)

    class Meta:
        model = Lead
        fields = [
            'id',
            'contact_name',
            'business_name',
            'email',
            'phone',
            'company',
            'address',
            'business_category',
            'website',
            'google_maps_url',
            'rating',
            'reviews_count',
            'project_title',
            'project_type',
            'budget',
            'source',
            'priority',
            'stage',
            'order',
            'notes',
            'due_date',
            'created_at',
            'updated_at',
            'email_sent',
            'email_seen',
            'email_sent_at',
            'email_seen_at',
            'email_last_template',
            'email_last_error',
            'email_tracking_token',
            'email_status',
            'email_send_count',
            'email_open_count',
            'email_message_id',
            'email_thread_id',
        ]
        read_only_fields = ['id', 'order', 'created_at', 'updated_at']

    def get_email_status(self, obj: Lead) -> str:
        return obj.email_status

    def create(self, validated_data):
        stage = validated_data.get('stage') or 'new'
        with transaction.atomic():
            max_order = Lead.objects.filter(stage=stage).aggregate(max_order=Max('order'))['max_order']
            validated_data['order'] = 0 if max_order is None else max_order + 1
            return Lead.objects.create(**validated_data)
