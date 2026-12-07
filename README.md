# 🏛️ Razavi Ideation — مسابقه بین‌المللی طراحی منظر گلزار شهدای میناب

نسخه کامل پروژه شامل **بک‌اند Headless CMS** (Django 5.2 LTS + DRF) و **فرانت‌اند فعلی** سایت. همه بخش‌های سایت (اسلایدر، سکشن‌ها، منو، جوایز، داوران، FAQ، آمار، کتابخانه رسانه، فرم‌های ثبت‌نام و تنظیمات) از طریق پنل مدیریت و API کنترل می‌شوند.

## 📁 ساختار مخزن

```
Razavi-Ideation/
├── frontend/
│   └── index.html        # فرانت‌اند فعلی سایت (RTL، فارسی) — با api-adapter به بک‌اند وصل می‌شود
├── backend/              # پروژه کامل Django + DRF (۱۰ اپ ماژولار)
│   ├── config/           # تنظیمات ماژولار (base / development / production) + روتر API
│   ├── accounts/         # کاربران، نقش‌ها، JWT، محدودیت تلاش ورود
│   ├── cms/              # صفحات + سکشن‌های انعطاف‌پذیر + آیتم‌ها
│   ├── media_library/    # کتابخانه رسانه با آپلود امن و thumbnail
│   ├── sliders/          # اسلایدشو
│   ├── navigation/       # منوها و زیرمنو
│   ├── content/          # اخبار، اطلاعیه، رویداد، جوایز، داوران، FAQ، گالری، راهنما، تماس، آمار
│   ├── forms/            # ثبت‌نام فردی/گروهی/حقوقی + شماره پیگیری
│   ├── settings_app/     # تنظیمات عمومی سایت
│   ├── audit/            # تاریخچه تغییرات
│   ├── core/             # زیرساخت مشترک + دستور seed_initial_data
│   ├── examples/         # api-adapter.js برای اتصال فرانت‌اند به API
│   ├── docs/nginx.conf   # پیکربندی nginx برای production
│   ├── Dockerfile + docker-compose.yml + gunicorn.conf.py + entrypoint.sh
│   └── requirements.txt + .env.example
└── scripts/
    └── smoke_test.py     # تست دود کامل API (۴۲ بررسی)
```

## 🚀 اجرای سریع

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env            # در صورت نبود PostgreSQL، خودکار SQLite استفاده می‌شود
python manage.py migrate
python manage.py seed_initial_data        # محتوای واقعی سایت + ادمین admin/admin123
python manage.py runserver 0.0.0.0:8070
```

- مستندات Swagger: `http://localhost:8070/api/schema/swagger-ui/`
- باندل کامل داده‌های عمومی سایت: `GET /api/v1/web/home/`
- فرانت‌اند: `frontend/index.html` را با هر وب‌سرور ثابت باز کنید یا `examples/api-adapter.js` را به آن اضافه کنید.

## 🐳 Production

```bash
cd backend
cp .env.example .env     # DJANGO_SECRET_KEY، رمز PostgreSQL قوی، DJANGO_ALLOWED_HOSTS
docker compose up -d --build   # nginx:80 → gunicorn + PostgreSQL 16 + Redis 7
```

## 🔐 امنیت

مجوزهای نقش‌محور (۵ نقش) سمت سرور، قفل حساب پس از ۵ تلاش ناموفق، تشخیص MIME واقعی فایل‌های آپلودی، بررسی وابستگی فایل‌ها قبل از حذف، throttling، بازیابی رمز با ایمیل. جزئیات کامل و فهرست APIها: [`backend/README.md`](backend/README.md)

## ✅ تست‌ها

```bash
cd backend && DJANGO_TESTING=true python manage.py test --parallel 1   # ۴۳ تست
python scripts/smoke_test.py                                            # تست دود API
```
