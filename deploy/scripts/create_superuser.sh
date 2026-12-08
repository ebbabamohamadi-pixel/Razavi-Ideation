#!/usr/bin/env bash
# ============================================================
#  Razavi Ideation — ساخت کاربر مدیر (Superuser) به روش امن
#  اجرا:  bash deploy/scripts/create_superuser.sh
#  - نام کاربری/ایمیل/رمز از .env خوانده می‌شود (DJANGO_SUPERUSER_*)
#  - رمز در تاریخچه شل یا آرگومان دستور نمی‌آید
#  - فقط کانتینر razavi-web همین پروژه را هدف می‌گیرد
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/../.."

if [ ! -f .env ]; then
  echo "❌ .env یافت نشد — ابتدا deploy/scripts/setup.sh را اجرا کنید."
  exit 1
fi

# خواندن متغیرها از .env (بدون echo کردن رمزها)
set -a; . ./.env; set +a
: "${ADMIN_USERNAME:?ADMIN_USERNAME در .env تنظیم نشده}"
: "${ADMIN_PASSWORD:?ADMIN_PASSWORD در .env تنظیم نشده}"

# ساخت کاربر با env vars (داخل کانتینر پروژه)
docker exec -e DJANGO_SUPERUSER_USERNAME="$ADMIN_USERNAME" \
             -e DJANGO_SUPERUSER_EMAIL="${ADMIN_EMAIL:-admin@toserazavi.ir}" \
             -e DJANGO_SUPERUSER_PASSWORD="$ADMIN_PASSWORD" \
             razavi-web python manage.py createsuperuser --noinput

echo "✅ کاربر مدیر «${ADMIN_USERNAME}» آماده است — ورود: https://idea.toserazavi.ir/#admin"
echo "   پس از اولین ورود، رمز را از پنل تغییر دهید."
