#!/usr/bin/env bash
# ============================================================
#  Razavi Ideation — بازگردانی پشتیبان
#  اجرا:  bash deploy/scripts/restore.sh <مسیر پوشه پشتیبان>
#  مثال:  bash deploy/scripts/restore.sh deploy/backups/razavi_20261208_101500
#  ⚠️ دیتابیس فعلی با پشتیبان جایگزین می‌شود — قبل از اجرا یک backup تازه بگیرید.
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/../.."

SRC="${1:?مسیر پوشه پشتیبان را بدهید — مثال: deploy/backups/razavi_20261208_101500}"
[ -f "$SRC/db.sql.gz" ] || { echo "❌ $SRC/db.sql.gz یافت نشد"; exit 1; }

set -a; . ./.env 2>/dev/null || true; set +a

read -r -p "⚠️  دیتابیس «${POSTGRES_DB:-razavi_ideation}» با پشتیبان $(basename "$SRC") جایگزین می‌شود. ادامه؟ (yes/no) " ANS
[ "$ANS" = "yes" ] || { echo "لغو شد"; exit 0; }

echo "🗄️ ۱) بازگردانی دیتابیس"
gunzip -c "$SRC/db.sql.gz" | docker exec -i razavi-db \
  psql -U "${POSTGRES_USER:-razavi}" -d "${POSTGRES_DB:-razavi_ideation}" -q

echo "🗂️ ۲) بازگردانی رسانه‌ها (در صورت وجود)"
if [ -f "$SRC/media.tar.gz" ]; then
  docker run --rm --name razavi-restore-media \
    -v razavi_media:/data -v "$(pwd)/$SRC":/backup:ro alpine \
    sh -c "rm -rf /data/* && tar xzf /backup/media.tar.gz -C /data"
else
  echo "   ↳ media.tar.gz نبود — رسانه‌ها دست‌نخورده ماندند."
fi

echo "🔄 ۳) راه‌اندازی مجدد وب (فقط کانتینر razavi-web)"
docker restart razavi-web
sleep 5
curl -sf "http://127.0.0.1:${APP_EXPOSE_PORT:-8307}/api/v1/web/home/" >/dev/null \
  && echo "✅ بازگردانی موفق — سایت سالم است." \
  || echo "⚠️  health check ناموفق — لاگ را ببینید: docker logs --tail 50 razavi-web"
