"""Email outreach models: reusable templates and the signature identity."""

from django.db import models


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
