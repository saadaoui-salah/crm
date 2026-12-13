from django.contrib import admin
from rest_framework.test import APITestCase

from .models import SOURCE_KEYS, SOURCES, STAGE_KEYS, Lead

LIST_URL = '/api/leads/'
REORDER_URL = '/api/leads/reorder/'


def detail_url(lead_id):
    return f'/api/leads/{lead_id}/'


def lead_payload(**overrides):
    payload = {'contact_name': 'Ada Lovelace', 'project_title': 'Corporate website'}
    payload.update(overrides)
    return payload


def complete_stages():
    return {key: [] for key in STAGE_KEYS}


def make_lead(**overrides):
    defaults = {'contact_name': 'Grace Hopper', 'project_title': 'Web app'}
    defaults.update(overrides)
    return Lead.objects.create(**defaults)


class LeadCRUDTests(APITestCase):
    def test_crud(self):
        created = self.client.post(LIST_URL, lead_payload(priority='high', notes='Inbound'), format='json')
        self.assertEqual(created.status_code, 201, created.content)
        lead = created.json()
        lead_id = lead['id']
        self.assertEqual(lead['contact_name'], 'Ada Lovelace')
        self.assertEqual(lead['project_title'], 'Corporate website')
        self.assertEqual(lead['priority'], 'high')
        self.assertEqual(lead['stage'], 'new')
        self.assertEqual(lead['order'], 0)

        listed = self.client.get(LIST_URL)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        self.assertNotIsInstance(listed.json(), dict)  # no pagination envelope

        detail = self.client.get(detail_url(lead_id))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['id'], lead_id)

        patched = self.client.patch(detail_url(lead_id), {'stage': 'contacted', 'priority': 'low'}, format='json')
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()['stage'], 'contacted')
        self.assertEqual(patched.json()['priority'], 'low')
        self.assertEqual(patched.json()['contact_name'], 'Ada Lovelace')

        replaced = self.client.put(
            detail_url(lead_id),
            lead_payload(contact_name='Ada King', project_title='E-commerce redesign', stage='qualified'),
            format='json',
        )
        self.assertEqual(replaced.status_code, 200, replaced.content)
        self.assertEqual(replaced.json()['contact_name'], 'Ada King')
        self.assertEqual(replaced.json()['project_title'], 'E-commerce redesign')
        self.assertEqual(replaced.json()['stage'], 'qualified')

        deleted = self.client.delete(detail_url(lead_id))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Lead.objects.filter(pk=lead_id).exists())
        self.assertEqual(self.client.get(detail_url(lead_id)).status_code, 404)
        self.assertEqual(self.client.get(LIST_URL).json(), [])

    def test_contact_name_and_project_title_required(self):
        resp = self.client.post(LIST_URL, {}, format='json')
        self.assertEqual(resp.status_code, 400)
        errors = resp.json()
        self.assertIn('contact_name', errors)
        self.assertIn('project_title', errors)

        resp = self.client.post(LIST_URL, lead_payload(contact_name=''), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('contact_name', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(project_title=''), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('project_title', resp.json())

    def test_business_name_not_required_and_defaults_blank(self):
        resp = self.client.post(LIST_URL, lead_payload(), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertEqual(body['business_name'], '')
        self.assertEqual(body['google_maps_url'], '')
        self.assertEqual(body['website'], '')
        self.assertEqual(body['address'], '')
        self.assertEqual(body['business_category'], '')
        self.assertEqual(body['phone'], '')
        self.assertIsNone(body['rating'])
        self.assertIsNone(body['reviews_count'])

    def test_admin_registered(self):
        self.assertTrue(admin.site.is_registered(Lead))


class LeadFieldTests(APITestCase):
    ADDED_FIELDS = [
        'business_name',
        'google_maps_url',
        'website',
        'phone',
        'address',
        'rating',
        'reviews_count',
        'business_category',
    ]

    def test_added_fields_serialization(self):
        payload = lead_payload(
            business_name='Acme Dental',
            google_maps_url='www.google.com/maps/place/Acme Dental?query=acme&hl=en&ll=1,2#frag',
            website='acme.example',  # no scheme
            phone='+1 (555) 123-4567',
            address='123 Main St, Springfield, IL 62704',
            rating=4.5,
            reviews_count=87,
            business_category='Dental clinic',
        )
        resp = self.client.post(LIST_URL, payload, format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        for field in self.ADDED_FIELDS:
            self.assertIn(field, body)
        self.assertEqual(body['business_name'], 'Acme Dental')
        self.assertEqual(body['google_maps_url'], payload['google_maps_url'])
        self.assertEqual(body['website'], 'acme.example')
        self.assertEqual(body['phone'], '+1 (555) 123-4567')
        self.assertEqual(body['address'], '123 Main St, Springfield, IL 62704')
        self.assertEqual(body['business_category'], 'Dental clinic')
        self.assertEqual(body['rating'], 4.5)
        self.assertIsInstance(body['rating'], (int, float))
        self.assertEqual(body['reviews_count'], 87)
        self.assertIsInstance(body['reviews_count'], int)

        fetched = self.client.get(detail_url(body['id'])).json()
        self.assertEqual(fetched['rating'], 4.5)
        self.assertEqual(fetched['reviews_count'], 87)

    def test_blank_rating_and_reviews_count_become_null(self):
        resp = self.client.post(LIST_URL, lead_payload(rating='', reviews_count=''), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        self.assertIsNone(body['rating'])
        self.assertIsNone(body['reviews_count'])
        lead_id = body['id']

        resp = self.client.patch(detail_url(lead_id), {'rating': 4.3, 'reviews_count': 12}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['rating'], 4.3)
        self.assertEqual(resp.json()['reviews_count'], 12)

        resp = self.client.patch(detail_url(lead_id), {'rating': '', 'reviews_count': ''}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertIsNone(resp.json()['rating'])
        self.assertIsNone(resp.json()['reviews_count'])

        resp = self.client.patch(detail_url(lead_id), {'rating': 3, 'reviews_count': 5}, format='json')
        resp = self.client.patch(detail_url(lead_id), {'rating': None, 'reviews_count': None}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertIsNone(resp.json()['rating'])
        self.assertIsNone(resp.json()['reviews_count'])

    def test_rating_and_reviews_count_ranges(self):
        invalid = [
            ('rating', -1),
            ('rating', 5.1),
            ('rating', 6),
            ('rating', 'not-a-number'),
            ('reviews_count', -1),
            ('reviews_count', 'not-a-number'),
            ('reviews_count', 1.5),
        ]
        for field, value in invalid:
            resp = self.client.post(LIST_URL, lead_payload(**{field: value}), format='json')
            self.assertEqual(resp.status_code, 400, f'{field}={value}: {resp.content}')
            self.assertIn(field, resp.json())

        for value in (0, 5, '', None):
            resp = self.client.post(LIST_URL, lead_payload(rating=value), format='json')
            self.assertEqual(resp.status_code, 201, f'rating={value}: {resp.content}')

    def test_source_choices_include_google_maps_and_upsto(self):
        known = {'website', 'referral', 'social', 'email', 'cold-outreach', 'other', 'google-maps', 'upsto'}
        self.assertTrue(known.issubset(set(SOURCE_KEYS)))
        labels = dict(SOURCES)
        self.assertEqual(labels['google-maps'], 'Google Maps')
        self.assertEqual(labels['upsto'], 'Upsto')

        for source in ('google-maps', 'upsto', 'website', 'referral', 'social', 'email', 'cold-outreach', 'other'):
            resp = self.client.post(LIST_URL, lead_payload(source=source), format='json')
            self.assertEqual(resp.status_code, 201, f'source={source}: {resp.content}')
            self.assertEqual(resp.json()['source'], source)

        resp = self.client.post(LIST_URL, lead_payload(source='google-maps-invalid'), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('source', resp.json())

    def test_email_validation(self):
        resp = self.client.post(LIST_URL, lead_payload(email=''), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

        resp = self.client.post(LIST_URL, lead_payload(email='person@example.com'), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

        resp = self.client.post(LIST_URL, lead_payload(email='not-an-email'), format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('email', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(email='person@'), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('email', resp.json())

        lead_id = self.client.post(LIST_URL, lead_payload(), format='json').json()['id']
        resp = self.client.patch(detail_url(lead_id), {'email': 'nope'}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('email', resp.json())

    def test_other_validation(self):
        for field, value in [
            ('budget', -1),
            ('budget', 'nope'),
            ('stage', 'bogus'),
            ('priority', 'urgent'),
            ('project_type', 'blog'),
        ]:
            resp = self.client.post(LIST_URL, lead_payload(**{field: value}), format='json')
            self.assertEqual(resp.status_code, 400, f'{field}={value}: {resp.content}')
            self.assertIn(field, resp.json())

        lead = make_lead()
        resp = self.client.patch(detail_url(lead.id), {'stage': 'bogus'}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('stage', resp.json())


class LeadOrderingTests(APITestCase):
    def test_create_appends_order_at_end_of_stage(self):
        first = self.client.post(LIST_URL, lead_payload(), format='json').json()
        second = self.client.post(LIST_URL, lead_payload(project_title='Second'), format='json').json()
        third = self.client.post(LIST_URL, lead_payload(project_title='Third'), format='json').json()
        other = self.client.post(LIST_URL, lead_payload(stage='contacted'), format='json').json()
        fourth = self.client.post(LIST_URL, lead_payload(project_title='Fourth'), format='json').json()

        self.assertEqual([first['order'], second['order'], third['order'], fourth['order']], [0, 1, 2, 3])
        self.assertEqual(other['stage'], 'contacted')
        self.assertEqual(other['order'], 0)
        self.assertEqual(Lead.objects.get(pk=first['id']).order, 0)

    def test_create_order_cannot_be_forced(self):
        resp = self.client.post(LIST_URL, lead_payload(order=99), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()['order'], 0)

    def test_list_ordered_by_stage_order_created_at(self):
        make_lead(project_title='n2', stage='new', order=2)
        make_lead(project_title='n0', stage='new', order=0)
        make_lead(project_title='n1', stage='new', order=1)
        make_lead(project_title='c0', stage='contacted', order=0)
        resp = self.client.get(LIST_URL)
        keys = [(lead['stage'], lead['order']) for lead in resp.json()]
        self.assertEqual(keys, sorted(keys, key=lambda pair: (pair[0], pair[1])))

    def test_list_ordered_by_created_at_descending_within_stage_and_order(self):
        from datetime import timedelta

        from django.utils import timezone

        now = timezone.now()
        older = make_lead(project_title='older', stage='new', order=0).id
        newer = make_lead(project_title='newer', stage='new', order=0).id
        Lead.objects.filter(pk=older).update(created_at=now - timedelta(hours=1))
        Lead.objects.filter(pk=newer).update(created_at=now)

        titles = [lead['project_title'] for lead in self.client.get(LIST_URL).json()]
        self.assertLess(titles.index('newer'), titles.index('older'))

    def test_patch_stage_allowed_without_reindex(self):
        a = make_lead(stage='new', order=0)
        b = make_lead(stage='new', order=1)
        resp = self.client.patch(detail_url(b.id), {'stage': 'contacted'}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual((a.stage, a.order), ('new', 0))
        self.assertEqual((b.stage, b.order), ('contacted', 1))


class LeadReorderTests(APITestCase):
    def test_reorder_across_stages_reindex_and_reorder(self):
        leads = [make_lead(project_title=f'P{i}', stage='new', order=i) for i in range(4)]
        a, b, c, d = [lead.id for lead in leads]

        stages = complete_stages()
        stages['new'] = [d, a]
        stages['contacted'] = [c]
        stages['qualified'] = [b]

        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)

        def check(lead_id, stage, order):
            lead = Lead.objects.get(pk=lead_id)
            self.assertEqual((lead.stage, lead.order), (stage, order))

        check(d, 'new', 0)
        check(a, 'new', 1)
        check(c, 'contacted', 0)
        check(b, 'qualified', 0)

        # contiguous zero-based reindex per stage in returned listing
        listed = self.client.get(LIST_URL).json()
        by_stage = {}
        for lead in listed:
            by_stage.setdefault(lead['stage'], []).append(lead['order'])
        for stage_key, orders in by_stage.items():
            self.assertEqual(orders, list(range(len(orders))), stage_key)

        # second reorder shuffles within a stage
        stages = complete_stages()
        stages['new'] = [a, d]
        stages['contacted'] = [c]
        stages['qualified'] = [b]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        check(a, 'new', 0)
        check(d, 'new', 1)

    def test_reorder_reindex_removing_and_adding_within_stage(self):
        a = make_lead(stage='new', order=0).id
        b = make_lead(stage='new', order=1).id
        c = make_lead(stage='contacted', order=0).id

        stages = complete_stages()
        stages['new'] = [a, c, b]  # move c into new, reorder others
        stages['contacted'] = []
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(Lead.objects.get(pk=a).order, 0)
        self.assertEqual(Lead.objects.get(pk=c).order, 1)
        self.assertEqual(Lead.objects.get(pk=b).order, 2)
        self.assertEqual(Lead.objects.get(pk=c).stage, 'new')

    def test_invalid_stage_key_rejected(self):
        lead = make_lead(stage='new', order=0)
        stages = complete_stages()
        stages['new'] = [lead.id]
        stages['bogus'] = []
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown stage', resp.json()['detail'])
        lead.refresh_from_db()
        self.assertEqual((lead.stage, lead.order), ('new', 0))

    def test_invalid_stage_value_rejected(self):
        resp = self.client.post(REORDER_URL, {'stages': {'new': [], 'bogus': []}}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('Unknown stage', resp.json()['detail'])

    def test_unknown_id_rejected(self):
        lead = make_lead(stage='new', order=0)
        stages = complete_stages()
        stages['new'] = [lead.id + 9999]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown lead ID', resp.json()['detail'])
        lead.refresh_from_db()
        self.assertEqual((lead.stage, lead.order), ('new', 0))

    def test_duplicate_id_rejected(self):
        a = make_lead(stage='new', order=0).id
        b = make_lead(stage='new', order=1).id
        stages = complete_stages()
        stages['new'] = [a, a]
        stages['contacted'] = [b]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Duplicate lead ID', resp.json()['detail'])

    def test_duplicate_id_across_stages_rejected(self):
        a = make_lead(stage='new', order=0).id
        stages = complete_stages()
        stages['new'] = [a]
        stages['contacted'] = [a]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('Duplicate lead ID', resp.json()['detail'])

    def test_missing_id_rejected(self):
        a = make_lead(stage='new', order=0).id
        make_lead(stage='new', order=1)
        stages = complete_stages()
        stages['new'] = [a]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Missing lead ID', resp.json()['detail'])

    def test_non_integer_ids_rejected(self):
        lead = make_lead(stage='new', order=0)
        for bad_id in ['1', 1.5, True, None, lead.id + 0.0]:
            stages = complete_stages()
            stages['new'] = [bad_id]
            resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
            self.assertEqual(resp.status_code, 400, f'id={bad_id!r}: {resp.content}')
            self.assertIn('integer', resp.json()['detail'])

    def test_malformed_payloads_rejected(self):
        make_lead()
        for payload in [{}, {'stages': []}, {'stages': None}, {'stages': {'new': 'x'}}]:
            resp = self.client.post(REORDER_URL, payload, format='json')
            self.assertEqual(resp.status_code, 400, resp.content)
            self.assertIn('detail', resp.json())

    def test_invalid_reorder_is_atomic(self):
        a = make_lead(stage='new', order=0)
        b = make_lead(stage='contacted', order=0)
        stages = complete_stages()
        stages['new'] = [b.id]  # valid lists + a duplicate-style invalid: a would be moved but payload incomplete...
        stages['contacted'] = [a.id]
        stages['qualified'] = [b.id]  # duplicate b + missing check; nothing should change
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual((a.stage, a.order), ('new', 0))
        self.assertEqual((b.stage, b.order), ('contacted', 0))
