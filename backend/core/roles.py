"""ثابت‌های نقش‌ها و ماتریس دسترسی — در سراسر پروژه استفاده می‌شود."""

SUPER_ADMIN = 'super_admin'
ADMIN = 'admin'
CONTENT_MANAGER = 'content_manager'
MEDIA_MANAGER = 'media_manager'
EDITOR = 'editor'

ROLE_ORDER = [SUPER_ADMIN, ADMIN, CONTENT_MANAGER, MEDIA_MANAGER, EDITOR]

ROLE_LABELS = {
    SUPER_ADMIN: 'مدیر ارشد سیستم',
    ADMIN: 'مدیر',
    CONTENT_MANAGER: 'مدیر محتوا',
    MEDIA_MANAGER: 'مدیر رسانه',
    EDITOR: 'ویراستار',
}

ROLE_CHOICES = [(role, ROLE_LABELS[role]) for role in ROLE_ORDER]

# اپ‌هایی که هر نقش به آن‌ها دسترسی دارد
ROLE_APP_ACCESS = {
    CONTENT_MANAGER: ['cms', 'sliders', 'navigation', 'content', 'forms', 'media_library'],
    MEDIA_MANAGER: ['media_library', 'cms', 'sliders', 'content'],
    EDITOR: ['cms', 'sliders', 'navigation', 'content', 'media_library'],
}

# سطوح دسترسی هر نقش: view/add/change/delete
ROLE_PERMISSION_LEVELS = {
    ADMIN: {
        'cms': ['view', 'add', 'change', 'delete'],
        'sliders': ['view', 'add', 'change', 'delete'],
        'navigation': ['view', 'add', 'change', 'delete'],
        'content': ['view', 'add', 'change', 'delete'],
        'forms': ['view', 'add', 'change', 'delete'],
        'media_library': ['view', 'add', 'change', 'delete'],
        'settings_app': ['view', 'change'],
        'audit': ['view'],
        'accounts': ['view', 'add', 'change'],
    },
    CONTENT_MANAGER: {
        'cms': ['view', 'add', 'change', 'delete'],
        'sliders': ['view', 'add', 'change', 'delete'],
        'navigation': ['view', 'add', 'change', 'delete'],
        'content': ['view', 'add', 'change', 'delete'],
        'forms': ['view', 'change'],
        'media_library': ['view', 'add', 'change'],
        'settings_app': ['view'],
        'audit': ['view'],
    },
    MEDIA_MANAGER: {
        'media_library': ['view', 'add', 'change', 'delete'],
        'cms': ['view'],
        'sliders': ['view', 'add', 'change'],
        'content': ['view'],
        'audit': ['view'],
    },
    EDITOR: {
        'cms': ['view', 'add', 'change'],
        'sliders': ['view', 'add', 'change'],
        'navigation': ['view', 'add', 'change'],
        'content': ['view', 'add', 'change'],
        'media_library': ['view', 'add'],
        'audit': ['view'],
    },
}


def roles_with(*minimum_roles):
    """بازگرداندن لیست نقش‌هایی که حداقل یکی از نقش‌های داده‌شده را دارند."""
    min_index = min(ROLE_ORDER.index(r) for r in minimum_roles)
    return ROLE_ORDER[:min_index + 1]
