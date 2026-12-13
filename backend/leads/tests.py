from django.contrib import admin
from rest_framework.test import APITestCase

from .models import Lead, Stage

LIST_URL = '/api/leads/'
REORDER_URL = '/api/leads/reorder/'


def detail_url(lead_id):
    return f'/api/leads/{lead_id}/'


def stage(name):
    return Stage.objects.get(name=name)


def stage_pk(name):
    return stage(name).pk


def sid(name):
    """Stage id as a string, as it appears in reorder payload keys."""
    return str(stage_pk(name))


def default_stage():
    return Stage.objects.order_by('position', 'id').first()


def lead_payload(**overrides):
    payload = {'contact_name': 'Ada Lovelace'}
    payload.update(overrides)
    return payload


def complete_stages():
    return {str(pk): [] for pk in Stage.objects.values_list('id', flat=True)}


def make_lead(**overrides):
    defaults = {'contact_name': 'Grace Hopper'}
    if 'stage' not in overrides:
        defaults['stage'] = default_stage()
    defaults.update(overrides)
    if isinstance(defaults.get('stage'), str):
        defaults['stage'] = stage(defaults['stage'])
    return Lead.objects.create(**defaults)


class LeadCRUDTests(APITestCase):
    def test_crud(self):
        created = self.client.post(LIST_URL, lead_payload(description='Inbound'), format='json')
        self.assertEqual(created.status_code, 201, created.content)
        lead = created.json()
        lead_id = lead['id']
        self.assertEqual(lead['contact_name'], 'Ada Lovelace')
        self.assertEqual(lead['description'], 'Inbound')
        self.assertEqual(lead['stage'], stage_pk('New Inquiry'))
        self.assertEqual(lead['order'], 0)

        listed = self.client.get(LIST_URL)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.json()), 1)
        self.assertNotIsInstance(listed.json(), dict)  # no pagination envelope

        detail = self.client.get(detail_url(lead_id))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()['id'], lead_id)

        patched = self.client.patch(
            detail_url(lead_id),
            {'stage': stage_pk('Contacted'), 'description': 'Follow up'},
            format='json',
        )
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertEqual(patched.json()['stage'], stage_pk('Contacted'))
        self.assertEqual(patched.json()['description'], 'Follow up')
        self.assertEqual(patched.json()['contact_name'], 'Ada Lovelace')

        replaced = self.client.put(
            detail_url(lead_id),
            lead_payload(
                contact_name='Ada King',
                description='E-commerce redesign',
                stage=stage_pk('Qualified'),
            ),
            format='json',
        )
        self.assertEqual(replaced.status_code, 200, replaced.content)
        self.assertEqual(replaced.json()['contact_name'], 'Ada King')
        self.assertEqual(replaced.json()['description'], 'E-commerce redesign')
        self.assertEqual(replaced.json()['stage'], stage_pk('Qualified'))

        deleted = self.client.delete(detail_url(lead_id))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Lead.objects.filter(pk=lead_id).exists())
        self.assertEqual(self.client.get(detail_url(lead_id)).status_code, 404)
        self.assertEqual(self.client.get(LIST_URL).json(), [])

    def test_contact_name_required(self):
        resp = self.client.post(LIST_URL, {}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('contact_name', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(contact_name=''), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('contact_name', resp.json())

    def test_optional_fields_default_blank(self):
        resp = self.client.post(LIST_URL, lead_payload(), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        for field in (
            'job_title',
            'company_name',
            'website',
            'business_category',
            'description',
            'company_size',
            'business_address',
            'city',
            'state_region',
            'country',
            'postal_code',
            'linkedin_url',
            'contact_type',
            'phone',
        ):
            self.assertEqual(body[field], '', field)

    def test_stage_defaults_to_lowest_position_stage(self):
        ids = []
        for _ in range(3):
            resp = self.client.post(LIST_URL, lead_payload(), format='json')
            self.assertEqual(resp.status_code, 201, resp.content)
            ids.append(resp.json())
        self.assertEqual([lead['stage'] for lead in ids], [default_stage().pk] * 3)
        self.assertEqual([lead['order'] for lead in ids], [0, 1, 2])

    def test_admin_registered(self):
        self.assertTrue(admin.site.is_registered(Lead))
        self.assertTrue(admin.site.is_registered(Stage))


class LeadFieldTests(APITestCase):
    ADDED_FIELDS = [
        'job_title',
        'email',
        'phone',
        'linkedin_url',
        'contact_type',
        'business_name',
        'company_name',
        'website',
        'business_category',
        'description',
        'company_size',
        'business_address',
        'city',
        'state_region',
        'country',
        'postal_code',
    ]

    def test_added_fields_serialization(self):
        payload = lead_payload(
            job_title='Owner',
            email='person@example.com',
            phone='+1 (555) 123-4567',
            linkedin_url='https://www.linkedin.com/in/ada',
            contact_type='owner',
            business_name='Acme Dental',
            company_name='Acme Dental LLC',
            website='acme.example',
            business_category='Dental clinic',
            description='Family dental practice',
            company_size='11-50',
            business_address='123 Main St, Springfield, IL 62704',
            city='Springfield',
            state_region='IL',
            country='USA',
            postal_code='62704',
        )
        resp = self.client.post(LIST_URL, payload, format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        body = resp.json()
        for field in self.ADDED_FIELDS:
            self.assertIn(field, body)
        for field in self.ADDED_FIELDS:
            self.assertEqual(body[field], payload[field], field)

        fetched = self.client.get(detail_url(body['id'])).json()
        for field in self.ADDED_FIELDS:
            self.assertEqual(fetched[field], payload[field], field)

    def test_contact_type_choices(self):
        for value in ('owner', 'founder', 'manager', 'employee'):
            resp = self.client.post(LIST_URL, lead_payload(contact_type=value), format='json')
            self.assertEqual(resp.status_code, 201, f'contact_type={value}: {resp.content}')
            self.assertEqual(resp.json()['contact_type'], value)

        resp = self.client.post(LIST_URL, lead_payload(contact_type='ceo'), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('contact_type', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(contact_type=''), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

    def test_linkedin_url_validation(self):
        resp = self.client.post(
            LIST_URL, lead_payload(linkedin_url='not-a-url'), format='json'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('linkedin_url', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(linkedin_url=''), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

    def test_email_validation(self):
        resp = self.client.post(LIST_URL, lead_payload(email=''), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

        resp = self.client.post(LIST_URL, lead_payload(email='person@example.com'), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)

        resp = self.client.post(LIST_URL, lead_payload(email='not-an-email'), format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('email', resp.json())

        lead_id = self.client.post(LIST_URL, lead_payload(), format='json').json()['id']
        resp = self.client.patch(detail_url(lead_id), {'email': 'nope'}, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('email', resp.json())

    def test_stage_must_be_a_known_stage_id(self):
        resp = self.client.post(LIST_URL, lead_payload(stage=999999), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('stage', resp.json())

        resp = self.client.post(LIST_URL, lead_payload(stage='new'), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('stage', resp.json())


class LeadOrderingTests(APITestCase):
    def test_create_appends_order_at_end_of_stage(self):
        first = self.client.post(LIST_URL, lead_payload(), format='json').json()
        second = self.client.post(LIST_URL, lead_payload(), format='json').json()
        third = self.client.post(LIST_URL, lead_payload(), format='json').json()
        other = self.client.post(
            LIST_URL, lead_payload(stage=stage_pk('Contacted')), format='json'
        ).json()
        fourth = self.client.post(LIST_URL, lead_payload(), format='json').json()

        self.assertEqual(
            [first['order'], second['order'], third['order'], fourth['order']], [0, 1, 2, 3]
        )
        self.assertEqual(other['stage'], stage_pk('Contacted'))
        self.assertEqual(other['order'], 0)
        self.assertEqual(Lead.objects.get(pk=first['id']).order, 0)

    def test_create_order_cannot_be_forced(self):
        resp = self.client.post(LIST_URL, lead_payload(order=99), format='json')
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(resp.json()['order'], 0)

    def test_list_ordered_by_stage_position_order_created_at(self):
        positions = {s.pk: s.position for s in Stage.objects.all()}
        make_lead(order=2, stage='New Inquiry')
        make_lead(order=0, stage='New Inquiry')
        make_lead(order=1, stage='New Inquiry')
        make_lead(order=0, stage='Contacted')
        resp = self.client.get(LIST_URL)
        keys = [(positions[lead['stage']], lead['order']) for lead in resp.json()]
        self.assertEqual(keys, sorted(keys))

    def test_list_ordered_by_created_at_descending_within_stage_and_order(self):
        from datetime import timedelta

        from django.utils import timezone

        now = timezone.now()
        older = make_lead(stage='New Inquiry', order=0).id
        newer = make_lead(stage='New Inquiry', order=0).id
        Lead.objects.filter(pk=older).update(created_at=now - timedelta(hours=1))
        Lead.objects.filter(pk=newer).update(created_at=now)

        ids = [lead['id'] for lead in self.client.get(LIST_URL).json()]
        self.assertLess(ids.index(newer), ids.index(older))

    def test_patch_stage_allowed_without_reindex(self):
        a = make_lead(stage='New Inquiry', order=0)
        b = make_lead(stage='New Inquiry', order=1)
        resp = self.client.patch(detail_url(b.id), {'stage': stage_pk('Contacted')}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual((a.stage_id, a.order), (stage_pk('New Inquiry'), 0))
        self.assertEqual((b.stage_id, b.order), (stage_pk('Contacted'), 1))


class LeadReorderTests(APITestCase):
    def test_reorder_across_stages_reindex_and_reorder(self):
        leads = [make_lead(stage='New Inquiry', order=i) for i in range(4)]
        a, b, c, d = [lead.id for lead in leads]

        stages = complete_stages()
        stages[sid('New Inquiry')] = [d, a]
        stages[sid('Contacted')] = [c]
        stages[sid('Qualified')] = [b]

        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)

        def check(lead_id, stage_name, order):
            lead = Lead.objects.get(pk=lead_id)
            self.assertEqual((lead.stage_id, lead.order), (stage_pk(stage_name), order))

        check(d, 'New Inquiry', 0)
        check(a, 'New Inquiry', 1)
        check(c, 'Contacted', 0)
        check(b, 'Qualified', 0)

        # contiguous zero-based reindex per stage in returned listing
        listed = self.client.get(LIST_URL).json()
        by_stage = {}
        for lead in listed:
            by_stage.setdefault(lead['stage'], []).append(lead['order'])
        for stage_id, orders in by_stage.items():
            self.assertEqual(orders, list(range(len(orders))), stage_id)

        # second reorder shuffles within a stage
        stages = complete_stages()
        stages[sid('New Inquiry')] = [a, d]
        stages[sid('Contacted')] = [c]
        stages[sid('Qualified')] = [b]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        check(a, 'New Inquiry', 0)
        check(d, 'New Inquiry', 1)

    def test_reorder_reindex_removing_and_adding_within_stage(self):
        a = make_lead(stage='New Inquiry', order=0).id
        b = make_lead(stage='New Inquiry', order=1).id
        c = make_lead(stage='Contacted', order=0).id

        stages = complete_stages()
        stages[sid('New Inquiry')] = [a, c, b]
        stages[sid('Contacted')] = []
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(Lead.objects.get(pk=a).order, 0)
        self.assertEqual(Lead.objects.get(pk=c).order, 1)
        self.assertEqual(Lead.objects.get(pk=b).order, 2)
        self.assertEqual(Lead.objects.get(pk=c).stage_id, stage_pk('New Inquiry'))

    def test_unknown_stage_key_rejected(self):
        lead = make_lead(stage='New Inquiry', order=0)
        stages = complete_stages()
        stages[sid('New Inquiry')] = [lead.id]
        stages['999999'] = []
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown stage', resp.json()['detail'])
        lead.refresh_from_db()
        self.assertEqual((lead.stage_id, lead.order), (stage_pk('New Inquiry'), 0))

    def test_invalid_stage_key_rejected(self):
        lead = make_lead(stage='New Inquiry', order=0)
        stages = complete_stages()
        stages[sid('New Inquiry')] = [lead.id]
        stages['bogus'] = []
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown stage', resp.json()['detail'])
        lead.refresh_from_db()
        self.assertEqual((lead.stage_id, lead.order), (stage_pk('New Inquiry'), 0))

    def test_unknown_id_rejected(self):
        lead = make_lead(stage='New Inquiry', order=0)
        stages = complete_stages()
        stages[sid('New Inquiry')] = [lead.id + 9999]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Unknown lead ID', resp.json()['detail'])
        lead.refresh_from_db()
        self.assertEqual((lead.stage_id, lead.order), (stage_pk('New Inquiry'), 0))

    def test_duplicate_id_rejected(self):
        a = make_lead(stage='New Inquiry', order=0).id
        b = make_lead(stage='New Inquiry', order=1).id
        stages = complete_stages()
        stages[sid('New Inquiry')] = [a, a]
        stages[sid('Contacted')] = [b]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Duplicate lead ID', resp.json()['detail'])

    def test_duplicate_id_across_stages_rejected(self):
        a = make_lead(stage='New Inquiry', order=0).id
        stages = complete_stages()
        stages[sid('New Inquiry')] = [a]
        stages[sid('Contacted')] = [a]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Duplicate lead ID', resp.json()['detail'])

    def test_missing_id_rejected(self):
        a = make_lead(stage='New Inquiry', order=0).id
        make_lead(stage='New Inquiry', order=1)
        stages = complete_stages()
        stages[sid('New Inquiry')] = [a]
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('Missing lead ID', resp.json()['detail'])

    def test_non_integer_ids_rejected(self):
        lead = make_lead(stage='New Inquiry', order=0)
        for bad_id in ['1', 1.5, True, None, lead.id + 0.0]:
            stages = complete_stages()
            stages[sid('New Inquiry')] = [bad_id]
            resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
            self.assertEqual(resp.status_code, 400, f'id={bad_id!r}: {resp.content}')
            self.assertIn('integer', resp.json()['detail'])

    def test_malformed_payloads_rejected(self):
        make_lead()
        for payload in [{}, {'stages': []}, {'stages': None}, {'stages': {'1': 'x'}}]:
            resp = self.client.post(REORDER_URL, payload, format='json')
            self.assertEqual(resp.status_code, 400, resp.content)
            self.assertIn('detail', resp.json())

    def test_invalid_reorder_is_atomic(self):
        a = make_lead(stage='New Inquiry', order=0)
        b = make_lead(stage='Contacted', order=0)
        stages = complete_stages()
        stages[sid('New Inquiry')] = [b.id]
        stages[sid('Contacted')] = [a.id]
        stages[sid('Qualified')] = [b.id]  # duplicate b; nothing should change
        resp = self.client.post(REORDER_URL, {'stages': stages}, format='json')
        self.assertEqual(resp.status_code, 400, resp.content)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual((a.stage_id, a.order), (stage_pk('New Inquiry'), 0))
        self.assertEqual((b.stage_id, b.order), (stage_pk('Contacted'), 0))
