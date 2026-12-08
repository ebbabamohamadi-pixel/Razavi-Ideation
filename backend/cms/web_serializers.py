"""
سریالایزرهای عمومی (Public) CMS — خروجی دقیقاً مطابق ساختار فعلی فرانت‌اند
تا مهاجرت فرانت‌اند از localStorage به API بدون تغییر رندر انجام شود.
شکل سکشن‌ها در فرانت‌اند فعلی:
  {id: 'why-minab', title: 'میناب؛ چرا؟', type: 'text-blocks', active: true, order: 1,
   blocks: [{title, text}]} | {heading, items: [{title, text}]} | {items: [{date, desc}]}
"""
from cms.models import Page, Section, SectionItem


def _media_url(request, media):
    if media and media.file:
        try:
            return request.build_absolute_uri(media.file.url) if request else media.file.url
        except (ValueError, AttributeError):
            return None
    return None


def _section_items(section):
    """آیتم‌های فعال سکشن به ترتیب"""
    return list(section.items.filter(is_active=True).order_by('sort_order'))


def section_payload(section, request=None):
    """خروجی یک سکشن مطابق ساختار فرانت‌اند"""
    payload = {
        'id': section.slug,
        'pk': section.pk,
        'title': section.title,
        'type': section.section_type,
        'active': section.is_active,
        'order': section.sort_order,
        'settings': section.settings or {},
        'background_color': section.background_color or '',
        'background_image': _media_url(request, section.background_image),
        'background_video': _media_url(request, section.background_video),
    }
    items = _section_items(section)
    content = section.content or {}
    stype = section.section_type

    if stype == 'text-blocks':
        if items:
            payload['blocks'] = [{'title': i.title, 'text': i.body_text or i.description}
                                 for i in items]
        else:
            payload['blocks'] = content.get('blocks', [])
    elif stype == 'content-list':
        payload['heading'] = (section.settings or {}).get('heading') or content.get('heading', '')
        if items:
            payload['items'] = [{'title': i.title, 'text': i.body_text or i.description}
                                for i in items]
        else:
            payload['items'] = content.get('items', [])
    elif stype == 'timeline':
        if items:
            payload['items'] = [{'date': i.title, 'desc': i.description or (i.extra_data or {}).get('desc', '')}
                                for i in items]
        else:
            payload['items'] = content.get('items', [])
    elif stype == 'documents':
        # اسناد و نقشه‌ها — لینک مستقیم یا فایل پیوست از کتابخانه رسانه
        payload['docs'] = [
            {'id': i.pk, 'title': i.title,
             'link': i.link_url or _media_url(request, i.attachment) or ''}
            for i in items
        ] if items else content.get('docs', [])
    elif stype == 'prizes':
        payload['data'] = _module_items('awards')
    elif stype == 'jury':
        payload['data'] = _module_items('jury')
    elif stype == 'faq':
        payload['data'] = _module_items('faq')
    elif stype == 'statistics':
        payload['data'] = _module_items('statistics')
    elif stype == 'gallery':
        payload['data'] = _module_items('gallery')
    else:
        # انواع دیگر: آیتم‌های عمومی با همه فیلدها (تصویر/ویدئو/دکمه/آیکون/فایل)
        payload['items'] = [
            {
                'id': i.pk, 'title': i.title, 'subtitle': i.subtitle,
                'description': i.description, 'body': i.body_text,
                'image': _media_url(request, i.image), 'video': _media_url(request, i.video),
                'attachment': _media_url(request, i.attachment),
                'icon': i.icon, 'link_url': i.link_url, 'link_text': i.link_text,
                'extra': i.extra_data or {},
            } for i in items
        ] if items else content.get('items', [])
    return payload


def _module_items(module):
    """محتوای ماژول‌های مستقل (جوایز/داوران/FAQ/آمار/گالری) به شکل فرانت‌اند"""
    from content.services import module_items_for_frontend
    return module_items_for_frontend(module)


def page_payload(page, request=None, include_draft=False):
    """خروجی کامل صفحه با سکشن‌های مرتب‌شده"""
    sections = page.sections.filter(is_active=True).order_by('sort_order')
    if not include_draft:
        # برای پیش‌نمایش، سکشن غیرفعال هم دیده می‌شود
        pass
    return {
        'id': page.slug,
        'pk': page.pk,
        'title': page.title,
        'slug': page.slug,
        'description': page.description,
        'featured_image': _media_url(request, page.featured_image),
        'seo_title': page.seo_title or page.title,
        'seo_description': page.seo_description or page.description,
        'status': page.status,
        'sections': [section_payload(s, request) for s in sections],
    }
