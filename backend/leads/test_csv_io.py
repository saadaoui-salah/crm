import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Lead, Stage

IMPORT_URL = '/api/leads/import/'
EXPORT_URL = '/api/leads/export/'
JOB_URL = '/api/leads/import-jobs/{}/'


def stage(name='New Inquiry'):
    return Stage.objects.get_or_create(name=name, defaults={'position': 0})[0]


def upload_csv(text, name='leads.csv'):
    return SimpleUploadedFile(name, text.encode('utf-8'), content_type='text/csv')


class CsvExportTests(APITestCase):
    def test_export_writes_header_and_rows_with_stage_name(self):
        target = stage()
        Lead.objects.create(
            contact_name='Acme',
            business_name='Acme Detailing',
            email='a@acme.example',
            stage=target,
        )
        response = self.client.get(EXPORT_URL)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/csv'))
        self.assertIn('attachment; filename="leads.csv"', response['Content-Disposition'])
        lines = response.content.decode('utf-8').splitlines()
        self.assertTrue(lines[0].startswith('id,contact_name'))
        self.assertIn('Acme Detailing', lines[1])
        self.assertIn('New Inquiry', lines[1])

    def test_export_honors_filters(self):
        target = stage()
        Lead.objects.create(contact_name='With email', email='x@y.example', stage=target)
        Lead.objects.create(contact_name='No email', stage=target)
        response = self.client.get(EXPORT_URL, {'has_email': 'true'})
        body = response.content.decode('utf-8')
        self.assertIn('With email', body)
        self.assertNotIn('No email', body)


@override_settings(LEAD_IMPORT_JOBS_INLINE=True)
class CsvImportTests(APITestCase):
    def run_import(self, text, **extra):
        """POST the CSV and return the finished job snapshot."""
        response = self.client.post(
            IMPORT_URL, {'file': upload_csv(text), **extra}, format='multipart'
        )
        self.assertEqual(response.status_code, 202, response.content)
        job_id = response.json()['job_id']
        job = self.client.get(JOB_URL.format(job_id))
        self.assertEqual(job.status_code, 200, job.content)
        return job.json()

    def test_import_creates_leads_and_resolves_stage_by_name(self):
        other = Stage.objects.create(name='Contacted', position=1)
        csv_text = (
            'contact_name,business_name,email,phone,stage\n'
            'Jane Doe,Jane Plumb,jane@example.com,555,Contacted\n'
        )
        payload = self.run_import(csv_text)
        self.assertEqual(payload['state'], 'finished')
        self.assertEqual(payload['created'], 1)
        lead = Lead.objects.get(contact_name='Jane Doe')
        self.assertEqual(lead.stage_id, other.pk)
        self.assertEqual(lead.email, 'jane@example.com')

    def test_import_maps_scraper_headers(self):
        stage()
        csv_text = (
            'Name,Category,Address,Phone Number,Website,Email Address\n'
            'Black Fox Coffee,Coffee shop,"100 Main St, Austin",(512) 555-1000,https://fox.example,hi@fox.example\n'
        )
        payload = self.run_import(csv_text)
        self.assertEqual(payload['created'], 1)
        lead = Lead.objects.get()
        self.assertEqual(lead.business_name, 'Black Fox Coffee')
        self.assertEqual(lead.contact_name, 'Black Fox Coffee')
        self.assertEqual(lead.business_category, 'Coffee shop')
        self.assertEqual(lead.business_address, '100 Main St, Austin')
        self.assertEqual(lead.phone, '(512) 555-1000')
        self.assertEqual(lead.website, 'https://fox.example')
        self.assertEqual(lead.email, 'hi@fox.example')

    def test_import_skips_invalid_rows_and_reports_errors(self):
        stage()
        csv_text = (
            'contact_name,email\n'
            'Good One,good@example.com\n'
            'Bad Email,not-an-email\n'
            ',missing@example.com\n'
        )
        payload = self.run_import(csv_text)
        self.assertEqual(payload['state'], 'finished')
        self.assertEqual(payload['created'], 1)
        self.assertEqual(payload['skipped'], 2)
        self.assertEqual(payload['processed'], 3)
        self.assertEqual(len(payload['errors']), 2)
        self.assertTrue(any('email' in message for message in payload['errors']))
        self.assertEqual(Lead.objects.count(), 1)

    def test_import_rejects_missing_file_and_bad_stage(self):
        missing = self.client.post(IMPORT_URL, {}, format='multipart')
        self.assertEqual(missing.status_code, 400)
        bad_stage = self.client.post(
            IMPORT_URL,
            {'file': upload_csv('contact_name\nA\n'), 'stage': 999999},
            format='multipart',
        )
        self.assertEqual(bad_stage.status_code, 400)

    def test_unknown_job_returns_404(self):
        response = self.client.get(JOB_URL.format('does-not-exist'))
        self.assertEqual(response.status_code, 404)

    def test_export_then_import_round_trip(self):
        target = stage()
        Lead.objects.create(contact_name='One', business_name='One Co', stage=target)
        Lead.objects.create(contact_name='Two', email='two@example.com', stage=target)
        exported = self.client.get(EXPORT_URL).content.decode('utf-8')

        Lead.objects.all().delete()
        payload = self.run_import(exported)
        self.assertEqual(payload['created'], 2)
        self.assertEqual(
            sorted(Lead.objects.values_list('contact_name', flat=True)), ['One', 'Two']
        )
