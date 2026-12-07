# 🏛️ بک‌اند Headless CMS — مسابقه بین‌المللی طراحی منظر گلزار شهدای میناب

بک‌اند کامل و عملیاتی سایت بر پایه **Django 5.2 LTS + Django REST Framework** — همه بخش‌های سایت (اسلایدر، سکشن‌ها، منو، جوایز، داوران، FAQ، آمار، رسانه، فرم‌های ثبت‌نام و تنظیمات) از طریق پنل مدیریت و API قابل کنترل هستند.

> **سازگاری با فرانت‌اند فعلی:** خروجی API عمومی (`/api/v1/web/home/`) دقیقاً همان کلیدها و ساختارهای localStorage فعلی فرانت‌اند را دارد (`settings`, `slides`, `sections`, `stats`, `prizes`, `jury`, `faq`, `menu`) — مهاجرت فرانت‌اند به بک‌اند بدون تغییر در کد رندر انجام می‌شود (نمونه: `examples/api-adapter.js`).

---

## ۱) معماری و اپلیکیشن‌ها

| اپ | وظیفه |
|---|---|
| `accounts` | Custom User، نقش‌ها، JWT، محدودیت تلاش ورود، پروفایل، مدیریت کاربران |
| `cms` | صفحات + سکشن‌های انعطاف‌پذیر (JSONField) + آیتم‌های فرزند + ترتیب/تکثیر/جابه‌جایی |
| `media_library` | کتابخانه مرکزی رسانه با آپلود امن، Thumbnail، بررسی وابستگی، دسته‌بندی |
| `sliders` | اسلایدشو (گروه‌ها + اسلایدها با دکمه‌ها، transition، مدت نمایش) |
| `navigation` | منوها با زیرمنو، آیکون، مقصد داخلی/خارجی |
| `content` | اخبار، اطلاعیه‌ها، رویدادها، جوایز، داوران، FAQ، گالری، فایل‌های راهنما، اطلاعات تماس، آمار |
| `forms` | سه فرم ثبت‌نام (فردی/گروهی/حقوقی) + شماره پیگیری + مدیریت درخواست‌ها + تماس |
| `settings_app` | تنظیمات عمومی سایت (نام، رنگ‌ها، فوتر، CTA، سیاست آپلود) |
| `audit` | تاریخچه تغییرات و گزارش فعالیت‌ها |
| `core` | مدل‌های پایه، permissions، pagination، امنیت آپلود، ابزارها |

```
backend/
├── config/            # تنظیمات (base/development/production)، urls، api router
├── core/              # زیرساخت مشترک + seed_initial_data
├── accounts/ media_library/ cms/ sliders/ navigation/
├── content/ forms/ settings_app/ audit/
├── examples/api-adapter.js   # اتصال فرانت‌اند فعلی به API
├── docs/nginx.conf
├── Dockerfile + docker-compose.yml + gunicorn.conf.py + entrypoint.sh
└── requirements.txt + .env.example
```

## ۲) فناوری‌ها

Python 3.12 · Django 5.2 LTS · DRF 3.16 · Simple JWT · django-filter · drf-spectacular · Pillow · django-cors-headers · PostgreSQL (psycopg3) · Redis (اختیاری) · Gunicorn

## ۳) راه‌اندازی سریع (Development)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # مقادیر را تنظیم کنید

# حالت ساده (بدون PostgreSQL/Redis): SQLite و کش حافظه به‌صورت خودکار استفاده می‌شود
python manage.py migrate
python manage.py seed_initial_data            # محتوای دقیق فرانت‌اند + ادمین admin/admin123
python manage.py runserver 0.0.0.0:8070
```

با PostgreSQL و Redis فقط متغیرهای `DATABASE_URL` و `REDIS_URL` را در `.env` ست کنید — تنظیمات به‌صورت خودکار سوئیچ می‌کنند.

**دسترسی‌ها:**
- مستندات Swagger: `http://localhost:8070/api/schema/swagger-ui/`
- ورود ادمین: `POST /api/v1/auth/login/` با `{"username": "admin", "password": "admin123"}`
- کاربران نمونه (`--demo-users`): `content_manager` / `media_manager` / `editor` با رمز `Demo1234!`

## ۴) Production (Docker)

```bash
cp .env.example .env    # رمزهای قوی + DJANGO_ALLOWED_HOSTS + DJANGO_SECRET_KEY
docker compose up -d --build
# nginx روی پورت 80 → web:8000 (gunicorn)
```

بدون Docker: `gunicorn -c gunicorn.conf.py config.wsgi:application` با `DJANGO_SETTINGS_MODULE=config.settings.production` — در production استفاده از PostgreSQL **الزامی** است و nginx فایل‌های `static/` و `media/` را سرو می‌کند (نمونه: `docs/nginx.conf`).

## ۵) نقش‌ها و دسترسی‌ها (اعمال سمت سرور)

| عملیات | Super Admin | Admin | Content Manager | Media Manager | Editor |
|---|:-:|:-:|:-:|:-:|:-:|
| مدیریت کاربران | ✅ کامل | ✅ فقط نقش‌های پایین‌تر | ❌ | ❌ | ❌ |
| صفحات و سکشن‌ها | ✅ | ✅ | ✅ | فقط مشاهده | ✅ (بدون حذف) |
| اسلایدشو، منو، محتوا | ✅ | ✅ | ✅ | محدود | ✅ (بدون حذف) |
| کتابخانه رسانه | ✅ | ✅ | ✅ (بدون حذف) | ✅ کامل | فقط آپلود |
| درخواست‌های ثبت‌نام | ✅ | ✅ | ✅ (تغییر وضعیت) | ❌ | ❌ |
| تنظیمات سایت | ✅ | ✅ | فقط مشاهده | ❌ | ❌ |
| پاک‌سازی تاریخچه | ✅ | ❌ | ❌ | ❌ | ❌ |

- مجوزها هم در **API** (permission classes) و هم با **Django Groups** (ماتریس در `core/roles.py`) اعمال می‌شوند.
- هیچ کاربری با دستکاری فرانت‌اند نمی‌تواند به عملیات غیرمجاز دسترسی یابد — همه چک‌ها سمت سرور هستند.

## ۶) فهرست APIها (نسخه ۱)

### احراز هویت
| متد | مسیر | توضیح |
|---|---|---|
| POST | `/api/v1/auth/login/` | ورود (JWT) — قفل خودکار پس از ۵ تلاش ناموفق (HTTP 423) |
| POST | `/api/v1/auth/refresh/` | تمدید توکن |
| POST | `/api/v1/auth/logout/` | خروج (بلاک‌لیست refresh) |
| GET/PATCH | `/api/v1/auth/me/` | پروفایل |
| POST | `/api/v1/auth/change-password/` | تغییر رمز (خروج از همه نشست‌ها) |
| POST | `/api/v1/auth/reset-password/` (+ `/confirm/`) | بازیابی رمز با ایمیل |

### مدیریت (نیازمند توکن)
`/api/v1/users/` (+ `activate/` `deactivate/` `reset-password/`) · `/api/v1/roles/`
`/api/v1/cms/pages/` (+ `publish/` `unpublish/` `preview/` `duplicate/` `set-home/`)
`/api/v1/cms/sections/` (+ `reorder/` `duplicate/` `toggle/` `move/`) · `/api/v1/cms/sections/{id}/items/`
`/api/v1/sliders/groups/` · `/api/v1/sliders/slides/` (+ `toggle/` `duplicate/` `reorder/`)
`/api/v1/navigation/menus/` · `/api/v1/navigation/items/` (+ `toggle/` `reorder/`)
`/api/v1/media/files/` (+ upload، `replace/`، `usage/`، `download/`، `stats/`) · `/api/v1/media/categories/`
`/api/v1/content/{news|announcements|events|awards|jury|faq|gallery|guides|contact-infos|statistics}/` (+ `publish/` `toggle/` `duplicate/` `reorder/`)
`/api/v1/forms/definitions/` · `/api/v1/forms/submissions/` (+ `set-status/` `note/` `export/`) · `/api/v1/forms/contact-messages/`
`/api/v1/settings/site/` · `/api/v1/audit/logs/` (+ `stats/` `clear/`) · `/api/v1/dashboard/`

### عمومی (بدون احراز هویت)
| متد | مسیر | توضیح |
|---|---|---|
| GET | `/api/v1/web/home/` | **باندل کامل صفحه اصلی** — همان ساختار فرانت‌اند فعلی |
| GET | `/api/v1/web/pages/{slug}/` | صفحه با همه سکشن‌ها |
| GET | `/api/v1/web/slider/{code}/` · `/web/navigation/{code}/` · `/web/settings/` | اسلایدر / منو / تنظیمات |
| GET | `/api/v1/web/{news|announcements|events|awards|jury|faq|gallery|guides|contact-infos|statistics}/` | فقط منتشرشده‌ها |
| POST | `/api/v1/public/forms/register/individual/` — `group/` — `legal/` | سه فرم ثبت‌نام (پاسخ: شماره پیگیری) |
| GET | `/api/v1/public/forms/track/{tracking_code}/` | پیگیری درخواست |
| POST | `/api/v1/public/contact/` | فرم تماس |

## ۷) امنیت

- **آپلود:** تشخیص MIME واقعی با magic bytes، تقاطع پسوند/محتوا، مسدودسازی همیشگی اجرایی‌ها و SVG، محدودیت حجم قابل‌تنظیم از پنل، نام‌گذاری UUID، فایل‌های خصوصی خارج از `/media/` و فقط از طریق API
- **حذف رسانه:** بررسی وابستگی‌ها (FK + JSON) — حذف فایل در حال استفاده فقط با `?force=true`
- **احراز هویت:** JWT با rotation و بلاک‌لیست، قفل حساب پس از ۵ تلاش ناموفق (۱۵ دقیقه)، خروج از همه نشست‌ها هنگام تغییر رمز، throttling (`auth`، `form_submit`، `public_read`)
- **اعتبارسنجی فرم‌ها:** چک‌سام کد ملی ایران، موبایل ایرانی، شناسه ملی/اقتصادی، ساختار تیم (۲–۵ نفر، کد ملی یکتا)
- **Production:** HSTS، SSL redirect، cookieهای secure، secret از env، PostgreSQL اجباری

## ۸) تست‌ها

```bash
DJANGO_TESTING=true python manage.py test --parallel 1   # 43 تست — همه OK
python ../scripts/smoke_test.py                           # تست دود کامل API (42 بررسی)
```

## ۹) اتصال فرانت‌اند فعلی

راهنمای کامل در [`examples/api-adapter.js`](examples/api-adapter.js) — خلاصه:

```js
// قبل از اسکریپت اصلی:
await enableApiBackend();   // DB.get() حالا از سرور می‌خواند؛ رندر تغییر نمی‌کند
```

کلیدهای خروجی `/web/home/` عیناً همان کلیدهای localStorage هستند؛ پنل مدیریت هم می‌تواند به‌تدریج به endpointهای مدیریت متصل شود (`apiLogin`، `apiReorderSections`، `apiToggleSlide`، `apiUploadMedia` و ... در همان فایل).
