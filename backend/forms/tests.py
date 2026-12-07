"""تست‌های فرم‌ها: سه نوع ثبت‌نام، اعتبارسنجی، شماره پیگیری، وضعیت، خروجی"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.models import User
from forms.models import FormDefinition, FormSubmission


def valid_national_id(base9):
    total = sum(int(base9[i]) * (10 - i) for i in range(9)) % 11
    check = total if total < 2 else 11 - total
    return base9 + str(check)


class RegistrationFormTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        FormDefinition.objects.create(code='individual', name='فردی', form_type='individual')
        FormDefinition.objects.create(code='group', name='گروهی', form_type='group')
        FormDefinition.objects.create(code='legal', name='حقوقی', form_type='legal')

        self.individual = {
            'first_name': 'سارا', 'last_name': 'محمدی', 'national_id': valid_national_id('001234567'),
            'phone': '09121234567', 'email': 'sara@example.com', 'education': 'master',
            'city': 'تهران', 'terms_accepted': True,
        }

    def test_individual_registration_success(self):
        resp = self.client.post('/api/v1/public/forms/register/individual/',
                                self.individual, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertIn('tracking_code', resp.data)
        submission = FormSubmission.objects.get(tracking_code=resp.data['tracking_code'])
        self.assertEqual(submission.data['first_name'], 'سارا')
        self.assertEqual(submission.status, 'new')

    def test_invalid_national_id_rejected(self):
        bad = dict(self.individual, national_id=valid_national_id('001234567')[:9] + 'X' if False
                   else self.individual['national_id'][:9] + str((int(self.individual['national_id'][9]) + 3) % 10))
        resp = self.client.post('/api/v1/public/forms/register/individual/', bad, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_bad_mobile_rejected(self):
        bad = dict(self.individual, phone='09123')
        resp = self.client.post('/api/v1/public/forms/register/individual/', bad, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_terms_must_be_accepted(self):
        bad = dict(self.individual, terms_accepted=False)
        resp = self.client.post('/api/v1/public/forms/register/individual/', bad, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_group_registration_with_leader_and_members(self):
        data = {
            'team_name': 'تیم الفبا', 'city': 'اصفهان',
            'leader': {'first_name': 'علی', 'last_name': 'کریمی',
                       'national_id': valid_national_id('456789012'),
                       'phone': '09351234567', 'education': 'bachelor'},
            'members': [{'first_name': 'رضا', 'last_name': 'احمدی',
                         'national_id': valid_national_id('789012345'),
                         'phone': '09131234567', 'education': 'master'}],
            'contact_email': 't@example.com', 'contact_phone': '09121112233',
            'terms_accepted': True,
        }
        resp = self.client.post('/api/v1/public/forms/register/group/', data, format='json')
        self.assertEqual(resp.status_code, 201)

    def test_group_rejects_duplicate_national_ids(self):
        nid = valid_national_id('456789012')
        data = {
            'team_name': 'تیم تکراری', 'city': 'اصفهان',
            'leader': {'first_name': 'علی', 'last_name': 'کریمی', 'national_id': nid,
                       'phone': '09351234567', 'education': 'bachelor'},
            'members': [{'first_name': 'رضا', 'last_name': 'احمدی', 'national_id': nid,
                         'phone': '09131234567', 'education': 'master'}],
            'contact_email': 't@example.com', 'contact_phone': '09121112233',
            'terms_accepted': True,
        }
        resp = self.client.post('/api/v1/public/forms/register/group/', data, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_group_rejects_empty_members(self):
        data = {
            'team_name': 'تیم خالی', 'city': 'اصفهان',
            'leader': {'first_name': 'علی', 'last_name': 'کریمی',
                       'national_id': valid_national_id('456789012'),
                       'phone': '09351234567', 'education': 'bachelor'},
            'members': [],
            'contact_email': 't@example.com', 'contact_phone': '09121112233',
            'terms_accepted': True,
        }
        resp = self.client.post('/api/v1/public/forms/register/group/', data, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_legal_registration(self):
        data = {
            'company_name': 'دفتر پارس', 'registration_number': '123456',
            'economic_code': '411234567890',
            'representative_name': 'مریم رضایی',
            'representative_national_id': valid_national_id('123456789'),
            'company_phone': '09121111111', 'company_email': 'office@parsarch.ir',
            'company_address': 'شیراز، زند', 'terms_accepted': True,
        }
        resp = self.client.post('/api/v1/public/forms/register/legal/', data, format='json')
        self.assertEqual(resp.status_code, 201)

    def test_tracking_endpoint(self):
        resp = self.client.post('/api/v1/public/forms/register/individual/',
                                self.individual, format='json')
        code = resp.data['tracking_code']
        resp = self.client.get(f'/api/v1/public/forms/track/{code}/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['status'], 'new')
        self.assertEqual(resp.data['form_type'], 'ثبت‌نام فردی')

    def test_admin_status_change_and_export(self):
        resp = self.client.post('/api/v1/public/forms/register/individual/',
                                self.individual, format='json')
        code = resp.data['tracking_code']
        admin = User.objects.create_superuser('admin', password='AdminPass!123')
        token = TokenObtainPairSerializer.get_token(admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        sub = FormSubmission.objects.get(tracking_code=code)
        resp = self.client.post(f'/api/v1/forms/submissions/{sub.pk}/set-status/',
                                {'status': 'approved'}, format='json')
        self.assertEqual(resp.status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.status, 'approved')
        self.assertEqual(sub.reviewed_by, admin)
        resp = self.client.get('/api/v1/forms/submissions/export/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('شماره پیگیری', resp.content.decode('utf-8'))

    def test_editor_cannot_manage_submissions(self):
        User.objects.create_user('ed', password='EditorPass!123', role='editor', is_staff=True)
        token = TokenObtainPairSerializer.get_token(
            User.objects.get(username='ed')).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get('/api/v1/forms/submissions/')
        self.assertEqual(resp.status_code, 403)
