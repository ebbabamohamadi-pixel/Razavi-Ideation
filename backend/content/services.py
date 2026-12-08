"""سرویس‌های محتوا — خروجی ماژول‌ها به شکل دقیق فرانت‌اند"""
from core.utils import build_absolute_file_url


def module_items_for_frontend(module):
    """
    لیست آیتم‌های فعال هر ماژول — دقیقاً در فرمت فرانت‌اند فعلی:
    prizes: {id, rank, amount, special, active, order}
    jury:   {id, name, role, bio, active, order}
    faq:    {id, question, answer, active, order}
    stats:  {id, value, label, status, active, order}
    gallery:{id, title, image, caption, order}
    """
    request = None
    try:
        from rest_framework.request import Request  # noqa
    except Exception:
        pass

    if module == 'awards':
        return [{
            'id': a.pk, 'rank': a.rank_title, 'amount': a.amount_text,
            'special': a.special, 'active': a.is_active, 'order': a.sort_order,
        } for a in Award.objects.filter(is_active=True, status='published').order_by('sort_order')]

    if module == 'jury':
        return [{
            'id': j.pk, 'name': j.full_name, 'role': j.role_title,
            'specialty': j.specialty, 'bio': j.bio,
            'photo': _photo_url(j.photo),
            'active': j.is_active, 'order': j.sort_order,
        } for j in JuryMember.objects.filter(is_active=True, status='published').order_by('sort_order')]

    if module == 'faq':
        return [{
            'id': f.pk, 'question': f.question, 'answer': f.answer,
            'active': f.is_active, 'order': f.sort_order,
        } for f in FAQItem.objects.filter(is_active=True, status='published').order_by('sort_order')]

    if module == 'statistics':
        return [{
            'id': s.pk, 'value': s.value, 'label': s.label, 'status': s.status_text or None,
            'active': s.is_active, 'order': s.sort_order,
        } for s in Statistic.objects.filter(is_active=True, status='published').order_by('sort_order')]

    if module == 'gallery':
        return [{
            'id': g.pk, 'title': g.title, 'image': _photo_url(g.image),
            'alt': g.alt_text, 'caption': g.caption, 'album': g.album,
            'active': g.is_active, 'order': g.sort_order,
        } for g in GalleryImage.objects.filter(is_active=True, status='published').order_by('sort_order')]

    if module == 'guides':
        return [{
            'id': g.pk, 'title': g.title, 'description': g.description,
            'file': _photo_url(g.file), 'version': g.version,
            'active': g.is_active, 'order': g.sort_order,
        } for g in GuideFile.objects.filter(is_active=True, status='published').order_by('sort_order')]

    return []


def _photo_url(media):
    return build_absolute_file_url(None, media.file) if media else None


from content.models import (Award, FAQItem, GalleryImage, GuideFile,  # noqa: E402
                            JuryMember, Statistic)
