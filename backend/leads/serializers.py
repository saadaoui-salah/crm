from django.db import transaction
from django.db.models import Max
from rest_framework import serializers

from .email_campaigns import MAX_BULK_EMAILS
from .models import EmailSignature, EmailTemplate, Lead, Stage

MAX_TEMPLATE_BODY_LENGTH = 10000
HEX_COLOR_PATTERN = r'^#[0-9a-fA-F]{6}$'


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


class StageSerializer(serializers.ModelSerializer):
    """Stage with a computed lead_count; position is assigned on create."""

    lead_count = serializers.SerializerMethodField()
    color = serializers.RegexField(
        regex=HEX_COLOR_PATTERN,
        max_length=7,
        min_length=7,
        default='#3b82f6',
    )

    class Meta:
        model = Stage
        fields = ['id', 'name', 'color', 'position', 'lead_count']
        read_only_fields = ['id']

    def get_lead_count(self, obj) -> int:
        annotated = getattr(obj, 'lead_count', None)
        if annotated is not None:
            return annotated
        return obj.leads.count()

    def create(self, validated_data):
        validated_data['position'] = (
            Stage.objects.aggregate(max_position=Max('position'))['max_position'] or 0
        ) + 1
        return Stage.objects.create(**validated_data)


class LeadSerializer(serializers.ModelSerializer):
    contact_name = serializers.CharField(required=True, max_length=200)
    job_title = serializers.CharField(required=False, allow_blank=True, max_length=200)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=50)
    linkedin_url = serializers.URLField(required=False, allow_blank=True, max_length=500)
    contact_type = serializers.ChoiceField(
        choices=Lead.CONTACT_TYPES, required=False, allow_blank=True
    )
    business_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    company_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    website = serializers.CharField(required=False, allow_blank=True, max_length=500)
    business_category = serializers.CharField(required=False, allow_blank=True, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)
    company_size = serializers.CharField(required=False, allow_blank=True, max_length=100)
    business_address = serializers.CharField(required=False, allow_blank=True, max_length=500)
    city = serializers.CharField(required=False, allow_blank=True, max_length=200)
    state_region = serializers.CharField(required=False, allow_blank=True, max_length=200)
    country = serializers.CharField(required=False, allow_blank=True, max_length=200)
    postal_code = serializers.CharField(required=False, allow_blank=True, max_length=20)
    stage = serializers.PrimaryKeyRelatedField(
        queryset=Stage.objects.all(), required=False
    )
    order = serializers.IntegerField(read_only=True)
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
            'job_title',
            'email',
            'phone',
            'linkedin_url',
            'contact_type',
            'business_name',
            'company_name',
            'website',
            'business_category',
            'description',
            'company_size',
            'business_address',
            'city',
            'state_region',
            'country',
            'postal_code',
            'stage',
            'order',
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
        read_only_fields = [
            'id',
            'order',
            'created_at',
            'updated_at',
            'email_sent',
            'email_seen',
            'email_sent_at',
            'email_seen_at',
            'email_last_template',
            'email_last_error',
            'email_tracking_token',
            'email_send_count',
            'email_open_count',
            'email_message_id',
            'email_thread_id',
        ]

    def get_email_status(self, obj: Lead) -> str:
        return obj.email_status

    def create(self, validated_data):
        with transaction.atomic():
            stage = validated_data.get('stage')
            if stage is None:
                stage = Stage.objects.order_by('position', 'id').first()
                if stage is None:
                    raise serializers.ValidationError(
                        {'stage': 'No stages configured.'}
                    )
                validated_data['stage'] = stage
            max_order = Lead.objects.filter(stage=stage).aggregate(
                max_order=Max('order')
            )['max_order']
            validated_data['order'] = 0 if max_order is None else max_order + 1
            return Lead.objects.create(**validated_data)
