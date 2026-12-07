"""تست‌های CMS: صفحات، سکشن‌ها، ترتیب، تکثیر، خروجی عمومی"""
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.models import User
from cms.models import Page, Section, SectionItem


class CmsTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('admin', password='AdminPass!123')
        token = TokenObtainPairSerializer.get_token(self.admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.page = Page.objects.create(title='صفحه اصلی', slug='home', status='published', is_home=True)
        self.s1 = Section.objects.create(page=self.page, title='اول', slug='one',
                                         section_type='text-blocks', sort_order=1)
        self.s2 = Section.objects.create(page=self.page, title='دوم', slug='two',
                                         section_type='timeline', sort_order=2)
        SectionItem.objects.create(section=self.s1, title='بلوک یک', body_text='متن', sort_order=1)

    def test_public_page_frontend_shape(self):
        self.client.credentials()
        resp = self.client.get('/api/v1/web/pages/home/')
        self.assertEqual(resp.status_code, 200)
        data = resp.data
        # شکل دقیق فرانت‌اند
        self.assertEqual(data['id'], 'home')
        sec = data['sections'][0]
        self.assertIn('type', sec)
        self.assertEqual(sec['blocks'], [{'title': 'بلوک یک', 'text': 'متن'}])

    def test_unpublished_page_not_public_but_previewable(self):
        self.page.status = 'draft'
        self.page.save()
        self.client.credentials()
        resp = self.client.get('/api/v1/web/pages/home/')
        self.assertEqual(resp.status_code, 404)
        token = TokenObtainPairSerializer.get_token(self.admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get(f'/api/v1/cms/pages/{self.page.pk}/preview/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['pk'], self.page.pk)

    def test_reorder_sections(self):
        resp = self.client.post('/api/v1/cms/sections/reorder/',
                                {'ordered_ids': [self.s2.pk, self.s1.pk]}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.s1.refresh_from_db()
        self.s2.refresh_from_db()
        self.assertEqual(self.s2.sort_order, 1)
        self.assertEqual(self.s1.sort_order, 2)

    def test_duplicate_section_copies_items(self):
        resp = self.client.post(f'/api/v1/cms/sections/{self.s1.pk}/duplicate/')
        self.assertEqual(resp.status_code, 201)
        dup = Section.objects.get(pk=resp.data['id'])
        self.assertEqual(dup.items.count(), 1)
        self.assertFalse(dup.is_active)  # تکثیر پیش‌فرض غیرفعال است

    def test_section_slug_unique_per_page(self):
        resp = self.client.post('/api/v1/cms/sections/', {
            'page': self.page.pk, 'title': 'دوم جدید', 'slug': 'two',
            'section_type': 'custom',
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_move_section_to_other_page(self):
        page2 = Page.objects.create(title='صفحه دوم', slug='second', status='published')
        resp = self.client.post(f'/api/v1/cms/sections/{self.s1.pk}/move/',
                                {'target_page': page2.pk}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.page_id, page2.pk)
        self.assertEqual(self.s1.sort_order, 1)  # در انتها (تنها سکشن صفحه جدید)

    def test_home_bundle_has_all_frontend_keys(self):
        self.client.credentials()
        resp = self.client.get('/api/v1/web/home/')
        self.assertEqual(resp.status_code, 200)
        for key in ('settings', 'slides', 'sections', 'stats', 'prizes', 'jury', 'faq', 'menu'):
            self.assertIn(key, resp.data)
