"""تست‌های کتابخانه رسانه — امنیت آپلود و حذف امن"""
import io
import struct
import zlib

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.models import User
from media_library.models import MediaFile


def make_png_bytes(width=60, height=40):
    rows = b''
    for _ in range(height):
        rows += b'\x00' + bytes((8, 127, 120)) * width

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


class MediaTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser('admin', password='AdminPass!123')
        token = TokenObtainPairSerializer.get_token(self.admin).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_upload_real_png(self):
        png = make_png_bytes()
        from django.core.files.uploadedfile import SimpleUploadedFile
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('test.png', png, content_type='image/png'),
            'title': 'تصویر تست', 'alt_text': 'توضیح جایگزین',
        }, format='multipart')
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['media_type'], 'image')
        self.assertEqual(resp.data['width'], 60)
        self.assertTrue(resp.data['thumbnail_url'])
        self.assertEqual(resp.data['file_size'], len(png))

    def test_fake_executable_rejected(self):
        """فایل اجرایی با پسوند jpg — MIME واقعی بررسی می‌شود"""
        from django.core.files.uploadedfile import SimpleUploadedFile
        fake = b'MZ\x90\x00' + b'\x00' * 500
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('virus.jpg', fake, content_type='image/jpeg'),
        }, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_php_extension_blocked(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('shell.php', b'<?php echo 1;', content_type='application/x-php'),
        }, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_svg_blocked_by_default(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('x.svg', b'<svg xmlns="http://www.w3.org/2000/svg"><script>1</script></svg>',
                                       content_type='image/svg+xml'),
        }, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_delete_in_use_file_needs_force(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('avatar.png', make_png_bytes(), content_type='image/png'),
        }, format='multipart')
        media_id = resp.data['id']
        # استفاده به‌عنوان آواتار
        self.client.patch('/api/v1/auth/me/', {'avatar': media_id}, format='json')
        # حذف بدون force → 409 با لیست usage
        resp = self.client.delete(f'/api/v1/media/files/{media_id}/')
        self.assertEqual(resp.status_code, 409)
        self.assertGreater(len(resp.data['errors']['usages']), 0)
        # با force → حذف می‌شود
        resp = self.client.delete(f'/api/v1/media/files/{media_id}/?force=true')
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(MediaFile.objects.filter(pk=media_id).exists())

    def test_editor_cannot_delete_media(self):
        """ویراستار آپلود ندارد و حذف هم ممنوع است"""
        from django.core.files.uploadedfile import SimpleUploadedFile
        User.objects.create_user('ed', password='EditorPass!123', role='editor', is_staff=True)
        editor_token = TokenObtainPairSerializer.get_token(
            User.objects.get(username='ed')).access_token
        # آپلود توسط ویراستار → 403
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {editor_token}')
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('img.png', make_png_bytes(), content_type='image/png'),
        }, format='multipart')
        self.assertEqual(resp.status_code, 403)
        # آپلود توسط ادمین → حذف توسط ویراستار → 403
        admin_token = TokenObtainPairSerializer.get_token(
            User.objects.get(username='admin')).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {admin_token}')
        resp = self.client.post('/api/v1/media/files/', {
            'file': SimpleUploadedFile('img2.png', make_png_bytes(), content_type='image/png'),
        }, format='multipart')
        media_id = resp.data['id']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {editor_token}')
        resp = self.client.delete(f'/api/v1/media/files/{media_id}/')
        self.assertEqual(resp.status_code, 403)
