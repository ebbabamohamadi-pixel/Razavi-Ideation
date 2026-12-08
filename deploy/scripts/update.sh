#!/usr/bin/env bash
# ============================================================
#  Razavi Ideation — به‌روزرسانی امن از GitHub
#  اجرا:  bash deploy/scripts/update.sh
#  جریان: backup → git pull → build → migrate → فقط سرویس‌های
#         همین پروژه restart → health check → در صورت شکست rollback
#  فقط کانتینرهای razavi-* را دست می‌زند و به هیچ پروژه دیگری سرک نمی‌کشد.
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/../.."

echo "🔒 ۱) پشتیبان‌گیری قبل از هر تغییر"
bash deploy/scripts/backup.sh

echo "⬇️  ۲) دریافت تغییرات GitHub"
OLD_COMMIT=$(git rev-parse --short HEAD)
git pull --ff-only origin main || { echo "❌ pull ناموفق (تغییرات لوکال یا تعارض) — دستی بررسی کنید"; exit 1; }
NEW_COMMIT=$(git rev-parse --short HEAD)
if [ "$OLD_COMMIT" = "$NEW_COMMIT" ]; then
  echo "ℹ️  نسخه فعلی از قبل به‌روز است (${OLD_COMMIT}) — ادامه برای rebuild"
fi

echo "🔨 ۳) ساخت image جدید (بدون توقف سرویس)"
docker compose build web

echo "🏃 ۴) راه‌اندازی سرویس‌های همین پروژه (razavi-* فقط)"
docker compose up -d db redis web

echo "⏳ ۵) انتظار برای سلامت دیتابیس و اجرای مایگریشن (entrypoint کانتینر)"
for i in $(seq 1 30); do
  curl -sf "http://127.0.0.1:${APP_EXPOSE_PORT:-8307}/api/v1/" >/dev/null && break
  sleep 3
done

echo "❤️  ۶) بررسی سلامت"
if curl -sf "http://127.0.0.1:${APP_EXPOSE_PORT:-8307}/api/v1/web/home/" | head -c 200 | grep -q siteName; then
  echo "✅ به‌روزرسانی موفق: ${OLD_COMMIT} → ${NEW_COMMIT}"
  docker image prune -f --filter "label=com.docker.compose.project=razavi-ideation" 2>/dev/null || true
else
  echo "❌ health check ناموفق — شروع rollback به ${OLD_COMMIT}"
  git reset --hard "$OLD_COMMIT"
  docker compose build web
  docker compose up -d web
  sleep 8
  curl -sf "http://127.0.0.1:${APP_EXPOSE_PORT:-8307}/api/v1/web/home/" >/dev/null \
    && echo "↩️  به ${OLD_COMMIT} برگشت — پایدار است (تغییرات GitHub را قبل از تلاش بعدی بررسی کنید)" \
    || echo "🚨 rollback هم مشکل دارد — پشتیبان را بازگردانی کنید: bash deploy/scripts/restore.sh <آخرین پشتیبان>"
  exit 1
fi
