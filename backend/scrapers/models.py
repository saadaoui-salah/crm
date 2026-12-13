"""Scraper run history for the Scrapers page."""

from django.db import models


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
