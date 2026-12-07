# ---------- Minab Memorial CMS — Backend Image ----------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production

WORKDIR /app

# وابستگی‌های سیستمی (psycopg بدون کامپایل کار می‌کند؛ libpq در پکیج binary است)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# کاربر غیر root
RUN adduser --disabled-password --gecos '' appuser \
    && mkdir -p /app/media /app/staticfiles \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# entrypoint: مایگریشن + seed + collectstatic + gunicorn
COPY --chown=appuser entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -sf http://localhost:8000/api/v1/ || exit 1

CMD ["/app/entrypoint.sh"]
