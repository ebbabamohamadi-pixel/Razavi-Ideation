"""
ساخت نسخه یکپارچه فرانت‌اند — نسخه ۱۴۰۵/۱۲ (مرجع طراحی: Qwen_html_20261208_e3c3n3je9.html):
- کل CSS و ساختار HTML فایل مرجع حفظ می‌شود (کارت تصویری داوران، سکشن اسناد، تم طلایی)
- بازگرداندن قابلیت‌های قبلی که در مرجع جدید نمایش داده نشده‌اند (طبق اصل «عدم حذف امکانات»):
  ۱) نوار آمار (stats bar) + CSS آن
  ۲) سکشن ثبت‌نام + مودال ثبت‌نام + باکس پیگیری
  ۳) منوی کامل پنل مدیریت (۱۲ صفحه) + دکمه خروجی داده
  ۴) CSSهای مدیریت (btn-sm/btn-danger/color-picker/draggable/history-item)
- بلوک <script> قدیمی (localStorage Mock) با لایه API واقعی جایگزین می‌شود
- پاراگراف نمایش رمز ثابت ورود حذف می‌شود (احراز هویت واقعی JWT)
"""
import re
from pathlib import Path

SRC = Path('/home/z/my-project/upload/Qwen_html_20261208_e3c3n3je9.html')
OUT = Path('/home/z/my-project/Razavi-Ideation/frontend/index.html')
JS_PUBLIC = Path('/home/z/my-project/scripts/fe_public.js').read_text(encoding='utf-8')
JS_ADMIN = Path('/home/z/my-project/scripts/fe_admin.js').read_text(encoding='utf-8')

html = SRC.read_text(encoding='utf-8')

# ---------- ۱) حذف پاراگراف رمز ثابت ----------
html = re.sub(
    r'<p style="margin-top:1\.5rem;font-size:\.8rem;[^"]*">\s*نام کاربری:.*?</p>',
    '<p style="margin-top:1.5rem;font-size:.8rem;text-align:center;color:var(--text2)">'
    'ورود با حساب مدیریتی تعریف‌شده در سرور (تلاش‌های ناموفق به‌صورت خودکار قفل می‌شود)</p>',
    html, flags=re.S)

# ---------- ۲) CSSهای بازگردانده‌شده (نوار آمار + ابزارهای پنل قبلی) ----------
restored_css = '''
/* RESTORED: Stats Bar (قابلیت نسخه قبلی) */
.stats-bar { background: #fff; padding: 2rem 0; box-shadow: 0 4px 20px rgba(0,0,0,.05); position: relative; z-index: 5; }
.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1.5rem; }
.stat-card { text-align: center; padding: 1rem; border-left: 1px solid var(--border); transition: transform .4s var(--ease); }
.stat-card:hover { transform: translateY(-5px); }
.stat-card:last-child { border-left: none; }
.stat-value { font-size: 1.5rem; font-weight: 800; color: var(--accent); margin-bottom: .25rem; }
.stat-label { font-size: .9rem; color: var(--text2); }

/* RESTORED: ابزارهای پنل مدیریت نسخه قبلی */
.btn-danger { background: var(--danger); }
.btn-danger:hover { background: #b91c1c; }
.btn-sm { padding: .5rem 1rem; font-size: .875rem; }
.color-picker { width: 50px; height: 50px; border: 2px solid var(--border); border-radius: .5rem; cursor: pointer; padding: 0; }
.color-picker-group { display: flex; align-items: center; gap: .75rem; }
.draggable { cursor: grab; transition: all .2s var(--ease); }
.draggable:active { cursor: grabbing; }
.draggable.dragging { opacity: .5; transform: scale(.98); }
.drag-handle { cursor: grab; color: var(--text2); padding: .25rem; display: inline-flex; }
.drag-handle:hover { color: var(--accent); }
.history-item { padding: 1rem; border-right: 3px solid var(--accent); background: #fff; border-radius: .5rem; margin-bottom: .75rem; display: flex; gap: 1rem; align-items: flex-start; }
.history-item .time { font-size: .8rem; color: var(--text2); min-width: 120px; }
.history-item .action { flex: 1; font-size: .9rem; }
.history-item .user { font-weight: 600; color: var(--accent); }

@media (max-width: 768px) { .stats-grid { grid-template-columns: repeat(2, 1fr); gap: .75rem; } .stat-card { border-left: none; } }
</style>'''
html = html.replace('</style>', restored_css, 1)

# ---------- ۳) بازگرداندن نوار آمار بین Hero و سکشن‌های داینامیک ----------
stats_bar = '''
<!-- RESTORED: Stats Bar (از نسخه قبلی) -->
<div class="stats-bar" id="stats">
    <div class="container">
        <div class="stats-grid" id="statsGrid"></div>
    </div>
</div>

<div id="dynamicSections"></div>'''
html = html.replace('<div id="dynamicSections"></div>', stats_bar, 1)

# ---------- ۴) منوی کامل پنل مدیریت (۱۲ صفحه — حفظ امکانات قبلی) ----------
full_admin_menu = '''<nav class="admin-menu" id="adminMenu">
            <a class="admin-menu-item active" data-page="dashboard"><span class="icon">📊</span><span>داشبورد</span></a>
            <a class="admin-menu-item" data-page="sections"><span class="icon">📑</span><span>سکشن‌ها</span></a>
            <a class="admin-menu-item" data-page="slider"><span class="icon">🎬</span><span>اسلایدشو</span></a>
            <a class="admin-menu-item" data-page="stats"><span class="icon">📈</span><span>آمار</span></a>
            <a class="admin-menu-item" data-page="prizes"><span class="icon">🏆</span><span>جوایز</span></a>
            <a class="admin-menu-item" data-page="jury"><span class="icon">👥</span><span>داوران</span></a>
            <a class="admin-menu-item" data-page="faq"><span class="icon">❓</span><span>FAQ</span></a>
            <a class="admin-menu-item" data-page="menu"><span class="icon">🧭</span><span>منو</span></a>
            <a class="admin-menu-item" data-page="media"><span class="icon">🖼️</span><span>رسانه</span></a>
            <a class="admin-menu-item" data-page="history"><span class="icon">📜</span><span>تاریخچه</span></a>
            <a class="admin-menu-item" data-page="settings"><span class="icon">⚙️</span><span>تنظیمات</span></a>
            <a class="admin-menu-item" data-page="preview"><span class="icon">👁️</span><span>پیش‌نمایش</span></a>
        </nav>'''
html = re.sub(r'<nav class="admin-menu" id="adminMenu">.*?</nav>', full_admin_menu, html, count=1, flags=re.S)

# ---------- ۵) دکمه خروجی داده در هدر پنل ----------
html = html.replace(
    '<div class="admin-header-actions"><button class="btn btn-sm" id="saveAllBtn">💾 ذخیره</button></div>',
    '<div class="admin-header-actions"><button class="btn btn-sm btn-outline" id="exportBtn">📥 خروجی</button>'
    '<button class="btn btn-sm" id="saveAllBtn">💾 ذخیره</button></div>', 1)

# ---------- ۶) بخش ثبت‌نام عمومی (داخل publicSite، قبل از فوترِ بسته‌شدن) ----------
register_section_inner = '''
<!-- REGISTRATION -->
<section id="register" class="section section-alt">
<div class="container">
<h2 class="section-title animate-on-scroll">ثبت‌نام در مسابقه</h2>
<div class="prizes-grid" id="registerCards"></div>
<div class="settings-section animate-on-scroll" style="margin-top:2.5rem;max-width:640px;margin-left:auto;margin-right:auto">
<h4>🔍 پیگیری وضعیت درخواست</h4>
<div style="display:flex;gap:.5rem;flex-wrap:wrap">
<input type="text" class="form-control" id="trackCode" placeholder="شماره پیگیری..." style="flex:1;min-width:200px;direction:ltr">
<button class="btn" onclick="trackRequest()">پیگیری</button>
</div>
<div id="trackResult" style="margin-top:1rem"></div>
</div>
</div>
</section>'''

register_modal = '''
<!-- REGISTRATION MODAL -->
<div class="admin-modal" id="registerModal">
<div class="admin-modal-content">
<div class="admin-modal-header">
<h3>✍️ ثبت‌نام در مسابقه</h3>
<button class="icon-btn" onclick="closeRegisterModal()">✕</button>
</div>
<div class="admin-modal-body">
<div id="registerModalResult"></div>
<div id="registerModalBody"></div>
</div>
</div>
</div>'''

# سکشن داخل #publicSite تزریق می‌شود (بعد از فوتر، قبل از </div> بستن آن) و مودال بیرون آن
pattern = re.compile(r'(</footer>\s*)(</div>)(\s*)(<!-- CHATBOT -->)')
m = pattern.search(html)
if not m:
    raise SystemExit('Could not locate publicSite closing before CHATBOT comment')
html = (html[:m.start()] + m.group(1) + register_section_inner + '\n' + m.group(2)
        + '\n' + register_modal + '\n' + m.group(4) + html[m.end():])

# ---------- ۷) جایگزینی کامل بلوک اسکریپت ----------
INIT_JS = r'''
/* ============================================================
   رنگ‌بندی پویا از تنظیمات سرور
   ============================================================ */
function applySiteColors() {
    const s = SITE.settings || {};
    if (s.primaryColor) document.documentElement.style.setProperty('--accent', s.primaryColor);
    if (s.secondaryColor) document.documentElement.style.setProperty('--accent3', s.secondaryColor);
}

/* ============================================================
   INITIALIZATION
   ============================================================ */
async function bootPublicSite() {
    try {
        await loadSiteBundle();
        applySiteColors();
        renderPublicSite();
    } catch (err) {
        const container = document.getElementById('slidesContainer');
        container.innerHTML = `<div style="position:absolute;inset:0;display:flex;flex-direction:column;gap:1rem;align-items:center;justify-content:center;color:#fff;font-size:1.1rem;padding:1rem;text-align:center">⚠️ ${esc(err.message)}<button class="btn" onclick="bootPublicSite()">🔄 تلاش مجدد</button></div>`;
        document.getElementById('statsGrid').innerHTML = '';
        document.getElementById('dynamicSections').innerHTML = '';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    bootPublicSite();
    initChatbot();

    // فلش‌های اسلایدر
    document.getElementById('sliderPrev').addEventListener('click', () => changeSlide(-1));
    document.getElementById('sliderNext').addEventListener('click', () => changeSlide(1));

    // دکمه CTA — هدایت به بخش ثبت‌نام
    document.getElementById('ctaBtn').addEventListener('click', () => {
        const elx = document.getElementById('register');
        if (elx) elx.scrollIntoView({behavior: 'smooth'});
    });

    // منوی پنل مدیریت
    document.getElementById('adminMenu').addEventListener('click', e => {
        const item = e.target.closest('.admin-menu-item');
        if (!item) return;
        document.querySelectorAll('.admin-menu-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        loadAdminPage(item.dataset.page);
    });

    // دکمه‌های پنل
    document.getElementById('viewSiteBtn').addEventListener('click', viewSite);
    document.getElementById('logoutBtn').addEventListener('click', logout);
    document.getElementById('exportBtn').addEventListener('click', exportData);
    document.getElementById('saveAllBtn').addEventListener('click', saveAll);
    document.getElementById('modalCloseBtn').addEventListener('click', closeModal);

    // فرم ورود
    document.getElementById('loginForm').addEventListener('submit', handleLogin);

    // مسیر #admin
    if (location.hash === '#admin') {
        if (Session.tokens) {
            document.getElementById('adminPanel').classList.add('active');
            document.getElementById('publicSite').style.display = 'none';
            updateAdminUserInfo();
            loadAdminPage('dashboard');
        } else {
            document.getElementById('loginScreen').classList.add('active');
        }
    }
});

// تغییر hash
window.addEventListener('hashchange', () => {
    if (location.hash === '#admin') {
        if (Session.tokens) {
            document.getElementById('adminPanel').classList.add('active');
            document.getElementById('publicSite').style.display = 'none';
            updateAdminUserInfo();
            loadAdminPage('dashboard');
        } else {
            document.getElementById('loginScreen').classList.add('active');
        }
    } else {
        document.getElementById('adminPanel').classList.remove('active');
        document.getElementById('loginScreen').classList.remove('active');
        document.getElementById('publicSite').style.display = 'block';
        renderPublicSite();
    }
});
</script>
'''

script_start = html.index('<script>')
html = html[:script_start] + '<script>\n' + JS_PUBLIC + '\n' + JS_ADMIN + '\n' + INIT_JS

# ---------- ۸) نوشتن خروجی ----------
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding='utf-8')

# ---------- ۹) بررسی‌های سلامت ----------
checks = {
    'API layer': 'async function api(' in html,
    'JWT login': '/auth/login/' in html,
    'home bundle': '/web/home/' in html,
    'no localStorage DB': 'localStorage.getItem' not in html,
    'no hardcoded creds': 'admin123' not in html,
    'register section': 'id="register"' in html,
    'register modal': 'id="registerModal"' in html,
    'registration API': '/public/forms/register/' in html,
    'file upload API': '/public/forms/upload-file/' in html,
    'dashboard API': "api('/dashboard/')" in html,
    'media upload': "api('/media/files/', {method: 'POST', form: fd})" in html,
    'audit logs': '/audit/logs/' in html,
    'settings API': '/settings/site/' in html,
    'export API': '/export/site/' in html,
    'reorder API': '/reorder/' in html,
    'public render prizes': "s.type === 'prizes'" in html,
    'public render jury': "s.type === 'jury'" in html,
    'public render faq': "s.type === 'faq'" in html,
    # — قابلیت‌های جدید نسخه ۱۴۰۵/۱۲ —
    'documents renderer': "s.type === 'documents'" in html,
    'jury image card': 'jury-image-wrapper' in html,
    'jury specialty': 'jury-specialty' in html,
    'jury admin specialty field': "k: 'specialty'" in html,
    'jury admin photo upload': "k: 'photo'" in html,
    'stats bar restored': 'id="statsGrid"' in html,
    'admin menu 12 pages': html.count('admin-menu-item') >= 12,
    'export button': "id='exportBtn'" in html or 'id="exportBtn"' in html,
    'documents admin editor': "secType === 'documents'" in html,
    'section type documents choice': "value=\"documents\"" in html,
}
# توازن تگ‌های div در بخش HTML ایستا (قبل از اسکریپت)
_static = html[:html.index('<script>')]
_o, _c = len(re.findall(r'<div\b', _static)), len(re.findall(r'</div>', _static))
checks['div balance (static HTML)'] = _o == _c
print(f'Output: {OUT} ({len(html):,} bytes, {html.count(chr(10)):,} lines)')
failed = [k for k, ok in checks.items() if not ok]
for k, ok in checks.items():
    print(('  ✅ ' if ok else '  ❌ ') + k)
if failed:
    raise SystemExit('FAILED checks: ' + ', '.join(failed))
print('ALL CHECKS PASSED ✅')
