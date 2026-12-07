/**
 * ============================================================
 *  اداپتور اتصال فرانت‌اند فعلی به بک‌اند Django CMS
 * ============================================================
 *  فرانت‌اند فعلی از localStorage (شیء DB) استفاده می‌کند.
 *  با جایگزینی همین ماژول، همه داده‌ها از API خوانده می‌شوند
 *  و هیچ تغییری در توابع رندر (renderPublicSite و ...) لازم نیست.
 *
 *  نحوه استفاده:
 *    1) این فایل را قبل از <script> اصلی صفحه لود کنید:
 *       <script src="api-adapter.js"></script>
 *    2) تابع زیر را در ابتدای اسکریپت اصلی صدا بزنید:
 *       await enableApiBackend();
 *    3) DB.get(key) حالا داده‌های سرور را برمی‌گرداند.
 */

const API_BASE = 'http://localhost:8070/api/v1';   // آدرس بک‌اند
// const API_BASE = 'https://api.minabmemorial.ir/api/v1'; // production

// نگاشت کلیدهای localStorage → endpoint های API
const ENDPOINTS = {
    slides:   '/web/slider/hero/',
    sections: '/web/home/',       // سکشن‌ها از bundle کامل صفحه اصلی
    stats:    '/web/statistics/?page_size=100',
    prizes:   '/web/awards/?page_size=100',
    jury:     '/web/jury/?page_size=100',
    faq:      '/web/faq/?page_size=100',
    menu:     '/web/navigation/main/',
    settings: '/web/settings/',
};

let _cache = {};

/** دریافت bundle کامل صفحه اصلی با یک درخواست (پیشنهادی) */
async function fetchHomeBundle() {
    const resp = await fetch(API_BASE + '/web/home/');
    const bundle = await resp.json();
    _cache = {
        settings: bundle.settings,
        slides: bundle.slides,
        sections: bundle.sections,
        stats: bundle.stats,
        prizes: bundle.prizes,
        jury: bundle.jury,
        faq: bundle.faq,
        menu: bundle.menu,
    };
    return _cache;
}

/**
 * فعال‌سازی بک‌اند API — به‌جای localStorage
 * خروجی هر کلید دقیقاً همان ساختار قبلی DB.get است،
 * بنابراین renderSlides/renderSections/renderMenu بدون تغییر کار می‌کنند.
 */
async function enableApiBackend() {
    try {
        await fetchHomeBundle();
        console.info('[api-adapter] داده‌های سایت از سرور بارگذاری شد ✅');
    } catch (err) {
        console.warn('[api-adapter] دریافت از API ناموفق بود؛ fallback به localStorage', err);
    }

    // DB.get حالا اول سرور را چک می‌کند
    const originalGet = DB.get.bind(DB);
    DB.get = function (key, def = null) {
        if (_cache[key] !== undefined) return _cache[key];
        return originalGet(key, def);
    };

    // پس از بارگذاری اولیه، رندر عمومی سایت را یک بار اجرا کن
    if (typeof renderPublicSite === 'function' && location.hash !== '#admin') {
        renderPublicSite();
    }
}

/** به‌روزرسانی دوره‌ای داده‌ها (اختیاری — کش مرورگر ۵ دقیقه‌ای) */
function startAutoRefresh(intervalMs = 5 * 60 * 1000) {
    setInterval(async () => {
        try {
            await fetchHomeBundle();
            if (location.hash !== '#admin' && typeof renderPublicSite === 'function') {
                renderPublicSite();
            }
        } catch (_) { /* بی‌صدا */ }
    }, intervalMs);
}

// ============================================================
//  توابع پنل مدیریت (پس از اتصال به API واقعی)
// ============================================================
async function apiLogin(username, password) {
    const resp = await fetch(API_BASE + '/auth/login/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({username, password}),
    });
    const data = await resp.json();
    if (resp.status === 423) {
        throw new Error(data.message); // حساب قفل شده
    }
    if (!resp.ok) {
        throw new Error('نام کاربری یا رمز عبور اشتباه است');
    }
    sessionStorage.setItem('cms_tokens', JSON.stringify({
        access: data.access, refresh: data.refresh,
    }));
    return data.user;
}

function authHeaders() {
    const t = JSON.parse(sessionStorage.getItem('cms_tokens') || 'null');
    return t ? {'Authorization': 'Bearer ' + t.access, 'Content-Type': 'application/json'} : {};
}

/** نمونه: تغییر ترتیب سکشن‌ها از طریق drag&drop پنل */
async function apiReorderSections(orderedIds) {
    const resp = await fetch(API_BASE + '/cms/sections/reorder/', {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ordered_ids: orderedIds}),
    });
    if (resp.status === 401) { window.location.hash = '#admin'; throw new Error('توکن منقضی شد'); }
    return resp.json();
}

/** نمونه: فعال/غیرفعال کردن اسلاید */
async function apiToggleSlide(id) {
    const resp = await fetch(`${API_BASE}/sliders/slides/${id}/toggle/`, {
        method: 'POST', headers: authHeaders(),
    });
    return resp.json();
}

/** نمونه: آپلود فایل به کتابخانه رسانه */
async function apiUploadMedia(file) {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('title', file.name);
    const t = JSON.parse(sessionStorage.getItem('cms_tokens') || 'null');
    const resp = await fetch(API_BASE + '/media/files/', {
        method: 'POST',
        headers: t ? {'Authorization': 'Bearer ' + t.access} : {},
        body: fd,
    });
    return resp.json();
}

/** نمونه: ارسال فرم ثبت‌نام فردی */
async function apiRegisterIndividual(formData) {
    const resp = await fetch(API_BASE + '/public/forms/register/individual/', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(formData),
    });
    const data = await resp.json();
    if (!resp.ok) throw data;
    return data; // {success, tracking_code, message}
}

/** پیگیری درخواست */
async function apiTrackRequest(trackingCode) {
    const resp = await fetch(`${API_BASE}/public/forms/track/${encodeURIComponent(trackingCode)}/`);
    return resp.json();
}
