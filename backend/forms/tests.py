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


class PublicFormFileUploadTests(TestCase):
    """آپلود عمومی پیوست فرم — امنیت، نوع مجاز و غیرعمومی بودن فایل"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/v1/public/forms/upload-file/'

    def _png(self):
        import struct
        import zlib
        rows = b''.join(b'\x00' + bytes((8, 127, 120)) * 60 for _ in range(40))

        def chunk(tag, data):
            c = struct.pack('>I', len(data)) + tag + data
            return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

        ihdr = struct.pack('>IIBBBBB', 60, 40, 8, 2, 0, 0, 0)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
                + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))

    def test_upload_document_returns_media_id(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_library.models import MediaFile
        png = self._png()
        resp = self.client.post(self.url,
                                {'file': SimpleUploadedFile('resume.png', png,
                                                            content_type='image/png')},
                                format='multipart')
        self.assertEqual(resp.status_code, 201)
        self.assertIn('media_id', resp.data)
        media = MediaFile.objects.get(pk=resp.data['media_id'])
        self.assertFalse(media.is_public)
        self.assertEqual(media.category.slug, 'form-attachments')

    def test_executable_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        resp = self.client.post(self.url,
                                {'file': SimpleUploadedFile('virus.exe', b'MZ\x90\x00' + b'\x00' * 300,
                                                            content_type='application/x-msdownload')},
                                format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_empty_upload_rejected(self):
        resp = self.client.post(self.url, {}, format='multipart')
        self.assertEqual(resp.status_code, 400)


class ExportSiteDataTests(TestCase):
    """خروجی کامل داده‌های سایت — کلیدهای فرانت‌اند و سطح دسترسی"""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('admin', password='AdminPass!123')

    def _auth(self):
        token = TokenObtainPairSerializer.get_token(self.admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_export_requires_authentication(self):
        resp = self.client.get('/api/v1/export/site/')
        self.assertEqual(resp.status_code, 401)

    def test_export_contains_frontend_keys(self):
        from content.models import Award, FAQItem, Statistic
        Award.objects.create(rank_title='رتبه نخست', amount_text='۱۲ میلیارد ریال')
        FAQItem.objects.create(question='سؤال؟', answer='پاسخ.')
        Statistic.objects.create(value='۲۴.۵', label='مجموع جوایز')
        self._auth()
        resp = self.client.get('/api/v1/export/site/')
        self.assertEqual(resp.status_code, 200)
        for key in ('settings', 'slides', 'sections', 'stats', 'prizes', 'jury',
                    'faq', 'menus', 'pages'):
            self.assertIn(key, resp.data)
        self.assertEqual(len(resp.data['prizes']), 1)
        self.assertEqual(len(resp.data['faq']), 1)
