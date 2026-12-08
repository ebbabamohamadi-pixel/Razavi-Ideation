# 🚀 استقرار Production — Razavi Ideation روی سرور پارس‌پک

**دامنه نهایی:** https://idea.toserazavi.ir
**سرور:** `85.208.255.148` — SSH پورت `3031` — کاربر `root` — Ubuntu + Docker + Docker Compose
**مخزن:** https://github.com/ebbabamohamadi-pixel/Razavi-Ideation (شاخه `main`، خصوصی)

این مستند دقیقاً بر اساس ساختار واقعی مخزن نوشته شده است:

```
Razavi-Ideation/
├── docker-compose.yml        ← استقرار کامل (db/redis/web + nginx اختصاصی)
├── .env.example              ← الگوی تنظیمات production
├── .dockerignore
├── frontend/index.html       ← فرانت‌اند یکپارچه (تک‌فایل)
├── backend/                  ← Django 5.2 + DRF (Dockerfile + entrypoint.sh + gunicorn)
└── deploy/
    ├── nginx/razavi.conf     ← کانفیگ nginx اختصاصی پروژه (فرانت + API + SSL)
    └── scripts/              ← setup / create_superuser / backup / restore / update
```

---

## معماری و جداسازی از سایر پروژه‌ها

| مورد | مقدار اختصاصی پروژه |
|---|---|
| نام پروژه Compose | `razavi-ideation` |
| کانتینرها | `razavi-db` · `razavi-redis` · `razavi-web` · `razavi-nginx` |
| شبکه Docker | `razavi-net` |
| Volumeها | `razavi_pgdata` · `razavi_redisdata` · `razavi_media` · `razavi_static` · `razavi_certbot_www` |
| پورت برنامه | فقط `127.0.0.1:8307` (متغیر `APP_EXPOSE_PORT`) |
| دیتابیس | PostgreSQL مستقل داخل پروژه — سایر برنامه‌ها دسترسی ندارند |

- کانتینر `web` فقط روی `127.0.0.1` منتشر می‌شود؛ از بیرون فقط از طریق reverse proxy دیده می‌شود.
- **دو سناریو برای اتصال دامنه:**
  - **سناریو A (پیش‌فرض):** سرور reverse proxy مشترک دارد (Nginx/Traefik) → فقط یک vhost جدید برای `idea.toserazavi.ir` به `127.0.0.1:8307` اضافه می‌شود؛ بدون تغییر تنظیمات سایت‌های دیگر.
  - **سناریو B:** اگر پورت‌های 80/443 آزادند و reverse proxy مشترک وجود ندارد → سرویس `nginx` همین پروژه با پروفایل `standalone` بالا می‌آید و SSL را با Let's Encrypt می‌گیرد.
- هیچ دستور prune/down سراسری استفاده نشده؛ همه عملیات با `docker compose` در پوشه پروژه و فقط روی سرویس‌های همین پروژه است.

---

## ۱) اتصال به سرور

```bash
ssh -p 3031 root@85.208.255.148
```

## ۲) نصب پیش‌نیازها (اگر Docker نصب نیست)

```bash
apt-get update && apt-get install -y ca-certificates curl git
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update && apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
docker --version && docker compose version
```

## ۳) دریافت پروژه از GitHub (احراز هویت امن — مخزن خصوصی است)

> ⚠️ توکن را هرگز داخل URL یا دستور تایپ‌شده قرار ندهید (در history می‌ماند).

۱. در GitHub: **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate**
   فقط دسترسی `Contents: Read-only` روی همین مخزن (Razavi-Ideation) بدهید؛ مدت کوتاه انتخاب کنید.
۲. توکن را به‌صورت امن در credential helper ذخیره کنید — git یک‌بار prompt می‌کند:
**Username:** نام کاربری GitHub شما
**Password:** توکن (نه رمز عبور حساب). پس از آن برای همیشه ذخیره می‌شود:

```bash
git config --global credential.helper 'store --file=/root/.git-credentials-razavi'
mkdir -p /opt && cd /opt
git clone https://github.com/ebbabamohamadi-pixel/Razavi-Ideation.git
cd Razavi-Ideation
```

> اگر credential store را نمی‌خواهید، جایگزین امن‌تر: Deploy Key — کلید ED25519 بسازید، public key را در Deploy keys مخزن ثبت کنید و clone را با SSH انجام دهید.

## ۴) آماده‌سازی و راه‌اندازی

```bash
# آماده‌سازی: پیش‌نیازها + پورت‌ها + .env امن (رمزها خودکار تولید می‌شوند)
bash deploy/scripts/setup.sh

# ساخت و اجرا (db + redis + web)
docker compose up -d --build

# اجرای مایگریشن‌ها و seed به‌صورت صریح (entrypoint هم خودش اجرا می‌کند؛ idempotent است)
docker exec razavi-web python manage.py migrate --noinput
docker exec razavi-web python manage.py collectstatic --noinput
docker exec razavi-web python manage.py seed_initial_data

# کاربر مدیر (رمز از .env — setup.sh چاپ کرده؛ بدون درج در history)
bash deploy/scripts/create_superuser.sh
```

## ۵) بررسی سلامت

```bash
docker compose ps
docker logs --tail 30 razavi-web
curl -s http://127.0.0.1:8307/api/v1/web/home/ | head -c 200; echo
curl -s -o /dev/null -w "frontend: %{http_code}\n" http://127.0.0.1:8307/
```

خروجی مورد انتظار: `UP (healthy)` برای razavi-db، JSON با `siteName`، و `frontend: 200`.

---

## ۶) اتصال دامنه و SSL

### پیش‌نیاز DNS (در پنل مدیریت دامنه انجام شود)

```text
نوع: A    نام: idea    مقدار: 85.208.255.148    TTL: 3600
```

بررسی از سرور: `getent hosts idea.toserazavi.ir` باید `85.208.255.148` برگرداند.

### سناریو A — reverse proxy مشترک سرور (اگر Nginx/Traefik روی 80/443 فعال است)

۱. شناسایی: `docker ps | grep -iE 'nginx|traefik|proxy'` و `ss -tlnp | grep -E ':80 |:443 '`
۲. اگر **Nginx هاست** است، فقط یک فایل vhost جدید اضافه کنید (تغییری در فایل‌های سایتی دیگر ندهید):

```bash
cat > /etc/nginx/conf.d/idea.toserazavi.ir.conf <<'CONF'
server {
    listen 80;
    server_name idea.toserazavi.ir;
    client_max_body_size 20M;
    location / { proxy_pass http://127.0.0.1:8307;
        proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme; }
}
CONF
nginx -t && systemctl reload nginx
certbot --nginx -d idea.toserazavi.ir --non-interactive --agree-tos -m admin@toserazavi.ir
```

(certbot به‌صورت خودکار redirect HTTP→HTTPS و renewal اضافه می‌کند.)
۳. اگر **Traefik/دیگر** است، فقط یک router/label معادل برای `idea.toserazavi.ir → 127.0.0.1:8307` اضافه کنید.

### سناریو B — nginx اختصاصی پروژه (پورت‌های 80/443 آزاد)

```bash
# گواهی اولین بار (وب‌سرور nginx پروژه هنوز بالا نیامده؛ standalone روی هاست):
apt-get install -y certbot
certbot certonly --standalone -d idea.toserazavi.ir -m admin@toserazavi.ir --agree-tos --no-eff-email

# nginx پروژه با SSL:
docker compose --profile standalone up -d nginx
# تمدید خودکار (cron):
( crontab -l 2>/dev/null; echo '0 3 * * * certbot renew --pre-hook "docker stop razavi-nginx" --post-hook "docker start razavi-nginx"' ) | crontab -
```

در این حالت `razavi.conf` همین مخزن (`deploy/nginx/razavi.conf`) فرانت، API، استاتیک، رسانه و redirect HTTPS را سرو می‌کند.

---

## ۷) به‌روزرسانی‌های بعدی از GitHub

```bash
cd /opt/Razavi-Ideation
bash deploy/scripts/update.sh
```

این اسکریپت خودکار: **پشتیبان‌گیری → git pull → build → migrate → restart فقط سرویس‌های razavi-* → health check → در صورت شکست rollback به commit قبلی.**

## ۸) پشتیبان‌گیری و بازگردانی

```bash
# پشتیبان (دیتابیس + رسانه‌ها):
bash deploy/scripts/backup.sh          # → deploy/backups/razavi_<زمان>/

# بازگردانی:
bash deploy/scripts/restore.sh deploy/backups/razavi_20261208_101500

# پیشنهاد: پشتیبان‌گیری روزانه با cron
( crontab -l 2>/dev/null; echo '0 2 * * * cd /opt/Razavi-Ideation && bash deploy/scripts/backup.sh' ) | crontab -
```

## ۹) دستورات وضعیت و لاگ

```bash
docker compose ps                          # وضعیت سرویس‌ها
docker logs -f razavi-web                  # لاگ زنده Django/Gunicorn
docker logs --tail 100 razavi-nginx        # لاگ nginx (سناریو B)
docker exec razavi-db pg_isready -U razavi # سلامت دیتابیس
docker stats --no-stream razavi-web razavi-db razavi-redis
```

## ۱۰) توقف/شروع فقط این پروژه

```bash
docker compose stop       # توقف فقط سرویس‌های همین پروژه
docker compose start      # شروع مجدد
# هرگز از docker system prune / volume prune استفاده نکنید (ولوم همه پروژه‌ها را می‌زند)
```

---

## عیب‌یابی سریع

| مشکل | بررسی/راه‌حل |
|---|---|
| `POSTGRES_PASSWORD را در .env تنظیم کنید` | `bash deploy/scripts/setup.sh` را اجرا کنید |
| سایت بالا می‌آید ولی دامنه باز نمی‌شود | DNS → `getent hosts idea.toserazavi.ir`؛ سپس بخش ۶ |
| خطای 400 Host header | `DJANGO_ALLOWED_HOSTS` و `CSRF_TRUSTED_ORIGINS` باید `idea.toserazavi.ir` داشته باشند |
| خطای 502 از nginx | `docker logs razavi-web`؛ web روی 127.0.0.1:8307 up است؟ |
| ورود ادمین قفل شد | ۱۵ دقیقه صبر یا `docker exec razavi-web python manage.py shell -c "from accounts.models import LoginAttempt; LoginAttempt.objects.all().delete()"` |
| گواهی SSL صادر نشد | رکورد A درست است؟ پورت 80 باز است؟ (certbot standalone نیاز به 80 دارد) |
