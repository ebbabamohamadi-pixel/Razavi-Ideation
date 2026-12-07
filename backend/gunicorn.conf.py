"""
پیکربندی Gunicorn برای Production
اجرا:
    gunicorn -c gunicorn.conf.py config.wsgi:application
"""
import os
import multiprocessing

# --- Bind ---
bind = os.environ.get('GUNICORN_BIND', '0.0.0.0:8000')

# --- Workers ---
# فرمول پیشنهادی: ۲ × CPU + ۱
workers = int(os.environ.get('GUNICORN_WORKERS', multiprocessing.cpu_count() * 2 + 1))
worker_class = 'sync'
timeout = int(os.environ.get('GUNICORN_TIMEOUT', 120))
keepalive = 5

# --- Logging ---
accesslog = '-'
errorlog = '-'
loglevel = os.environ.get('GUNICORN_LOG_LEVEL', 'info')

# --- Security ---
limit_request_line = 8190
limit_request_fields = 100
max_requests = 1000          # restart دوره‌ای برای جلوگیری از memory leak
max_requests_jitter = 100

# --- Process ---
preload_app = False
daemon = False
