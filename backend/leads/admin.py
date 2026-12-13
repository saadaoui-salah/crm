from django.contrib import admin

from .models import EmailSignature, EmailTemplate, Lead, ScraperRun, Stage


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'updated_at')
    search_fields = ('name', 'subject', 'body')
    ordering = ('name',)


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


@admin.register(ScraperRun)
class ScraperRunAdmin(admin.ModelAdmin):
    list_display = ('scraper_name', 'status', 'exit_code', 'started_at', 'finished_at')
    list_filter = ('status', 'scraper_id')
    ordering = ('-started_at', '-id')


@admin.register(EmailSignature)
class EmailSignatureAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'company', 'email', 'updated_at')
