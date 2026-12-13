from rest_framework.test import APITestCase

from .models import EmailTemplate

LIST_URL = '/api/email-templates/'


def detail_url(template_id):
    return f'/api/email-templates/{template_id}/'


class EmailTemplateTests(APITestCase):
    def test_seeded_customer_management_template(self):
        template = EmailTemplate.objects.get(name='Customer Management Introduction')
        self.assertEqual(template.subject, 'Improving customer management at [Company Name]')
        self.assertIn('Hi [First Name],', template.body)
        self.assertIn('I came across [Company Name] and had a look at your website.', template.body)
        self.assertIn('Best regards,\nSalah', template.body)

    def test_create_list_edit_delete_and_validation(self):
        created = self.client.post(
            LIST_URL,
            {'name': 'Intro', 'subject': 'Hello [Company Name]', 'body': 'Hi [First Name],'},
            format='json',
        )
        self.assertEqual(created.status_code, 201, created.content)
        template_id = created.json()['id']

        second = self.client.post(
            LIST_URL,
            {'name': 'Follow up', 'subject': 'Following up', 'body': 'Hi [First Name],'},
            format='json',
        )
        self.assertEqual(second.status_code, 201, second.content)

        listed = self.client.get(LIST_URL)
        self.assertEqual(listed.status_code, 200)
        self.assertNotIsInstance(listed.json(), dict)
        self.assertGreaterEqual(len(listed.json()), 2)

        patched = self.client.patch(detail_url(template_id), {'subject': 'Updated'}, format='json')
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()['subject'], 'Updated')
        self.assertEqual(patched.json()['body'], 'Hi [First Name],')

        invalid = self.client.post(LIST_URL, {'name': '', 'subject': ''}, format='json')
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('name', invalid.json())
        self.assertIn('subject', invalid.json())

        deleted = self.client.delete(detail_url(template_id))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(EmailTemplate.objects.filter(pk=template_id).exists())
