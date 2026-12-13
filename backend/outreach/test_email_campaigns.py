from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase

from .email_campaigns import GMAIL_SEND_AUTHORIZATION_ERROR, GmailSendUnavailable
from .models import EmailTemplate
from leads.models import Lead, Stage

BULK_URL = '/api/email/send-bulk/'


def make_lead(**overrides):
    defaults = {
        'contact_name': 'Acme Detailing',
        'business_name': 'Acme Detailing',
        'company_name': 'Acme Detailing',
        'email': 'owner@acme.example.com',
    }
    if 'stage' not in overrides:
        defaults['stage'] = Stage.objects.order_by('position', 'id').first()
    defaults.update(overrides)
    return Lead.objects.create(**defaults)


def make_template(**overrides):
    defaults = {
        'name': 'Outreach',
        'subject': 'Improving customer management at [Company Name]',
        'body': 'Hi [First Name],\n\nI had a look at [Website].',
    }
    defaults.update(overrides)
    return EmailTemplate.objects.create(**defaults)


class EmailTrackingTests(APITestCase):
    def test_pixel_marks_seen_and_counts_opens(self):
        lead = make_lead(email_tracking_token='abc123')
        response = self.client.get('/api/email-tracking/abc123.gif')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/gif')
        lead.refresh_from_db()
        self.assertTrue(lead.email_seen)
        self.assertIsNotNone(lead.email_seen_at)
        first_seen_at = lead.email_seen_at
        self.assertEqual(lead.email_open_count, 1)

        self.client.get('/api/email-tracking/abc123.gif')
        lead.refresh_from_db()
        self.assertEqual(lead.email_seen_at, first_seen_at)
        self.assertEqual(lead.email_open_count, 2)

    def test_unknown_token_still_returns_pixel_without_changes(self):
        lead = make_lead(email_tracking_token='known')
        response = self.client.get('/api/email-tracking/nope.gif')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/gif')
        lead.refresh_from_db()
        self.assertFalse(lead.email_seen)
        self.assertEqual(lead.email_open_count, 0)

    def test_fragmented_profile_gif_marks_seen(self):
        lead = make_lead(email_tracking_token='profiletoken')
        response = self.client.get('/api/email-tracking/profiletoken.gif?profile=1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/gif')
        self.assertGreater(len(response.content), 1000)
        lead.refresh_from_db()
        self.assertTrue(lead.email_seen)
        self.assertEqual(lead.email_open_count, 1)

    def test_profile_photo_endpoint_returns_jpeg(self):
        response = self.client.get('/api/email-tracking/any-token.jpg')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/jpeg')

    def test_signature_assets_are_served_from_whitelist(self):
        response = self.client.get('/api/email-signature/icon-linkedin.png')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/png')
        avatar = self.client.get('/api/email-signature/avatar.jpg')
        self.assertEqual(avatar.status_code, 200)
        self.assertEqual(avatar['Content-Type'], 'image/jpeg')
        self.assertEqual(self.client.get('/api/email-signature/../models.py').status_code, 404)
        self.assertEqual(self.client.get('/api/email-signature/nope.png').status_code, 404)


class BulkEmailTests(APITestCase):
    def setUp(self):
        self.template = make_template()

    @patch('outreach.views.get_gmail_service')
    def test_dry_run_does_not_send_or_mutate(self, mock_service):
        lead = make_lead(website='https://acme.example.com')
        response = self.client.post(
            BULK_URL,
            {
                'template_id': self.template.id,
                'selection': 'selected',
                'lead_ids': [lead.id],
                'dry_run': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertTrue(data['dry_run'])
        self.assertEqual(data['summary']['batch'], 1)
        self.assertEqual(data['recipients'][0]['email'], lead.email)
        self.assertEqual(
            data['preview'][0]['subject'],
            'Improving customer management at Acme Detailing',
        )
        self.assertIn('Hi there,', data['preview'][0]['body'])
        mock_service.assert_not_called()
        lead.refresh_from_db()
        self.assertFalse(lead.email_sent)

    @override_settings(EMAIL_SEND_JOBS_INLINE=True)
    @patch('outreach.send_jobs.send_email_message')
    @patch('outreach.views.get_gmail_service')
    def test_send_marks_lead_and_embeds_tracking_pixel(self, mock_service, mock_send):
        mock_send.return_value = {'id': 'm1', 'threadId': 't1'}
        lead = make_lead()
        response = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [lead.id], 'dry_run': False},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        payload = response.json()
        self.assertFalse(payload['dry_run'])
        self.assertEqual(payload['total'], 1)
        job = self.client.get(f"/api/email/send-jobs/{payload['job_id']}/").json()
        self.assertEqual(job['state'], 'done')
        self.assertEqual(job['sent'], 1)
        self.assertEqual(job['failed'], 0)
        mock_service.assert_called_once()
        mock_send.assert_called_once()
        html_body = mock_send.call_args.kwargs['html_body']
        self.assertIn('/api/email-tracking/', html_body)
        self.assertIn('.gif?profile=1', html_body)
        self.assertIn('Salah Saadaoui', html_body)
        self.assertIn('Owner / Founder / CEO', html_body)
        self.assertIn('Leadora', html_body)
        self.assertIn('salahsaadaoui8@gmail.com', html_body)
        plain_body = mock_send.call_args.kwargs['plain_body']
        self.assertIn('Salah Saadaoui', plain_body)
        self.assertIn('Leadora', plain_body)

        lead.refresh_from_db()
        self.assertTrue(lead.email_sent)
        self.assertFalse(lead.email_seen)
        self.assertIsNone(lead.email_seen_at)
        self.assertIsNotNone(lead.email_sent_at)
        self.assertEqual(lead.email_last_template, 'Outreach')
        self.assertEqual(lead.email_message_id, 'm1')
        self.assertEqual(lead.email_thread_id, 't1')
        self.assertEqual(lead.email_send_count, 1)
        self.assertTrue(lead.email_tracking_token)

    @override_settings(EMAIL_SEND_JOBS_INLINE=True)
    @patch('outreach.send_jobs.send_email_message')
    @patch('outreach.views.get_gmail_service')
    def test_skips_no_email_seen_and_duplicate_addresses(self, mock_service, mock_send):
        mock_send.return_value = {'id': 'm1'}
        make_lead(email='', contact_name='No Email')
        make_lead(email='seen@example.com', email_seen=True, email_sent=True)
        make_lead(email='sent@example.com', email_sent=True)
        make_lead(email='dupe@example.com', contact_name='First Dupe')
        make_lead(email='DUPE@example.com', contact_name='Second Dupe')
        eligible = make_lead(email='ok@example.com')
        response = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'selection': 'all'},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        summary = response.json()['summary']
        self.assertEqual(summary['no_email'], 1)
        self.assertEqual(summary['already_seen'], 1)
        self.assertEqual(summary['already_sent'], 1)
        self.assertEqual(summary['duplicate_email'], 1)
        self.assertEqual(summary['eligible'], 2)  # first dupe + ok
        self.assertEqual(summary['batch'], 2)
        self.assertEqual(mock_send.call_count, 2)
        sent_to = {call.kwargs['to_email'] for call in mock_send.call_args_list}
        self.assertEqual(sent_to, {'dupe@example.com', eligible.email})

    @patch('outreach.views.get_gmail_service')
    def test_already_sent_can_be_included_explicitly(self, mock_service):
        lead = make_lead(email='followup@example.com', email_sent=True)
        response = self.client.post(
            BULK_URL,
            {
                'template_id': self.template.id,
                'lead_ids': [lead.id],
                'only_unsent': False,
                'dry_run': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['summary']['batch'], 1)
        mock_service.assert_not_called()

    @override_settings(EMAIL_SEND_JOBS_INLINE=True)
    @patch('outreach.send_jobs.send_email_message')
    @patch('outreach.views.get_gmail_service')
    def test_partial_failure_keeps_success_and_records_sanitized_error(self, mock_service, mock_send):
        first = make_lead(email='first@example.com')
        second = make_lead(email='second@example.com')
        mock_send.side_effect = [{'id': 'ok1'}, Exception('raw gmail details should not leak')]
        response = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [first.id, second.id]},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        job = self.client.get(f"/api/email/send-jobs/{response.json()['job_id']}/").json()
        self.assertEqual(job['state'], 'done')
        self.assertEqual(job['sent'], 1)
        self.assertEqual(job['failed'], 1)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertTrue(first.email_sent)
        self.assertFalse(second.email_sent)
        self.assertEqual(second.email_last_error, 'Gmail send failed')
        self.assertNotIn('raw gmail details', response.content.decode())
        self.assertNotIn('raw gmail details', str(job['errors']))

    def test_send_job_unknown_id_returns_404(self):
        response = self.client.get('/api/email/send-jobs/does-not-exist/')
        self.assertEqual(response.status_code, 404)

    def test_delay_seconds_bounds(self):
        lead = make_lead()
        for value in (-1, 3601):
            response = self.client.post(
                BULK_URL,
                {
                    'template_id': self.template.id,
                    'lead_ids': [lead.id],
                    'delay_seconds': value,
                    'dry_run': True,
                },
                format='json',
            )
            self.assertEqual(response.status_code, 400)
            self.assertIn('delay_seconds', response.json())

    @patch('outreach.views.get_gmail_service')
    def test_auth_unavailable_returns_502_without_mutation(self, mock_service):
        mock_service.side_effect = GmailSendUnavailable(GMAIL_SEND_AUTHORIZATION_ERROR)
        lead = make_lead()
        response = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [lead.id]},
            format='json',
        )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()['detail'], GMAIL_SEND_AUTHORIZATION_ERROR)
        lead.refresh_from_db()
        self.assertFalse(lead.email_sent)
        self.assertEqual(lead.email_last_error, '')

    @patch('outreach.views.get_gmail_service')
    def test_limit_truncates_batch(self, mock_service):
        for index in range(3):
            make_lead(email=f'lead{index}@example.com')
        response = self.client.post(
            BULK_URL,
            {
                'template_id': self.template.id,
                'selection': 'all',
                'limit': 2,
                'dry_run': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        summary = response.json()['summary']
        self.assertEqual(summary['eligible'], 3)
        self.assertEqual(summary['batch'], 2)
        self.assertTrue(summary['truncated'])
        mock_service.assert_not_called()

    def test_validation_errors(self):
        lead = make_lead()
        missing = self.client.post(BULK_URL, {}, format='json')
        self.assertEqual(missing.status_code, 400)
        self.assertIn('template_id', missing.json())

        no_ids = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'selection': 'selected'},
            format='json',
        )
        self.assertEqual(no_ids.status_code, 400)
        self.assertIn('lead_ids', no_ids.json())

        too_many = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [lead.id], 'limit': 501},
            format='json',
        )
        self.assertEqual(too_many.status_code, 400)
        self.assertIn('limit', too_many.json())

        unknown_lead = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [999999]},
            format='json',
        )
        self.assertEqual(unknown_lead.status_code, 400)
        self.assertIn('lead_ids', unknown_lead.json())

        unknown_template = self.client.post(
            BULK_URL,
            {'template_id': 999999, 'lead_ids': [lead.id]},
            format="json",
        )
        self.assertEqual(unknown_template.status_code, 404)

    @patch('outreach.views.get_gmail_service')
    def test_invalid_recipient_address_is_not_sent(self, mock_service):
        lead = make_lead(email='bad@example.com\r\nBcc: attacker@example.com')
        response = self.client.post(
            BULK_URL,
            {'template_id': self.template.id, 'lead_ids': [lead.id], 'dry_run': True},
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['summary']['invalid_email'], 1)
        self.assertEqual(response.json()['summary']['batch'], 0)
        mock_service.assert_not_called()

    def test_subject_is_single_line_and_person_first_name_used(self):
        person = make_lead(
            contact_name='Jane Doe',
            business_name='Acme Detailing',
            email='jane@example.com',
        )
        template = make_template(subject='Hello [First Name]\r\nBcc: x@y.com')
        response = self.client.post(
            BULK_URL,
            {
                'template_id': template.id,
                'lead_ids': [person.id],
                'dry_run': True,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        preview = response.json()['preview'][0]
        self.assertEqual(preview['subject'], 'Hello Jane Bcc: x@y.com')
        self.assertNotIn('\n', preview['subject'])
        self.assertIn('Hi Jane,', preview['body'])
