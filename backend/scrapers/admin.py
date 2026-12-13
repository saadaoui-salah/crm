from django.contrib import admin

from .models import ScraperRun


@admin.register(ScraperRun)
class ScraperRunAdmin(admin.ModelAdmin):
    list_display = ('scraper_name', 'status', 'exit_code', 'started_at', 'finished_at')
    list_filter = ('status', 'scraper_id')
    ordering = ('-started_at', '-id')
