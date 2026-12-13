from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import models

STAGES = [
    ('new', 'New Inquiry'),
    ('contacted', 'Contacted'),
    ('qualified', 'Qualified'),
    ('proposal', 'Proposal Sent'),
    ('negotiation', 'Negotiation'),
    ('won', 'Won'),
    ('lost', 'Lost'),
]

PROJECT_TYPES = [
    ('landing-page', 'Landing Page'),
    ('corporate-website', 'Corporate Website'),
    ('ecommerce', 'E-commerce'),
    ('web-app', 'Web App'),
    ('redesign', 'Redesign'),
    ('maintenance', 'Maintenance'),
    ('other', 'Other'),
]

PRIORITIES = [
    ('low', 'Low'),
    ('medium', 'Medium'),
    ('high', 'High'),
]

SOURCES = [
    ('website', 'Website'),
    ('referral', 'Referral'),
    ('social', 'Social Media'),
    ('email', 'Email'),
    ('cold-outreach', 'Cold Outreach'),
    ('other', 'Other'),
    ('google-maps', 'Google Maps'),
    ('upsto', 'Upsto'),
]

SOURCE_KEYS = [key for key, _ in SOURCES]
PROJECT_TYPE_KEYS = [key for key, _ in PROJECT_TYPES]
PRIORITY_KEYS = [key for key, _ in PRIORITIES]
STAGE_KEYS = [key for key, _ in STAGES]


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


class Lead(models.Model):
    contact_name = models.CharField(max_length=200)
    business_name = models.CharField(max_length=200, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=50, blank=True, default='')
    company = models.CharField(max_length=200, blank=True, default='')
    address = models.CharField(max_length=500, blank=True, default='')
    business_category = models.CharField(max_length=200, blank=True, default='')
    website = models.CharField(max_length=500, blank=True, default='')
    google_maps_url = models.CharField(max_length=2048, blank=True, default='')
    rating = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True, default=None)
    reviews_count = models.PositiveIntegerField(null=True, blank=True, default=None)
    project_title = models.CharField(max_length=300)
    project_type = models.CharField(max_length=50, choices=PROJECT_TYPES, default='other')
    budget = models.PositiveIntegerField(default=0)
    source = models.CharField(max_length=50, choices=SOURCES, default='website')
    priority = models.CharField(max_length=20, choices=PRIORITIES, default='medium')
    stage = models.CharField(max_length=50, choices=STAGES, default='new')
    order = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True, default='')
    due_date = models.DateField(null=True, blank=True)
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
        ordering = ['stage', 'order', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(budget__gte=0),
                name='lead_budget_non_negative',
            ),
            models.CheckConstraint(
                condition=models.Q(rating__isnull=True)
                | (models.Q(rating__gte=0) & models.Q(rating__lte=5)),
                name='lead_rating_range_0_5',
            ),
            models.CheckConstraint(
                condition=models.Q(reviews_count__isnull=True) | models.Q(reviews_count__gte=0),
                name='lead_reviews_count_non_negative',
            ),
        ]

    def __str__(self) -> str:
        return f'{self.project_title} - {self.contact_name}'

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
