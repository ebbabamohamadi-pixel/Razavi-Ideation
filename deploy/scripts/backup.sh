#!/usr/bin/env bash
# ============================================================
#  Razavi Ideation — پشتیبان‌گیری کامل (دیتابیس + رسانه‌ها)
#  اجرا:  bash deploy/scripts/backup.sh
#  خروجی: deploy/backups/razavi_YYYYmmdd_HHMMSS/  (sql.gz + media.tar.gz)
#  فقط از ولوم‌های اختصاصی razavi_* استفاده می‌کند.
# ============================================================
set -euo pipefail

cd "$(dirname "$0")/../.."
set -a; . ./.env 2>/dev/null || true; set +a

STAMP=$(date +%Y%m%d_%H%M%S)
DEST="deploy/backups/razavi_${STAMP}"
mkdir -p "$DEST"

echo "🗄️ ۱) پشتیبان دیتابیس (pg_dump داخل razavi-db)"
docker exec razavi-db pg_dump -U "${POSTGRES_USER:-razavi}" -d "${POSTGRES_DB:-razavi_ideation}" \
  | gzip > "$DEST/db.sql.gz"
echo "   ↳ $(du -h "$DEST/db.sql.gz" | cut -f1) → $DEST/db.sql.gz"

echo "🗂️ ۲) پشتیبان فایل‌های رسانه (ولوم razavi_media)"
docker run --rm --name razavi-backup-media \
  -v razavi_media:/data:ro -v "$(pwd)/$DEST":/backup alpine \
  tar czf /backup/media.tar.gz -C /data .
echo "   ↳ $(du -h "$DEST/media.tar.gz" | cut -f1) → $DEST/media.tar.gz"

echo "🧹 ۳) پاک‌سازی نسخه‌های قدیمی‌تر از ۱۴ روز (فایل‌های همین پروژه)"
find deploy/backups -maxdepth 1 -type d -name "razavi_*" -mtime +14 -exec rm -rf {} \; 2>/dev/null || true

echo "✅ پشتیبان کامل شد: $DEST"
