"""Add Stage, restructure Lead to the v2 business/contact schema, remap data.

Data migration:
* seeds the 7 default stages,
* copies company -> company_name and address -> business_address,
* maps the legacy stage string column onto the seeded Stage ids,
* then drops the obsolete columns and constraints.
"""

from django.db import migrations, models
import django.db.models.deletion

DEFAULT_STAGES = [
    ('New Inquiry', '#3b82f6'),
    ('Contacted', '#8b5cf6'),
    ('Qualified', '#06b6d4'),
    ('Proposal Sent', '#f59e0b'),
    ('Negotiation', '#ec4899'),
    ('Won', '#22c55e'),
    ('Lost', '#ef4444'),
]

LEGACY_STAGE_NAMES = {
    'new': 'New Inquiry',
    'contacted': 'Contacted',
    'qualified': 'Qualified',
    'proposal': 'Proposal Sent',
    'negotiation': 'Negotiation',
    'won': 'Won',
    'lost': 'Lost',
}

CONTACT_TYPES = [
    ('owner', 'Owner'),
    ('founder', 'Founder'),
    ('manager', 'Manager'),
    ('employee', 'Employee'),
]


def seed_stages(apps, schema_editor):
    Stage = apps.get_model('leads', 'Stage')
    for position, (name, color) in enumerate(DEFAULT_STAGES):
        Stage.objects.get_or_create(
            name=name, defaults={'color': color, 'position': position}
        )


def copy_legacy_data(apps, schema_editor):
    """One UPDATE per column; 15k rows stay intact."""
    from django.db.models import F

    Lead = apps.get_model('leads', 'Lead')
    Lead.objects.update(
        company_name=F('company'),
        business_address=F('address'),
        stage_key=F('stage'),
    )


def backfill_stage_ids(apps, schema_editor):
    """Point every lead at the seeded Stage row matching its legacy key."""
    Stage = apps.get_model('leads', 'Stage')
    Lead = apps.get_model('leads', 'Lead')

    stages = list(Stage.objects.order_by('position', 'id'))
    if not stages:
        return

    # Unknown / empty legacy keys fall back to the lowest-position stage.
    Lead.objects.update(stage_id=stages[0].pk)

    by_name = {stage.name: stage for stage in stages}
    for key, name in LEGACY_STAGE_NAMES.items():
        stage = by_name.get(name)
        if stage is None:
            continue
        Lead.objects.filter(stage_key=key).update(stage_id=stage.pk)


class Migration(migrations.Migration):

    dependencies = [
        ('leads', '0004_lead_email_last_error_lead_email_last_template_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='Stage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('color', models.CharField(default='#3b82f6', max_length=7)),
                ('position', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['position', 'id']},
        ),
        migrations.RunPython(seed_stages, migrations.RunPython.noop),
        # New business/contact fields.
        migrations.AddField(
            model_name='lead',
            name='job_title',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='lead',
            name='linkedin_url',
            field=models.URLField(blank=True, default='', max_length=500),
        ),
        migrations.AddField(
            model_name='lead',
            name='contact_type',
            field=models.CharField(
                blank=True,
                choices=CONTACT_TYPES,
                default='',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='lead',
            name='company_name',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='lead',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='lead',
            name='company_size',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
        migrations.AddField(
            model_name='lead',
            name='business_address',
            field=models.CharField(blank=True, default='', max_length=500),
        ),
        migrations.AddField(
            model_name='lead',
            name='city',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='lead',
            name='state_region',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='lead',
            name='country',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='lead',
            name='postal_code',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        # Temporary holding column for the legacy stage strings.
        migrations.AddField(
            model_name='lead',
            name='stage_key',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.RunPython(copy_legacy_data, migrations.RunPython.noop),
        # Drop the obsolete schema (constraints first: SQLite cannot drop a
        # column that a CHECK constraint still references).
        migrations.RemoveConstraint(model_name='lead', name='lead_budget_non_negative'),
        migrations.RemoveConstraint(model_name='lead', name='lead_rating_range_0_5'),
        migrations.RemoveConstraint(
            model_name='lead', name='lead_reviews_count_non_negative'
        ),
        migrations.RemoveField(model_name='lead', name='stage'),
        migrations.RemoveField(model_name='lead', name='company'),
        migrations.RemoveField(model_name='lead', name='address'),
        migrations.RemoveField(model_name='lead', name='google_maps_url'),
        migrations.RemoveField(model_name='lead', name='rating'),
        migrations.RemoveField(model_name='lead', name='reviews_count'),
        migrations.RemoveField(model_name='lead', name='project_title'),
        migrations.RemoveField(model_name='lead', name='project_type'),
        migrations.RemoveField(model_name='lead', name='budget'),
        migrations.RemoveField(model_name='lead', name='source'),
        migrations.RemoveField(model_name='lead', name='priority'),
        migrations.RemoveField(model_name='lead', name='notes'),
        migrations.RemoveField(model_name='lead', name='due_date'),
        # Stage foreign key.
        migrations.AddField(
            model_name='lead',
            name='stage',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='leads',
                to='leads.stage',
            ),
        ),
        migrations.RunPython(backfill_stage_ids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='lead',
            name='stage',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='leads',
                to='leads.stage',
            ),
        ),
        migrations.RemoveField(model_name='lead', name='stage_key'),
        migrations.AlterModelOptions(
            name='lead',
            options={'ordering': ['stage__position', 'order', '-created_at']},
        ),
    ]
