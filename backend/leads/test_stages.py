from rest_framework.test import APITestCase

from .models import Stage
from .tests import make_lead, stage

STAGES_URL = '/api/stages/'
STAGES_REORDER_URL = '/api/stages/reorder/'

DEFAULT_STAGE_COLORS = [
    ('New Inquiry', '#3b82f6'),
    ('Contacted', '#8b5cf6'),
    ('Qualified', '#06b6d4'),
    ('Proposal Sent', '#f59e0b'),
    ('Negotiation', '#ec4899'),
    ('Won', '#22c55e'),
    ('Lost', '#ef4444'),
]


def detail_url(stage_id):
    return f'/api/stages/{stage_id}/'


class StageAPITests(APITestCase):
    def test_list_ordered_by_position_with_lead_count(self):
        make_lead(stage='New Inquiry')
        make_lead(stage='New Inquiry')
        make_lead(stage='Contacted')

        resp = self.client.get(STAGES_URL)
        self.assertEqual(resp.status_code, 200)
        self.assertNotIsInstance(resp.json(), dict)
        body = resp.json()
        self.assertEqual(len(body), 7)
        self.assertEqual(
            [(item['name'], item['color']) for item in body], DEFAULT_STAGE_COLORS
        )
        self.assertEqual([item['position'] for item in body], list(range(7)))
        for item in body:
            self.assertEqual(
                sorted(item.keys()), ['color', 'id', 'lead_count', 'name', 'position']
            )
        counts = {item['name']: item['lead_count'] for item in body}
        self.assertEqual(counts['New Inquiry'], 2)
        self.assertEqual(counts['Contacted'], 1)
        self.assertEqual(counts['Qualified'], 0)

    def test_create_appends_position_and_default_color(self):
        resp = self.client.post(STAGES_URL, {'name': 'On Hold'}, format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual(body['name'], 'On Hold')
        self.assertEqual(body['position'], 7)
        self.assertEqual(body['color'], '#3b82f6')
        self.assertEqual(body['lead_count'], 0)

        resp = self.client.post(
            STAGES_URL, {'name': 'Archive', 'color': '#123456'}, format='json'
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()['position'], 8)
        self.assertEqual(resp.json()['color'], '#123456')

        resp = self.client.post(STAGES_URL, {}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('name', resp.json())

    def test_create_rejects_non_hex_color(self):
        resp = self.client.post(
            STAGES_URL, {'name': 'Bad Color', 'color': 'blue'}, format='json'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('color', resp.json())

    def test_patch_name_color_and_position(self):
        target = stage('Qualified')

        resp = self.client.patch(
            detail_url(target.pk), {'name': 'Qualified Lead'}, format='json'
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['name'], 'Qualified Lead')
        self.assertEqual(resp.json()['color'], '#06b6d4')  # untouched

        resp = self.client.patch(
            detail_url(target.pk), {'color': '#abcdef'}, format='json'
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['color'], '#abcdef')

        resp = self.client.patch(detail_url(target.pk), {'position': 0}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['position'], 0)

        resp = self.client.patch(detail_url(target.pk), {'color': 'nope'}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('color', resp.json())

    def test_delete_empty_stage(self):
        created = self.client.post(STAGES_URL, {'name': 'Scratch'}, format='json')
        stage_id = created.json()['id']

        resp = self.client.delete(detail_url(stage_id))
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(Stage.objects.filter(pk=stage_id).exists())

    def test_delete_stage_with_leads_blocked(self):
        make_lead(stage='Won')
        make_lead(stage='Won')
        target = stage('Won')

        resp = self.client.delete(detail_url(target.pk))
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertEqual(resp.json(), {'detail': 'Stage has 2 leads'})
        self.assertTrue(Stage.objects.filter(pk=target.pk).exists())
        self.assertEqual(target.leads.count(), 2)

    def test_delete_unknown_stage_returns_404(self):
        resp = self.client.delete(detail_url(999999))
        self.assertEqual(resp.status_code, 404)

    def test_delete_seeded_stage_with_no_leads(self):
        resp = self.client.delete(detail_url(stage('Lost').pk))
        self.assertEqual(resp.status_code, 204)


class StageReorderTests(APITestCase):
    def test_reorder_sets_position_by_index(self):
        ids = list(Stage.objects.values_list('id', flat=True))
        reversed_ids = list(reversed(ids))

        resp = self.client.post(
            STAGES_REORDER_URL, {'order': reversed_ids}, format='json'
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertEqual([item['id'] for item in body], reversed_ids)
        self.assertEqual([item['position'] for item in body], list(range(len(ids))))

        listed = self.client.get(STAGES_URL).json()
        self.assertEqual([item['id'] for item in listed], reversed_ids)

    def test_reorder_requires_every_stage_id(self):
        ids = list(Stage.objects.values_list('id', flat=True))

        resp = self.client.post(
            STAGES_REORDER_URL, {'order': ids[:-1]}, format='json'
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Missing stage ID', resp.json()['detail'])

        resp = self.client.post(
            STAGES_REORDER_URL, {'order': ids + [999999]}, format='json'
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown stage ID', resp.json()['detail'])

        resp = self.client.post(
            STAGES_REORDER_URL, {'order': ids + [ids[0]]}, format='json'
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Duplicate stage ID', resp.json()['detail'])

    def test_reorder_rejects_bad_payloads(self):
        for payload in [{}, {'order': 'x'}, {'order': None}, {'order': [1, '2', 3.5]}]:
            resp = self.client.post(STAGES_REORDER_URL, payload, format='json')
            self.assertEqual(resp.status_code, 400, f'{payload}: {resp.content}')
            self.assertIn('detail', resp.json())

        # nothing moved
        self.assertEqual(
            [item['position'] for item in self.client.get(STAGES_URL).json()],
            list(range(7)),
        )
