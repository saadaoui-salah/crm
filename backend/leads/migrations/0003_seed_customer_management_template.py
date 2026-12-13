from django.db import migrations

TEMPLATE_NAME = 'Customer Management Introduction'
SUBJECT = 'Improving customer management at [Company Name]'
BODY = """Hi [First Name],

I came across [Company Name] and had a look at your website.

I noticed that you offer several services, and I wanted to reach out because I help businesses streamline their customer management and daily operations through custom-built CRM solutions.

For companies like yours, this can include:

Centralizing customer inquiries and requests.

Managing quotations and follow-ups.

Tracking appointments and service jobs.

Automating customer notifications.

Monitoring sales and team performance.

I was wondering how you're currently managing customer inquiries and service requests.

Would you be open to a quick conversation about whether a custom solution could help your business?

Best regards,
Salah"""


def seed_template(apps, schema_editor):
    EmailTemplate = apps.get_model('leads', 'EmailTemplate')
    EmailTemplate.objects.get_or_create(
        name=TEMPLATE_NAME,
        defaults={'subject': SUBJECT, 'body': BODY},
    )


class Migration(migrations.Migration):
    dependencies = [('leads', '0002_emailtemplate')]
    operations = [migrations.RunPython(seed_template, migrations.RunPython.noop)]
