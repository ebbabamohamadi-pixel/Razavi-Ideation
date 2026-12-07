"""تست‌های اسلایدشو، منو و ماژول‌های محتوایی"""
from django.test import TestCase
from rest_framework.test import APIClient

from cms.models import Page
from content.models import Award, FAQItem, Statistic
from navigation.models import Menu, MenuItem
from sliders.models import SliderGroup, Slide


class SliderTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        group = SliderGroup.objects.create(code='hero', name='هیرو')
        self.b1 = Slide.objects.create(
            group=group, badge='ب۱', title='اسلاید ۱',
            button1_text='ثبت‌نام', button1_link='#register', button1_style='primary',
            sort_order=1)
        self.b2 = Slide.objects.create(
            group=group, badge='ب۲', title='اسلاید ۲',
            button1_text='جوایز', button1_link='#prizes', button1_style='outline',
            sort_order=2)

    def test_public_slider_frontend_shape(self):
        resp = self.client.get('/api/v1/web/slider/hero/')
        self.assertEqual(resp.status_code, 200)
        slides = resp.data['slides']
        self.assertEqual(len(slides), 2)
        self.assertEqual(slides[0]['buttons'][0]['type'], 'primary')
        self.assertIn('badge', slides[0])

    def test_inactive_slide_hidden(self):
        self.b2.is_active = False
        self.b2.save()
        resp = self.client.get('/api/v1/web/slider/hero/')
        self.assertEqual(len(resp.data['slides']), 1)


class NavigationTests(TestCase):
    def setUp(self):
        menu = Menu.objects.create(code='main', name='اصلی')
        self.parent = MenuItem.objects.create(menu=menu, title='خانه', anchor='hero', icon='🏠', sort_order=1)
        MenuItem.objects.create(menu=menu, title='جوایز', anchor='prizes', icon='🏆', sort_order=2)
        MenuItem.objects.create(menu=menu, title='زیرمنو', anchor='sub', parent=self.parent, sort_order=1)

    def test_menu_tree_frontend_shape(self):
        resp = self.client.get('/api/v1/web/navigation/main/')
        self.assertEqual(resp.status_code, 200)
        items = resp.data['items']
        self.assertEqual(items[0]['id'], 'hero')
        self.assertEqual(items[0]['icon'], '🏠')
        self.assertEqual(items[0]['children'][0]['id'], 'sub')


class ContentModuleTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        from accounts.models import User
        from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
        admin = User.objects.create_superuser('admin', password='AdminPass!123')
        token = TokenObtainPairSerializer.get_token(admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.published = Award.objects.create(rank_title='رتبه نخست', amount_text='۱۲ میلیارد ریال',
                                              sort_order=1, status='published')
        self.draft = Award.objects.create(rank_title='پیش‌نویس', amount_text='۰',
                                          sort_order=2, status='draft')
        Statistic.objects.create(value='۲۴.۵', label='مجموع جوایز', sort_order=1, status='published')

    def test_public_awards_only_published(self):
        resp = self.client.get('/api/v1/web/awards/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['count'], 1)
        self.assertEqual(resp.data['results'][0]['rank_title'], 'رتبه نخست')

    def test_section_payload_injects_module_data(self):
        page = Page.objects.create(title='صفحه', slug='p1', status='published')
        from cms.models import Section
        Section.objects.create(page=page, title='جوایز', slug='prizes',
                               section_type='prizes', sort_order=1)
        resp = self.client.get('/api/v1/web/pages/p1/')
        data = resp.data['sections'][0]['data']
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['rank'], 'رتبه نخست')

    def test_faq_reorder(self):
        f2 = FAQItem.objects.create(question='پ۲', answer='ج۲', sort_order=2, status='published')
        f1 = FAQItem.objects.create(question='پ۱', answer='ج۱', sort_order=1, status='published')
        resp = self.client.post('/api/v1/content/faq/reorder/',
                                {'ordered_ids': [f2.pk, f1.pk]}, format='json')
        self.assertEqual(resp.status_code, 200)
        f1.refresh_from_db()
        self.assertEqual(f1.sort_order, 2)

    def test_statistics_public_endpoint(self):
        resp = self.client.get('/api/v1/web/statistics/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['results'][0]['value'], '۲۴.۵')
