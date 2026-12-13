from django.contrib import admin

from .models import EmailTemplate, Lead


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'updated_at')
    search_fields = ('name', 'subject', 'body')
    ordering = ('name',)


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        'project_title',
        'business_name',
        'contact_name',
        'stage',
        'priority',
        'source',
        'order',
        'email_sent',
        'email_seen',
        'email_sent_at',
        'created_at',
    )
    list_filter = (
        'stage',
        'priority',
        'source',
        'project_type',
        'business_category',
        'email_sent',
        'email_seen',
    )
    search_fields = (
        'project_title',
        'contact_name',
        'business_name',
        'company',
        'email',
        'phone',
        'address',
        'website',
        'google_maps_url',
        'business_category',
    )
    ordering = ('stage', 'order', '-created_at')
