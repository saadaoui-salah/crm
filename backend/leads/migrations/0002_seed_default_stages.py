from django.db import migrations

DEFAULT_STAGES = [
    ('New Inquiry', '#3b82f6'),
    ('Contacted', '#8b5cf6'),
    ('Qualified', '#06b6d4'),
    ('Proposal Sent', '#f59e0b'),
    ('Negotiation', '#ec4899'),
    ('Won', '#22c55e'),
    ('Lost', '#ef4444'),
]


def seed_stages(apps, schema_editor):
    Stage = apps.get_model('leads', 'Stage')
    for position, (name, color) in enumerate(DEFAULT_STAGES):
        Stage.objects.get_or_create(
            name=name,
            defaults={'color': color, 'position': position},
        )


class Migration(migrations.Migration):
    dependencies = [('leads', '0001_initial')]
    operations = [migrations.RunPython(seed_stages, migrations.RunPython.noop)]
