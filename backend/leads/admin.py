from django.contrib import admin

from .models import Lead, Stage


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ('name', 'color', 'position', 'created_at')
    search_fields = ('name',)
    ordering = ('position', 'id')


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = (
        'contact_name',
        'business_name',
        'company_name',
        'stage',
        'order',
        'email_sent',
        'email_seen',
        'email_sent_at',
        'created_at',
    )
    list_filter = (
        'stage',
        'contact_type',
        'business_category',
        'email_sent',
        'email_seen',
    )
    search_fields = (
        'contact_name',
        'job_title',
        'business_name',
        'company_name',
        'email',
        'phone',
        'business_address',
        'website',
        'city',
        'business_category',
    )
    ordering = ('stage__position', 'order', '-created_at')
