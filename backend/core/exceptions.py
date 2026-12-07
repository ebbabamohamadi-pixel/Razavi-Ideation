"""Exception handler یکپارچه — پاسخ خطاها با ساختار ثابت"""
from rest_framework.views import exception_handler as drf_exception_handler


def api_exception_handler(exc, context):
    """
    همه خطاهای DRF را به شکل زیر برمی‌گرداند:
    {
      "success": false,
      "message": "پیام کلی خطا بر اساس کد وضعیت",
      "errors": { ...جزئیات فیلدها... }
    }
    """
    response = drf_exception_handler(exc, context)

    if response is None:
        return None

    status_map = {
        400: 'داده‌های ارسالی نامعتبر است.',
        401: 'احراز هویت لازم است یا توکن نامعتبر است.',
        403: 'شما به این عملیات دسترسی ندارید.',
        404: 'مورد مورد نظر یافت نشد.',
        405: 'متد درخواست مجاز نیست.',
        409: 'تضاد در وضعیت موجود.',
        429: 'تعداد درخواست‌ها بیش از حد مجاز است؛ بعداً تلاش کنید.',
        500: 'خطای داخلی سرور رخ داده است.',
    }

    detail = response.data
    if isinstance(detail, dict) and 'detail' in detail and len(detail) == 1:
        message = str(detail['detail'])
        errors = {}
    else:
        message = status_map.get(response.status_code, 'خطایی رخ داده است.')
        errors = detail

    response.data = {
        'success': False,
        'message': message,
        'errors': errors,
    }
    return response
