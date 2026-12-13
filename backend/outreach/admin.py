from django.contrib import admin

from .models import EmailSignature, EmailTemplate


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'updated_at')
    search_fields = ('name', 'subject', 'body')
    ordering = ('name',)


@admin.register(EmailSignature)
class EmailSignatureAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'company', 'email', 'updated_at')
