#!/bin/sh
set -e

echo "⏳ اعمال مایگریشن‌ها..."
python manage.py migrate --noinput

echo "⏳ جمع‌آوری فایل‌های static..."
python manage.py collectstatic --noinput

echo "⏳ Seed داده اولیه (idempotent)..."
python manage.py seed_initial_data

echo "🚀 اجرای Gunicorn..."
exec gunicorn -c gunicorn.conf.py config.wsgi:application
