from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Lead
from .tests import LIST_URL, make_lead, stage, stage_pk

POOL_URL = '/api/leads/pool/'
CATEGORIES_URL = '/api/leads/categories/'
BULK_MOVE_URL = '/api/leads/bulk-move/'


def ids_of(resp):
    return [lead['id'] for lead in resp.json()]


class LeadFilterTests(APITestCase):
    def setUp(self):
        self.full = make_lead(
            contact_name='Alice Wonder',
            email='alice@example.com',
            phone='555-0100',
            website='https://alice.example',
            business_category='Bar',
        )
        self.partial = make_lead(
            contact_name='Bob Builder',
            email='bob@example.com',
            business_category='Cafe',
        )
        self.bare = make_lead(contact_name='Carol Singer', company_name='Carol Co')
        self.biz = make_lead(contact_name='Dan Owner', business_name='Dan Traders')

    def test_stage_filter(self):
        self.partial.stage = stage('Contacted')
        self.partial.save()
        resp = self.client.get(f'{LIST_URL}?stage={stage_pk("Contacted")}')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ids_of(resp), [self.partial.id])

        resp = self.client.get(f'{LIST_URL}?stage={stage_pk("Qualified")}')
        self.assertEqual(resp.json(), [])

    def test_stage_filter_requires_integer(self):
        resp = self.client.get(f'{LIST_URL}?stage=abc')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('detail', resp.json())

    def test_category_filter_is_exact(self):
        resp = self.client.get(f'{LIST_URL}?category=Bar')
        self.assertEqual(ids_of(resp), [self.full.id])

        resp = self.client.get(f'{LIST_URL}?category=bar')
        self.assertEqual(resp.json(), [])

    def test_has_email_website_phone(self):
        resp = self.client.get(f'{LIST_URL}?has_email=true')
        self.assertEqual(sorted(ids_of(resp)), sorted([self.full.id, self.partial.id]))

        resp = self.client.get(f'{LIST_URL}?has_website=true')
        self.assertEqual(ids_of(resp), [self.full.id])

        resp = self.client.get(f'{LIST_URL}?has_phone=true')
        self.assertEqual(ids_of(resp), [self.full.id])

        resp = self.client.get(f'{LIST_URL}?has_email=false')
        self.assertEqual(
            sorted(ids_of(resp)), sorted([self.bare.id, self.biz.id])
        )

    def test_search_covers_contact_business_company_email(self):
        cases = {
            'alice': [self.full.id],
            'builder': [self.partial.id],
            'carol co': [self.bare.id],
            'bob@': [self.partial.id],
            'dan traders': [self.biz.id],
        }
        for term, expected in cases.items():
            resp = self.client.get(f'{LIST_URL}?search={term}')
            self.assertEqual(resp.status_code, 200, resp.content)
            self.assertEqual(sorted(ids_of(resp)), sorted(expected), term)

    def test_search_is_case_insensitive_and_partial(self):
        resp = self.client.get(f'{LIST_URL}?search=aLiCe')
        self.assertEqual(ids_of(resp), [self.full.id])

    def test_combined_filters(self):
        self.partial.stage = stage('Contacted')
        self.partial.save()
        resp = self.client.get(
            f'{LIST_URL}?stage={stage_pk("Contacted")}&has_email=true&search=bob'
        )
        self.assertEqual(ids_of(resp), [self.partial.id])

        resp = self.client.get(
            f'{LIST_URL}?stage={stage_pk("Contacted")}&has_email=true&search=alice'
        )
        self.assertEqual(resp.json(), [])


class LeadPoolTests(APITestCase):
    def setUp(self):
        self.leads = [make_lead(contact_name=f'Person {i}') for i in range(5)]

    def test_pagination_shape(self):
        resp = self.client.get(f'{POOL_URL}?page=1&page_size=2')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(sorted(body.keys()), ['count', 'results'])
        self.assertEqual(body['count'], 5)
        self.assertEqual(len(body['results']), 2)
        self.assertIn('id', body['results'][0])

        resp = self.client.get(f'{POOL_URL}?page=3&page_size=2')
        body = resp.json()
        self.assertEqual(body['count'], 5)
        self.assertEqual(len(body['results']), 1)

        # default page_size is 50
        resp = self.client.get(POOL_URL)
        body = resp.json()
        self.assertEqual(body['count'], 5)
        self.assertEqual(len(body['results']), 5)

    def test_out_of_range_page_is_empty_but_keeps_count(self):
        resp = self.client.get(f'{POOL_URL}?page=99&page_size=10')
        body = resp.json()
        self.assertEqual(body['count'], 5)
        self.assertEqual(body['results'], [])

    def test_newest_first(self):
        now = timezone.now()
        for index, lead in enumerate(self.leads):
            Lead.objects.filter(pk=lead.pk).update(
                created_at=now - timedelta(days=len(self.leads) - index)
            )

        resp = self.client.get(f'{POOL_URL}?page_size=50')
        ordered = [lead['id'] for lead in resp.json()['results']]
        self.assertEqual(ordered, [lead.id for lead in reversed(self.leads)])

    def test_filters_apply_to_pool(self):
        with_email = make_lead(contact_name='Emailed', email='x@example.com')
        resp = self.client.get(f'{POOL_URL}?has_email=true')
        body = resp.json()
        self.assertEqual(body['count'], 1)
        self.assertEqual(body['results'][0]['id'], with_email.id)

    def test_invalid_pagination_params_rejected(self):
        for query in ('?page=0', '?page=-1', '?page_size=0', '?page=abc', '?stage=abc'):
            resp = self.client.get(POOL_URL + query)
            self.assertEqual(resp.status_code, 400, f'{query}: {resp.content}')
            self.assertIn('detail', resp.json())


class LeadCategoryTests(APITestCase):
    def test_distinct_sorted_non_empty(self):
        make_lead(contact_name='A', business_category='Bar')
        make_lead(contact_name='B', business_category='Cafe')
        make_lead(contact_name='C', business_category='Bar')
        make_lead(contact_name='D', business_category='')
        make_lead(contact_name='E', business_category='Dental clinic')

        resp = self.client.get(CATEGORIES_URL)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), ['Bar', 'Cafe', 'Dental clinic'])

    def test_case_sensitive_sort_and_duplicates_collapsed(self):
        make_lead(contact_name='A', business_category='bar')
        make_lead(contact_name='B', business_category='Bar')
        make_lead(contact_name='C', business_category='bar')

        resp = self.client.get(CATEGORIES_URL)
        self.assertEqual(resp.json(), ['Bar', 'bar'])

    def test_empty_when_no_categories(self):
        make_lead(contact_name='No Category')
        resp = self.client.get(CATEGORIES_URL)
        self.assertEqual(resp.json(), [])


class LeadBulkMoveTests(APITestCase):
    def test_bulk_move_appends_to_end_of_target_stage(self):
        a = make_lead(stage='New Inquiry', order=0)
        b = make_lead(stage='New Inquiry', order=1)
        keep = make_lead(stage='Contacted', order=0)

        resp = self.client.post(
            BULK_MOVE_URL,
            {'lead_ids': [b.id, a.id], 'stage': stage_pk('Contacted')},
            format='json',
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json(), {'updated': 2})

        a.refresh_from_db()
        b.refresh_from_db()
        keep.refresh_from_db()
        # input order [b, a] -> appended in that order after the existing lead
        self.assertEqual((a.stage_id, a.order), (stage_pk('Contacted'), 2))
        self.assertEqual((b.stage_id, b.order), (stage_pk('Contacted'), 1))
        self.assertEqual((keep.stage_id, keep.order), (stage_pk('Contacted'), 0))

    def test_unknown_stage_rejected(self):
        lead = make_lead(stage='New Inquiry', order=0)
        resp = self.client.post(
            BULK_MOVE_URL, {'lead_ids': [lead.id], 'stage': 999999}, format='json'
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertIn('detail', resp.json())
        lead.refresh_from_db()
        self.assertEqual(lead.stage_id, stage_pk('New Inquiry'))

    def test_malformed_payloads_rejected(self):
        lead = make_lead()
        payloads = [
            {},
            {'lead_ids': 'x', 'stage': stage_pk('Contacted')},
            {'lead_ids': [lead.id]},
            {'lead_ids': [lead.id], 'stage': 'Contacted'},
            {'lead_ids': [lead.id], 'stage': 'abc'},
            {'lead_ids': ['1'], 'stage': stage_pk('Contacted')},
            {'lead_ids': [True], 'stage': stage_pk('Contacted')},
        ]
        for payload in payloads:
            resp = self.client.post(BULK_MOVE_URL, payload, format='json')
            self.assertEqual(resp.status_code, 400, f'{payload}: {resp.content}')
            self.assertIn('detail', resp.json())
        lead.refresh_from_db()
        self.assertEqual(lead.stage_id, stage('New Inquiry').pk)

    def test_unknown_and_duplicate_lead_ids(self):
        a = make_lead(stage='New Inquiry', order=0)
        resp = self.client.post(
            BULK_MOVE_URL,
            {'lead_ids': [a.id, a.id, 999999], 'stage': stage_pk('Won')},
            format='json',
        )
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json(), {'updated': 1})
        a.refresh_from_db()
        self.assertEqual((a.stage_id, a.order), (stage_pk('Won'), 0))
