from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models


class Stage(models.Model):
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#3b82f6')
    position = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['position', 'id']

    def __str__(self) -> str:
        return self.name


class EmailTemplate(models.Model):
    name = models.CharField(max_length=200)
    subject = models.CharField(max_length=500)
    body = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class ScraperRun(models.Model):
    """One execution of a scraper script launched from the Scrapers page."""

    STATUS_RUNNING = 'running'
    STATUS_FINISHED = 'finished'
    STATUS_FAILED = 'failed'
    STATUS_STOPPED = 'stopped'
    STATUS_CHOICES = [
        (STATUS_RUNNING, 'Running'),
        (STATUS_FINISHED, 'Finished'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_STOPPED, 'Stopped'),
    ]

    scraper_id = models.PositiveIntegerField()
    scraper_name = models.CharField(max_length=200)
    args = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_RUNNING)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    exit_code = models.IntegerField(null=True, blank=True)
    log_path = models.CharField(max_length=500, blank=True, default='')

    class Meta:
        ordering = ['-started_at', '-id']

    def __str__(self) -> str:
        return f'{self.scraper_name} run #{self.pk} ({self.status})'


class EmailSignature(models.Model):
    """Single-row identity used by the rendered email signature."""

    name = models.CharField(max_length=200)
    role = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    email = models.EmailField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f'{self.name} <{self.email}>'

    @classmethod
    def load(cls) -> 'EmailSignature':
        """Return the stored signature identity, creating defaults if absent."""
        from .signature import (
            SIGNATURE_COMPANY,
            SIGNATURE_EMAIL,
            SIGNATURE_NAME,
            SIGNATURE_ROLE,
        )

        row = cls.objects.order_by('pk').first()
        if row is None:
            row = cls.objects.create(
                name=SIGNATURE_NAME,
                role=SIGNATURE_ROLE,
                company=SIGNATURE_COMPANY,
                email=SIGNATURE_EMAIL,
            )
        return row


class Lead(models.Model):
    CONTACT_TYPES = [
        ('owner', 'Owner'),
        ('founder', 'Founder'),
        ('manager', 'Manager'),
        ('employee', 'Employee'),
    ]

    # Contact
    contact_name = models.CharField(max_length=200)
    job_title = models.CharField(max_length=200, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=50, blank=True, default='')
    linkedin_url = models.URLField(max_length=500, blank=True, default='')
    contact_type = models.CharField(
        max_length=20, choices=CONTACT_TYPES, blank=True, default=''
    )

    # Business
    business_name = models.CharField(max_length=200, blank=True, default='')
    company_name = models.CharField(max_length=200, blank=True, default='')
    website = models.CharField(max_length=500, blank=True, default='')
    business_category = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    company_size = models.CharField(max_length=100, blank=True, default='')
    business_address = models.CharField(max_length=500, blank=True, default='')
    city = models.CharField(max_length=200, blank=True, default='')
    state_region = models.CharField(max_length=200, blank=True, default='')
    country = models.CharField(max_length=200, blank=True, default='')
    postal_code = models.CharField(max_length=20, blank=True, default='')

    # System
    stage = models.ForeignKey(Stage, on_delete=models.PROTECT, related_name='leads')
    order = models.PositiveIntegerField(default=0)
    email_sent = models.BooleanField(default=False)
    email_seen = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_seen_at = models.DateTimeField(null=True, blank=True)
    email_last_template = models.CharField(max_length=200, blank=True, default='')
    email_last_error = models.CharField(max_length=500, blank=True, default='')
    email_tracking_token = models.CharField(max_length=64, blank=True, default='', db_index=True)
    email_message_id = models.CharField(max_length=500, blank=True, default='')
    email_thread_id = models.CharField(max_length=500, blank=True, default='')
    email_send_count = models.PositiveIntegerField(default=0)
    email_open_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['stage__position', 'order', '-created_at']

    def __str__(self) -> str:
        return self.business_name or self.contact_name

    @property
    def email_status(self) -> str:
        """Convenience status derived from email_sent / email_seen / email_last_error."""
        if self.email_seen:
            return 'seen'
        if self.email_last_error:
            return 'failed'
        if self.email_sent:
            return 'sent'
        return 'not_sent'

    def clean(self) -> None:
        super().clean()
        if self.email:
            try:
                validate_email(self.email)
            except ValidationError as exc:
                raise ValidationError({'email': exc.messages}) from exc
