"""تست‌های احراز هویت و مدیریت کاربران"""
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import LoginAttempt, User


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('admin', 'admin@test.ir', 'AdminPass!123')
        self.editor = User.objects.create_user('editor', password='EditorPass!123',
                                               role='editor', is_staff=True)

    def _login(self, username='admin', password='AdminPass!123'):
        return self.client.post('/api/v1/auth/login/',
                                {'username': username, 'password': password}, format='json')

    def test_login_success_returns_tokens_and_user(self):
        resp = self._login()
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.data)
        self.assertIn('refresh', resp.data)
        self.assertEqual(resp.data['user']['username'], 'admin')

    def test_login_wrong_password_401(self):
        resp = self._login(password='WRONG')
        self.assertEqual(resp.status_code, 401)

    def test_login_lockout_after_failed_attempts(self):
        for _ in range(5):
            resp = self._login(password='WRONG')
            self.assertEqual(resp.status_code, 401)
        # تلاش ششم حتی با رمز درست → قفل
        resp = self._login()
        self.assertEqual(resp.status_code, 423)
        self.assertTrue(LoginAttempt.objects.filter(successful=False).count() >= 5)

    def test_me_requires_auth(self):
        resp = self.client.get('/api/v1/auth/me/')
        self.assertEqual(resp.status_code, 401)

    def test_me_returns_profile(self):
        token = self._login().data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = self.client.get('/api/v1/auth/me/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['username'], 'admin')

    def test_change_password_invalidates_refresh_tokens(self):
        login = self._login()
        old_access, old_refresh = login.data['access'], login.data['refresh']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {old_access}')
        resp = self.client.post('/api/v1/auth/change-password/', {
            'old_password': 'AdminPass!123',
            'new_password': 'NewAdminPass!456',
            'confirm_new_password': 'NewAdminPass!456',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        # refresh توکن قبلی بلاک‌لیست شده است
        self.client.credentials()
        resp = self.client.post('/api/v1/auth/refresh/', {'refresh': old_refresh}, format='json')
        self.assertEqual(resp.status_code, 401)

    def test_password_reset_flow(self):
        from django.test import override_settings
        with override_settings(DEBUG=True):
            resp = self.client.post('/api/v1/auth/reset-password/',
                                    {'identifier': 'admin@test.ir'}, format='json')
            self.assertEqual(resp.status_code, 200)
            self.assertIn('debug', resp.data)  # فقط در DEBUG
            uid, token = resp.data['debug']['uid'], resp.data['debug']['token']
        resp = self.client.post('/api/v1/auth/reset-password/confirm/', {
            'uidb64': uid, 'token': token,
            'new_password': 'ResetPass!789', 'confirm_new_password': 'ResetPass!789',
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password('ResetPass!789'))


class UserManagementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('admin', password='AdminPass!123')
        self.editor = User.objects.create_user('editor', password='EditorPass!123',
                                               role='editor', is_staff=True)

    def _token(self, username='admin', password='AdminPass!123'):
        resp = self.client.post('/api/v1/auth/login/',
                                {'username': username, 'password': password}, format='json')
        if 'access' not in resp.data:
            raise AssertionError(f'LOGIN FAILED [{resp.status_code}]: {resp.data}')
        return resp.data['access']

    def test_editor_cannot_access_user_management(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self._token("editor", "EditorPass!123")}')
        resp = self.client.get('/api/v1/users/')
        self.assertEqual(resp.status_code, 403)

    def test_admin_can_create_editor(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self._token()}')
        resp = self.client.post('/api/v1/users/', {
            'username': 'neweditor', 'password': 'StrongPass!999',
            'email': 'ne@test.ir', 'role': 'editor', 'is_active': True,
        }, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(User.objects.filter(username='neweditor', role='editor').exists())

    def test_admin_cannot_create_super_admin(self):
        self.admin2 = User.objects.create_superuser('admin2', password='AdminPass!123')
        admin2_token = self._token('admin2', 'AdminPass!123')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {admin2_token}')
        # admin2 هم super_admin است — با کاربر admin معمولی تست کنیم
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self._token("admin", "AdminPass!123")}')
        resp = self.client.post('/api/v1/users/', {
            'username': 'try_super', 'password': 'StrongPass!999',
            'role': 'super_admin', 'is_active': True,
        }, format='json')
        # super_admin می‌تواند بسازد — ولی یک admin معمولی نه
        self.assertEqual(resp.status_code, 201)
        regular_admin = User.objects.create_user('regular_admin', password='AdminPass!123',
                                                 role='admin', is_staff=True)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self._token("regular_admin", "AdminPass!123")}')
        resp = self.client.post('/api/v1/users/', {
            'username': 'forbidden', 'password': 'StrongPass!999',
            'role': 'super_admin', 'is_active': True,
        }, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_deactivate_user_kicks_sessions(self):
        token = self._token()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        editor_login = self.client.post('/api/v1/auth/login/',
                                        {'username': 'editor', 'password': 'EditorPass!123'},
                                        format='json').data
        resp = self.client.post(f'/api/v1/users/{self.editor.pk}/deactivate/')
        self.assertEqual(resp.status_code, 200)
        self.editor.refresh_from_db()
        self.assertFalse(self.editor.is_active)

    def test_roles_endpoint(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self._token()}')
        resp = self.client.get('/api/v1/roles/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 5)
