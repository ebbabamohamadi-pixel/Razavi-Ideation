"""اسکریپت تست دود (Smoke Test) کامل API — اجرا با: python scripts/smoke_test.py"""
import io
import json
import urllib.request
import urllib.error
import zlib
import struct

BASE = 'http://127.0.0.1:8070/api/v1'
PASSED = 0
FAILED = 0


def req(method, path, data=None, token=None, raw=None, headers=None, expect=None, label=''):
    global PASSED, FAILED
    url = BASE + path if path.startswith('/') else path
    hdrs = dict(headers or {})
    body = None
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data).encode()
        hdrs.setdefault('Content-Type', 'application/json')
    if token:
        hdrs['Authorization'] = f'Bearer {token}'
    r = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            status = resp.status
            content = resp.read()
            try:
                payload = json.loads(content)
            except Exception:
                payload = None
    except urllib.error.HTTPError as e:
        status = e.code
        content = e.read()
        try:
            payload = json.loads(content)
        except Exception:
            payload = None
    ok = expect is None or status == expect
    if ok:
        PASSED += 1
        print(f'  ✅ [{status}] {label or method + " " + path}')
    else:
        FAILED += 1
        print(f'  ❌ [{status} ≠ {expect}] {label or method + " " + path} -> {str(payload)[:220]}')
    return status, payload


def make_png(width=120, height=80, color=(8, 127, 120)):
    """PNG واقعی با Pillow-free ساخت دستی"""
    rows = b''
    for y in range(height):
        rows += b'\x00' + bytes(color) * width
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def make_national_id(base9):
    """تولید کد ملی معتبر با الگوریتم چک‌سام ایران"""
    total = sum(int(base9[i]) * (10 - i) for i in range(9)) % 11
    check = total if total < 2 else 11 - total
    return base9 + str(check)


def break_national_id(base9):
    """تولید کد ملی نامعتبر (چک‌سام غلط)"""
    valid = make_national_id(base9)
    return base9 + str((int(valid[9]) + 3) % 10)


print('=== ۱) ورود و احراز هویت ===')
s, d = req('POST', '/auth/login/', {'username': 'admin', 'password': 'admin123'}, expect=200, label='ورود ادمین')
TOKEN = d['access']

print('=== ۲) نقش‌ها و دسترسی ===')
s, d = req('POST', '/auth/login/', {'username': 'editor', 'password': 'Demo1234!'}, expect=200, label='ورود ویراستار')
EDITOR_TOKEN = d['access']
req('GET', '/users/', token=EDITOR_TOKEN, expect=403, label='ویراستار → مدیریت کاربران: ممنوع (403)')
req('GET', '/users/', token=TOKEN, expect=200, label='ادمین → مدیریت کاربران: مجاز')
req('GET', '/cms/pages/', token=EDITOR_TOKEN, expect=200, label='ویراستار → صفحات: مجاز')
req('POST', '/cms/pages/', {'title': 'تست حذف'}, token=EDITOR_TOKEN, expect=201, label='ویراستار → ساخت صفحه: مجاز')

print('=== ۴) کتابخانه رسانه ===')
# پاک‌سازی فایل‌های باقی‌مانده از اجراهای قبلی
s, d = req('GET', '/media/files/?page_size=100', token=TOKEN, expect=200, label='لیست رسانه‌ها')
for f in (d.get('results') or []):
    req('DELETE', f'/media/files/{f["id"]}/?force=true', token=TOKEN, expect=200,
        label=f'پاک‌سازی رسانه قدیمی #{f["id"]}')
png = make_png()
boundary = '----bd9238f'
mp = (f'--{boundary}\r\nContent-Disposition: form-data; name="title"\r\n\r\nلوگوی مسابقه\r\n'
      f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="logo.png"\r\n'
      f'Content-Type: image/png\r\n\r\n').encode() + png + f'\r\n--{boundary}--\r\n'.encode()
s, d = req('POST', '/media/files/', raw=mp, token=TOKEN,
           headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}, expect=201,
           label='آپلود PNG واقعی')
MEDIA_ID = d['id'] if d else None
print(f'     ↳ id={MEDIA_ID}, mime={d.get("mime_type")}, size={d.get("human_size")}, thumb={"بله" if d.get("thumbnail_url") else "خیر"}')

# فایل exe جعلی با پسوند jpg
fake = b'MZ\x90\x00\x03\x00\x00\x00' + b'\x00' * 600
mp = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="fake.jpg"\r\n'
      f'Content-Type: image/jpeg\r\n\r\n').encode() + fake + f'\r\n--{boundary}--\r\n'.encode()
s, d = req('POST', '/media/files/', raw=mp, token=TOKEN,
           headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}, expect=400,
           label='رد فایل اجرایی جعلی با پسوند jpg (MIME واقعی بررسی شد)')

# آپلود اسکریپت php
mp = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="shell.php"\r\n'
      f'Content-Type: application/x-php\r\n\r\n<?php echo 1; ?>\r\n--{boundary}--\r\n').encode()
req('POST', '/media/files/', raw=mp, token=TOKEN,
    headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}, expect=400,
    label='رد فایل PHP (پسوند مسدود)')

print('=== ۵) CMS: ترتیب و تکثیر سکشن ===')
s, d = req('GET', '/cms/sections/?page=1', token=TOKEN, expect=200)
sec_ids = [x['id'] for x in d['results']]
sec_slugs = [x['slug'] for x in d['results']]
reordered = [sec_ids[1], sec_ids[0]] + sec_ids[2:]
req('POST', '/cms/sections/reorder/', {'ordered_ids': reordered}, token=TOKEN, expect=200, label='تغییر ترتیب سکشن‌ها')
s, d = req('GET', '/web/pages/home/', expect=200, label='صفحه عمومی')
assert d['sections'][0]['id'] == sec_slugs[1], 'ترتیب اعمال نشد'
PASSED += 1
print('  ✅ ترتیب جدید در خروجی عمومی اعمال شد')
s, d = req('POST', f'/cms/sections/{sec_ids[0]}/duplicate/', token=TOKEN, expect=201, label='تکثیر سکشن')
DUP_ID = d['id']
req('DELETE', f'/cms/sections/{DUP_ID}/', token=TOKEN, expect=204, label='حذف سکشن تکثیرشده')
req('POST', '/cms/sections/reorder/', {'ordered_ids': sec_ids}, token=TOKEN, expect=200, label='بازگردانی ترتیب اصلی')

print('=== ۶) فرم ثبت‌نام فردی ===')
NID_VALID = make_national_id('001234567')
NID_LEADER = make_national_id('456789012')
NID_MEMBER = make_national_id('789012345')
NID_LEGAL_REP = make_national_id('123456789')
valid_individual = {
    'first_name': 'سارا', 'last_name': 'محمدی', 'national_id': NID_VALID,
    'phone': '09121234567', 'email': 'sara@example.com', 'education': 'master',
    'field_of_study': 'معماری منظر', 'city': 'تهران',
    'portfolio_url': 'https://portfolio.example.com/sara',
    'terms_accepted': True,
}
# کد ملی نامعتبر (چک‌سام غلط)
bad = dict(valid_individual, national_id=break_national_id('001234567'))
req('POST', '/public/forms/register/individual/', bad, expect=400, label='رد کد ملی با چک‌سام غلط')
bad = dict(valid_individual, phone='09123')
req('POST', '/public/forms/register/individual/', bad, expect=400, label='رد موبایل نامعتبر')
bad = dict(valid_individual, terms_accepted=False)
req('POST', '/public/forms/register/individual/', bad, expect=400, label='رد عدم پذیرش قوانین')
s, d = req('POST', '/public/forms/register/individual/', valid_individual, expect=201, label='ثبت‌نام فردی معتبر')
TRACK = d['tracking_code']
print(f'     ↳ شماره پیگیری: {TRACK}')

s, d = req('POST', '/public/forms/register/group/', {
    'team_name': 'تیم آوانگارد', 'city': 'شیراز',
    'leader': {'first_name': 'علی', 'last_name': 'کریمی', 'national_id': NID_LEADER,
               'phone': '09351234567', 'education': 'bachelor'},
    'members': [{'first_name': 'رضا', 'last_name': 'احمدی', 'national_id': NID_MEMBER,
                 'phone': '09131234567', 'education': 'master'}],
    'contact_email': 'team@example.com', 'contact_phone': '09121234568',
    'terms_accepted': True,
}, expect=201, label='ثبت‌نام گروهی معتبر (سرگروه + ۱ عضو)')
s, d = req('POST', '/public/forms/register/group/', {
    'team_name': 'تیم ناقص', 'city': 'شیراز',
    'leader': {'first_name': 'علی', 'last_name': 'کریمی', 'national_id': NID_LEADER,
               'phone': '09351234567', 'education': 'bachelor'},
    'members': [],
    'contact_email': 'team@example.com', 'contact_phone': '09121234568',
    'terms_accepted': True,
}, expect=400, label='رد تیم بدون عضو (حداقل ۱ عضو لازم است)')
s, d = req('POST', '/public/forms/register/legal/', {
    'company_name': 'دفتر معماری پارس', 'registration_number': '123456',
    'economic_code': '411234567890', 'representative_name': 'مریم رضایی',
    'representative_national_id': NID_LEGAL_REP, 'company_phone': '09121111111',
    'company_email': 'office@parsarch.ir', 'company_address': 'شیراز، خیابان زند',
    'terms_accepted': True,
}, expect=201, label='ثبت‌نام حقوقی معتبر')

s, d = req('GET', f'/public/forms/track/{TRACK}/', expect=200, label='پیگیری با شماره پیگیری')
print(f"     ↳ وضعیت: {d['status_label']}")

print('=== ۷) مدیریت درخواست‌ها ===')
s, d = req('GET', '/forms/submissions/', token=TOKEN, expect=200, label='لیست درخواست‌ها در پنل')
print(f'     ↳ تعداد: {d["count"]}')
SUB_ID = d['results'][0]['id']
req('POST', f'/forms/submissions/{SUB_ID}/set-status/', {'status': 'approved'}, token=TOKEN,
    expect=200, label='تغییر وضعیت درخواست به تأیید شده')
req('GET', '/forms/submissions/export/', token=TOKEN, expect=200, label='خروجی CSV')
req('GET', '/forms/submissions/', token=EDITOR_TOKEN, expect=403, label='ویراستار → درخواست‌ها: ممنوع (403)')

print('=== ۸) حذف رسانه در حال استفاده ===')
# تصویر را در پروفایل ادمین استفاده می‌کنیم
req('PATCH', '/auth/me/', {'avatar': MEDIA_ID}, token=TOKEN, expect=200, label='انتخاب تصویر به‌عنوان آواتار')
req('DELETE', f'/media/files/{MEDIA_ID}/', token=TOKEN, expect=409, label='حذف فایل در حال استفاده → 409 با لیست usage')
req('DELETE', f'/media/files/{MEDIA_ID}/?force=true', token=TOKEN, expect=200, label='حذف با تأیید force=true')
s, d = req('GET', '/media/files/', token=TOKEN, expect=200)
assert d['count'] == 0, 'فایل هنوز هست؟'
PASSED += 1
print('  ✅ فایل حذف شد')

print('=== ۹) داشبورد و audit ===')
s, d = req('GET', '/dashboard/', token=TOKEN, expect=200, label='داشبورد')
print(f"     ↳ submissions: {d['submissions']['by_status']}")
s, d = req('GET', '/audit/logs/', token=TOKEN, expect=200)
print(f'     ↳ رویدادهای ثبت‌شده: {d["count"]}')

print('=== ۱۰) محدودیت تلاش ناموفق ورود (انتهای تست) ===')
for i in range(5):
    s, _ = req('POST', '/auth/login/', {'username': 'admin', 'password': 'WRONG'}, expect=401,
               label=f'ورود اشتباه #{i + 1}')
req('POST', '/auth/login/', {'username': 'admin', 'password': 'admin123'}, expect=423,
    label='حساب پس از ۵ تلاش قفل شد (HTTP 423)')

print(f'\n========== نتیجه: {PASSED} موفق / {FAILED} ناموفق ==========')
if FAILED:
    raise SystemExit(1)
