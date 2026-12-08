#!/usr/bin/env bash
# ============================================================
#  Razavi Ideation — آماده‌سازی اولیه سرور (پارس‌پک)
#  اجرا:  bash deploy/scripts/setup.sh
#  کارها: بررسی پیش‌نیازها → بررسی پورت‌ها → ساخت .env امن
#  هیچ سرویسی را stop/start نمی‌کند و به پروژه‌های دیگر دست نمی‌زند.
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/../.."   # ریشه مخزن
DOMAIN="idea.toserazavi.ir"
APP_PORT_DEFAULT=8307

echo "🔍 ۱) بررسی پیش‌نیازها"
command -v docker >/dev/null || { echo "❌ docker نصب نیست"; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "❌ Docker Compose v2 نصب نیست"; exit 1; }
echo "✅ docker: $(docker --version) | compose: $(docker compose version --short)"

echo "🔍 ۲) بررسی پورت‌های موردنیاز (بدون تغییر چیزی)"
APP_PORT="${APP_EXPOSE_PORT:-$APP_PORT_DEFAULT}"
for p in "$APP_PORT" 80 443; do
  if ss -tlnp 2>/dev/null | grep -qE "[:.]${p}[[:space:]]"; then
    echo "⚠️  پورت $p روی سرور در حال استفاده است."
    if [ "$p" = "$APP_PORT" ]; then
      echo "   ↳ پورت APP_EXPOSE_PORT را در .env به عدد دیگری تغییر دهید (مثلاً 8308)."
    else
      echo "   ↳ پورت‌های 80/443 اشغال است → از reverse proxy سرور استفاده کنید (سناریو A در DEPLOYMENT.md)؛"
      echo "     سرویس nginx پروفایل standalone را بالا نیاورید."
    fi
  else
    echo "✅ پورت $p آزاد است."
  fi
done

echo "🔐 ۳) ساخت فایل .env امن"
if [ -f .env ]; then
  echo "ℹ️  .env موجود است — دست‌نخورده ماند. (برای بازسازی: mv .env .env.bak.$(date +%s) و اجرای مجدد)"
else
  cp .env.example .env
  SECRET=$(openssl rand -hex 48)
  PG_PASS=$(openssl rand -hex 16)
  ADMIN_PASS=$(openssl rand -base64 18 | tr -d '/+=' )
  sed -i "s|DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=${SECRET}|" .env
  sed -i "s|POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${PG_PASS}|" .env
  sed -i "s|ADMIN_PASSWORD=.*|ADMIN_PASSWORD=${ADMIN_PASS}|" .env
  chmod 600 .env
  echo "✅ .env ساخته شد (مجوز 600) — مقادیر SECRET/رمز دیتابیس/رمز ادمین به‌صورت تصادفی تولید شد."
  echo "   رمز ادمین اولیه: ${ADMIN_PASS}  (آن را یادداشت کنید — پس از اولین ورود تغییر دهید)"
fi

echo "🌐 ۴) بررسی DNS دامنه ${DOMAIN}"
SERVER_IP=$(curl -s --max-time 5 https://api.ipify.org || echo "UNKNOWN")
DOMAIN_IP=$(getent hosts "${DOMAIN}" 2>/dev/null | awk '{print $1}' | head -1 || echo "")
if [ -n "${DOMAIN_IP}" ] && [ "${DOMAIN_IP}" = "${SERVER_IP}" ]; then
  echo "✅ ${DOMAIN} → ${SERVER_IP} (درست است)"
else
  echo "⚠️  DNS هنوز تنظیم نشده یا propagate نشده است."
  echo "   ↳ در پنل DNS: رکورد A برای idea.toserazavi.ir → ${SERVER_IP} (IP سرور: 85.208.255.148)"
  echo "   ↳ صدور گواهی Let's Encrypt بدون رکورد DNS درست ممکن نیست؛ پس از propagate ادامه دهید."
fi

echo
echo "🎉 آماده است. مراحل بعدی: docker compose up -d --build  (بخش نصب DEPLOYMENT.md)"
