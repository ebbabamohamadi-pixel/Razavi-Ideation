"""تست E2E یکپارچگی فرانت‌اند ↔ بک‌اند — نقاط اتصال واقعی که فرانت‌اند استفاده می‌کند"""
import json
import struct
import urllib.error
import urllib.request
import zlib

BASE = 'http://127.0.0.1:8070'
FRONTEND = '/home/z/my-project/Razavi-Ideation/frontend/index.html'
API = BASE + '/api/v1'
PASSED = FAILED = 0


def req(method, path, data=None, token=None, raw=None, headers=None, base=API):
    url = path if path.startswith('http') else base + path
    hdrs = dict(headers or {})
    body = raw
    if data is not None:
        body = json.dumps(data).encode()
        hdrs.setdefault('Content-Type', 'application/json')
    if token:
        hdrs['Authorization'] = 'Bearer ' + token
    r = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def jget(method, path, data=None, token=None, raw=None, headers=None, base=API):
    s, b = req(method, path, data, token, raw, headers, base)
    try:
        return s, json.loads(b)
    except Exception:
        return s, b


def check(label, cond, extra=''):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f'  ✅ {label}' + (f'   ↳ {extra}' if extra else ''))
    else:
        FAILED += 1
        print(f'  ❌ {label} ' + extra)


# ---------- ۱) سرو فرانت‌اند ----------
s, b = req('GET', '/', base=BASE)
html = b.decode('utf-8', 'replace')
check('GET / صفحه فرانت‌اند', s == 200)
check('فرانت‌اند: لایه API', 'async function api(' in html)
check('فرانت‌اند: بخش ثبت‌نام', 'id="register"' in html)
check('فرانت‌اند: بدون رمز ثابت', 'admin123' not in html)
check('فرانت‌اند: بدون localStorage', 'localStorage.getItem' not in html)

# ---------- ۲) bundle صفحه اصلی ----------
s, b = jget('GET', '/web/home/')
keys = ['settings', 'slides', 'sections', 'stats', 'prizes', 'jury', 'faq', 'menu']
check('web/home: همه کلیدهای فرانت‌اند', s == 200 and all(k in b for k in keys),
      ', '.join(k for k in keys if k in b))
check('web/home: ۳ اسلاید', len(b.get('slides', [])) == 3, str(len(b.get('slides', []))))
check('web/home: دکمه اسلاید', bool(b['slides'][0].get('buttons')))
check('web/home: سکشن prizes/faq/jury با data',
      all(any(sec.get('id') == t and sec.get('data') for sec in b['sections']) for t in ('prizes', 'jury', 'faq')))
check('web/home: منو ۱۰ آیتم', len(b.get('menu', [])) == 10, str(len(b.get('menu', []))))
check('web/home: تنظیمات siteName', bool(b['settings'].get('siteName')))


# ---------- چک‌های نسخه ۱۴۰۵/۱۲ (طراحی جدید) ----------
s, b = jget('GET', '/web/home/')
doc_sec = next((x for x in b.get('sections', []) if x.get('type') == 'documents'), None)
check('web/home: سکشن اسناد با ۶ سند', bool(doc_sec) and len(doc_sec.get('docs', [])) == 6,
      str(len(doc_sec.get('docs', [])) if doc_sec else 0))
check('web/home: ۹ سکشن مرجع', len(b.get('sections', [])) == 9, str(len(b.get('sections', []))))
check('web/home: داوران با تخصص (specialty)', all(j.get('specialty') for j in b.get('jury', [])))
check('web/home: ۹ داور', len(b.get('jury', [])) == 9, str(len(b.get('jury', []))))
check('web/home: ۱۳ پرسش متداول', len(b.get('faq', [])) == 13, str(len(b.get('faq', []))))
check('فرانت‌اند: رندرر اسناد', "s.type === 'documents'" in open(FRONTEND, encoding='utf-8').read())
check('فرانت‌اند: کارت تصویری داوران', 'jury-image-wrapper' in open(FRONTEND, encoding='utf-8').read())
check('فرانت‌اند: نوار آمار بازگردانده‌شده', 'id="statsGrid"' in open(FRONTEND, encoding='utf-8').read())
check('فرانت‌اند: پنل ۱۲ صفحه‌ای', open(FRONTEND, encoding='utf-8').read().count('admin-menu-item') >= 12)

# ---------- ۳) ورود ----------
s, d = jget('POST', '/auth/login/', {'username': 'admin', 'password': 'admin123'})
check('ورود JWT', s == 200 and 'access' in d)
TOKEN = d['access']
check('پروفایل کاربر', bool(d.get('user', {}).get('full_name')))

# ---------- ۴) داشبورد و خروجی ----------
s, d = jget('GET', '/dashboard/', token=TOKEN)
check('داشبورد', s == 200 and 'sections' in d and 'recent_activity' in d,
      f"sections.active={d.get('sections', {}).get('active')}")
s, d = jget('GET', '/export/site/', token=TOKEN)
check('خروجی کامل سایت', s == 200 and all(k in d for k in ('settings', 'slides', 'sections', 'stats', 'prizes', 'jury', 'faq', 'menus')))
s, d = jget('GET', '/export/site/')
check('خروجی بدون احراز هویت → 401', s == 401)

# ---------- ۵) CRUD ماژول محتوا: آمار ----------
s, d = jget('POST', '/content/statistics/',
            {'value': '۹۹', 'label': 'آمار تستی', 'status': 'published', 'is_active': True,
             'sort_order': 99}, token=TOKEN)
check('ایجاد آمار', s == 201, str(d.get('id')))
stat_id = d.get('id')
s, d = jget('GET', '/web/home/')
check('آمار جدید در سایت عمومی', any(x.get('id') == stat_id for x in d['stats']))
s, d = jget('POST', f'/content/statistics/{stat_id}/toggle/', token=TOKEN)
check('toggle آمار', s == 200 and d.get('is_active') is False)
s, d = jget('GET', '/web/home/')
check('آمار غیرفعال از سایت حذف شد', not any(x.get('id') == stat_id for x in d['stats']))
s, d = jget('POST', '/content/statistics/reorder/', {'ordered_ids': [stat_id, 1, 2]}, token=TOKEN)
check('reorder آمار', s == 200)
s, _ = req('DELETE', f'/content/statistics/{stat_id}/', token=TOKEN)
check('حذف آمار', s in (200, 204))

# ---------- ۶) اسلاید: ایجاد و حذف ----------
s, groups = jget('GET', '/sliders/groups/?code=hero', token=TOKEN)
gid = results = groups['results'][0]['id'] if isinstance(groups, dict) else groups[0]['id']
s, d = jget('POST', '/sliders/slides/', {
    'group': gid, 'badge': 'تست', 'title': 'اسلاید تست', 'subtitle': 'تست',
    'external_image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800',
    'button1_text': 'ثبت‌نام', 'button1_link': '#register', 'button1_style': 'primary',
    'is_active': True, 'sort_order': 9}, token=TOKEN)
check('ایجاد اسلاید', s == 201, str(d.get('id')))
slide_id = d.get('id')
s, d = jget('GET', '/web/home/')
check('اسلاید جدید در سایت', any(x.get('id') == slide_id for x in d['slides']))
s, _ = req('DELETE', f'/sliders/slides/{slide_id}/', token=TOKEN)
check('حذف اسلاید', s in (200, 204))

# ---------- ۷) آپلود عمومی پیوست + ثبت‌نام با رزومه ----------
def make_png():
    rows = b''.join(b'\x00' + bytes((8, 127, 120)) * 60 for _ in range(40))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', 60, 40, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


png = make_png()
boundary = '----E2EBoundary'
part = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="resume.png"\r\n'
        f'Content-Type: image/png\r\n\r\n').encode() + png + f'\r\n--{boundary}--\r\n'.encode()
s, d = jget('POST', '/public/forms/upload-file/', raw=part,
            headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
check('آپلود عمومی پیوست', s == 201 and 'media_id' in d, str(d.get('media_id')))
media_id = d.get('media_id')

nid = '0012345678'  # برای تست خطا اعتبار کد ملی بررسی می‌شود؛ مقدار معتبر در smoke
# ساخت کد ملی معتبر
base9 = '001234567'
t = sum(int(base9[i]) * (10 - i) for i in range(9)) % 11
nid = base9 + str(t if t < 2 else 11 - t)

reg = {'first_name': 'کاربر', 'last_name': 'تستی', 'national_id': nid,
       'phone': '09121112233', 'email': 'e2e@example.com', 'education': 'master',
       'city': 'میناب', 'terms_accepted': True}
if media_id:
    reg['resume_media'] = media_id
s, d = jget('POST', '/public/forms/register/individual/', reg)
check('ثبت‌نام فردی با رزومه', s == 201 and 'tracking_code' in d, d.get('tracking_code', ''))
code = d.get('tracking_code')
s, d = jget('GET', f'/public/forms/track/{code}/')
check('پیگیری درخواست', s == 200 and d.get('status') == 'new')

# ---------- ۸) منو: تغییر و بازگردانی ----------
s, menus = jget('GET', '/navigation/menus/?code=main', token=TOKEN)
mid = menus['results'][0]['id'] if isinstance(menus, dict) else menus[0]['id']
s, items = jget('GET', f'/navigation/items/?menu={mid}&page_size=100', token=TOKEN)
first = items['results'][0]
s, d = jget('PATCH', f'/navigation/items/{first["id"]}/', {'icon': '⭐'}, token=TOKEN)
check('ویرایش آیکون منو', s == 200 and d.get('icon') == '⭐')
s, d = jget('PATCH', f'/navigation/items/{first["id"]}/', {'icon': first['icon']}, token=TOKEN)
check('بازگردانی آیکون منو', s == 200)

# ---------- ۹) تنظیمات: خواندن و نوشتن ----------
s, d = jget('GET', '/settings/site/', token=TOKEN)
check('خواندن تنظیمات', s == 200 and 'site_name' in d)
orig = d['tagline']
s, d = jget('PATCH', '/settings/site/', {'tagline': orig}, token=TOKEN)
check('نوشتن تنظیمات (بدون تغییر)', s == 200)

print(f'\n========== نتیجه E2E: {PASSED} موفق / {FAILED} ناموفق ==========')
raise SystemExit(1 if FAILED else 0)
