import io
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APITestCase

from .models import EmailSignature

SIGNATURE_URL = '/api/signature/'
UPLOAD_URL = '/api/signature/upload/'


def png_bytes(size=(120, 90), color=(22, 163, 74, 255)) -> bytes:
    buffer = io.BytesIO()
    Image.new('RGBA', size, color).save(buffer, format='PNG')
    return buffer.getvalue()


class SignatureSettingsTests(APITestCase):
    def test_get_returns_defaults_and_creates_row(self):
        response = self.client.get(SIGNATURE_URL)
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['name'], 'Salah Saadaoui')
        self.assertEqual(payload['company'], 'Leadora')
        self.assertEqual(payload['email'], 'salahsaadaoui8@gmail.com')
        self.assertEqual(EmailSignature.objects.count(), 1)

    def test_put_persists_identity(self):
        response = self.client.put(
            SIGNATURE_URL,
            {
                'name': 'Salah Saadaoui',
                'role': 'CEO',
                'company': 'Leadora',
                'email': 'hello@leadora.example',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200, response.content)
        row = EmailSignature.objects.get()
        self.assertEqual(row.role, 'CEO')
        self.assertEqual(row.email, 'hello@leadora.example')

    def test_put_rejects_empty_name_and_bad_email(self):
        bad_name = self.client.put(
            SIGNATURE_URL,
            {'name': '', 'role': 'CEO', 'company': 'Leadora', 'email': 'a@b.co'},
            format='json',
        )
        self.assertEqual(bad_name.status_code, 400)
        self.assertIn('name', bad_name.json())

        bad_email = self.client.put(
            SIGNATURE_URL,
            {'name': 'Salah', 'role': 'CEO', 'company': 'Leadora', 'email': 'nope'},
            format='json',
        )
        self.assertEqual(bad_email.status_code, 400)
        self.assertIn('email', bad_email.json())

    def test_preview_renders_html_without_tracking_pixel(self):
        response = self.client.get('/api/signature/preview/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('text/html'))
        html = response.content.decode()
        self.assertIn('Salah Saadaoui', html)
        self.assertIn('Leadora', html)
        self.assertIn('/api/email-signature/profile-fragmented.gif', html)
        self.assertNotIn('/api/email-tracking/', html)


class SignatureUploadTests(APITestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.asset_dir = Path(self.tmp.name)
        for target in ('outreach.views_signature.SIGNATURE_ASSET_DIR', 'outreach.signature.SIGNATURE_ASSET_DIR'):
            patcher = patch(target, self.asset_dir)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_upload_portrait_saves_cutout_and_gif(self):
        upload = SimpleUploadedFile('face.png', png_bytes(), content_type='image/png')
        response = self.client.post(f'{UPLOAD_URL}?kind=portrait', {'asset': upload})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['asset_url'], '/api/email-signature/profile-fragmented.gif')
        self.assertTrue((self.asset_dir / 'portrait-cutout.png').is_file())
        self.assertTrue((self.asset_dir / 'profile-fragmented.gif').is_file())

    def test_upload_logo_saves_brand_mark(self):
        upload = SimpleUploadedFile('logo.png', png_bytes(), content_type='image/png')
        response = self.client.post(f'{UPLOAD_URL}?kind=logo', {'asset': upload})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['asset_url'], '/api/email-signature/brand-mark.png')
        self.assertTrue((self.asset_dir / 'brand-mark.png').is_file())

    def test_upload_rejects_bad_kind(self):
        upload = SimpleUploadedFile('face.png', png_bytes(), content_type='image/png')
        response = self.client.post(f'{UPLOAD_URL}?kind=avatar', {'asset': upload})
        self.assertEqual(response.status_code, 400)

    def test_upload_rejects_non_image(self):
        upload = SimpleUploadedFile('notes.txt', b'not an image', content_type='text/plain')
        response = self.client.post(UPLOAD_URL, {'asset': upload})
        self.assertEqual(response.status_code, 400)

    def test_upload_rejects_oversized_file(self):
        upload = SimpleUploadedFile(
            'huge.png', b'0' * (5 * 1024 * 1024 + 1), content_type='image/png'
        )
        response = self.client.post(UPLOAD_URL, {'asset': upload})
        self.assertEqual(response.status_code, 400)
