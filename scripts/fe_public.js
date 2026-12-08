/* ============================================================
   لایه ارتباط با بک‌اند (Django REST API) — یکپارچه‌سازی واقعی
   کلیدهای داده دقیقاً همان ساختار قبلی فرانت‌اند است تا رندر
   بدون تغییر انجام شود؛ فقط منبع داده از localStorage به سرور
   تغییر کرده است.
   ============================================================ */
const API_BASE = (typeof window !== 'undefined' && window.API_BASE_URL) ? window.API_BASE_URL : '';
const APIV1 = API_BASE + '/api/v1';

const Session = {
    tokens: null,
    user: null,
    load() {
        try { this.tokens = JSON.parse(sessionStorage.getItem('cms_tokens') || 'null'); } catch { this.tokens = null; }
        try { this.user = JSON.parse(sessionStorage.getItem('cms_user') || 'null'); } catch { this.user = null; }
    },
    set(tokens, user) {
        this.tokens = tokens || null;
        this.user = user || null;
        if (tokens) sessionStorage.setItem('cms_tokens', JSON.stringify(tokens));
        else sessionStorage.removeItem('cms_tokens');
        if (user) sessionStorage.setItem('cms_user', JSON.stringify(user));
        else sessionStorage.removeItem('cms_user');
    },
    clear() { this.set(null, null); }
};
Session.load();

class ApiError extends Error {
    constructor(message, status, data) {
        super(message);
        this.status = status;
        this.data = data || {};
    }
}

function _errMsg(data, status) {
    if (data && typeof data === 'object') {
        if (data.message) return data.message;
        if (data.detail) return String(data.detail);
    }
    const map = {
        400: 'داده‌های ارسالی نامعتبر است.',
        401: 'احراز هویت لازم است یا توکن نامعتبر است.',
        403: 'شما به این عملیات دسترسی ندارید.',
        404: 'مورد مورد نظر یافت نشد.',
        409: 'تضاد در وضعیت موجود.',
        429: 'تعداد درخواست‌ها بیش از حد مجاز است؛ بعداً تلاش کنید.',
        500: 'خطای داخلی سرور رخ داده است.'
    };
    return map[status] || ('خطا در ارتباط با سرور (کد ' + status + ')');
}

/** فراخوانی API با مدیریت خودکار توکن و refresh */
async function api(path, opts = {}) {
    const {method = 'GET', body = null, form = null, auth = true} = opts;
    const headers = {};
    if (!form && body !== null) headers['Content-Type'] = 'application/json';
    if (auth && Session.tokens && Session.tokens.access) {
        headers['Authorization'] = 'Bearer ' + Session.tokens.access;
    }
    const resp = await fetch(APIV1 + path, {
        method,
        headers,
        body: form ? form : (body !== null ? JSON.stringify(body) : undefined),
    });

    // توکن منقضی → یک بار refresh و تلاش مجدد
    if (resp.status === 401 && auth && Session.tokens && Session.tokens.refresh
            && !path.startsWith('/auth/')) {
        try {
            const rr = await fetch(APIV1 + '/auth/refresh/', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({refresh: Session.tokens.refresh}),
            });
            if (rr.ok) {
                const d = await rr.json();
                Session.set({access: d.access, refresh: d.refresh || Session.tokens.refresh}, Session.user);
                return api(path, opts);
            }
        } catch (_) { /* خطای شبکه — پایین handled می‌شود */ }
        Session.clear();
        showLoginScreen();
        throw new ApiError('نشست شما منقضی شده است؛ لطفاً دوباره وارد شوید.', 401);
    }

    let data = null;
    try { data = await resp.json(); } catch (_) { /* پاسخ بدون JSON */ }
    if (!resp.ok) throw new ApiError(_errMsg(data, resp.status), resp.status, data);
    return data;
}

/** استخراج results از پاسخ صفحه‌بندی‌شده DRF */
function resultsOf(data) {
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.results)) return data.results;
    return data || [];
}

/** فرار دادن محتوای متنی کاربر برای جلوگیری از XSS */
function esc(v) {
    return String(v == null ? '' : v)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

/* ============================================================
   STATE عمومی سایت — داده‌ها فقط از سرور
   ============================================================ */
const SITE = {
    settings: {}, slides: [], sections: [], stats: [],
    prizes: [], jury: [], faq: [], menu: [], page: null,
    loaded: false,
};

async function loadSiteBundle() {
    const b = await api('/web/home/', {auth: false});
    SITE.settings = b.settings || {};
    SITE.slides = b.slides || [];
    SITE.sections = b.sections || [];
    SITE.stats = b.stats || [];
    SITE.prizes = b.prizes || [];
    SITE.jury = b.jury || [];
    SITE.faq = b.faq || [];
    SITE.menu = b.menu || [];
    SITE.page = b.page || null;
    SITE.loaded = true;
}

/* ============================================================
   توست و ابزارها
   ============================================================ */
function toast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    const t = document.createElement('div');
    t.className = 'toast ' + type;
    const icons = {success: '✅', error: '❌', warning: '⚠️'};
    t.innerHTML = `<span style="font-size:1.25rem">${icons[type] || '✅'}</span><span>${esc(message)}</span>`;
    container.appendChild(t);
    setTimeout(() => {
        t.style.opacity = '0';
        t.style.transform = 'translateX(-100%)';
        setTimeout(() => t.remove(), 400);
    }, 3200);
}

function faTime(iso) {
    try { return new Date(iso).toLocaleString('fa-IR'); } catch { return iso || ''; }
}

/* ============================================================
   رندر سایت عمومی — دقیقاً با همان ظاهر قبلی
   ============================================================ */
function renderPublicSite() {
    renderSlides();
    renderStats();
    renderSections();
    renderMenu();
    renderFooter();
    renderRegisterCards();
    setupScrollAnimations();
    setupNavScrollSpy();
}

function renderSlides() {
    const slides = SITE.slides.filter(s => s.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
    const container = document.getElementById('slidesContainer');
    const dots = document.getElementById('sliderDots');

    if (slides.length === 0) {
        container.innerHTML = '<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#fff;font-size:1.5rem">اسلایدی وجود ندارد</div>';
        dots.innerHTML = '';
        return;
    }

    container.innerHTML = slides.map((s, i) => `
        <div class="slide ${i === 0 ? 'active' : ''}">
            <div class="slide-bg" style="background-image:url('${esc(s.image || '')}')"></div>
            <div class="slide-overlay"></div>
            <div class="slide-content">
                <div class="slide-badge">${s.badge || ''}</div>
                <h1>${s.title || ''}</h1>
                <p class="slide-subtitle">${s.subtitle || ''}</p>
                <div class="slide-buttons">
                    ${(s.buttons || []).map(b => `<button class="btn-hero btn-hero-${esc(b.type || 'primary')}" data-link="${esc(b.link || '#')}">${b.text || ''}</button>`).join('')}
                </div>
            </div>
        </div>
    `).join('');

    dots.innerHTML = slides.map((_, i) => `<button class="slider-dot ${i === 0 ? 'active' : ''}" data-index="${i}"></button>`).join('');

    container.querySelectorAll('.btn-hero').forEach(btn => {
        btn.addEventListener('click', () => handleHeroBtn(btn.dataset.link));
    });
    dots.querySelectorAll('.slider-dot').forEach(dot => {
        dot.addEventListener('click', () => goToSlide(parseInt(dot.dataset.index)));
    });
    startSlider();
}

function handleHeroBtn(link) {
    if (!link) return;
    if (link === '#register') {
        const elx = document.getElementById('register');
        if (elx) elx.scrollIntoView({behavior: 'smooth'});
        return;
    }
    if (link.startsWith('#')) {
        const elx = document.getElementById(link.substring(1));
        if (elx) elx.scrollIntoView({behavior: 'smooth'});
    }
}

let currentSlide = 0, slideTimer;
function startSlider() {
    clearInterval(slideTimer);
    const slides = document.querySelectorAll('.slide');
    if (slides.length < 2) return;
    slideTimer = setInterval(() => changeSlide(1), 6000);
}
function changeSlide(dir) {
    const slides = document.querySelectorAll('.slide');
    const dots = document.querySelectorAll('.slider-dot');
    if (slides.length === 0) return;
    slides[currentSlide].classList.remove('active');
    if (dots[currentSlide]) dots[currentSlide].classList.remove('active');
    currentSlide = (currentSlide + dir + slides.length) % slides.length;
    slides[currentSlide].classList.add('active');
    if (dots[currentSlide]) dots[currentSlide].classList.add('active');
    startSlider();
}
function goToSlide(i) {
    const slides = document.querySelectorAll('.slide');
    const dots = document.querySelectorAll('.slider-dot');
    if (slides.length === 0) return;
    slides[currentSlide].classList.remove('active');
    if (dots[currentSlide]) dots[currentSlide].classList.remove('active');
    currentSlide = i;
    slides[currentSlide].classList.add('active');
    if (dots[currentSlide]) dots[currentSlide].classList.add('active');
    startSlider();
}

function renderStats() {
    const stats = SITE.stats.filter(s => s.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
    document.getElementById('statsGrid').innerHTML = stats.map(s => `
        <div class="stat-card">
            <div class="stat-value">${esc(s.value)}</div>
            <div class="stat-label">${esc(s.label)}</div>
            ${s.status ? `<div style="font-size:.8rem;color:var(--danger);margin-top:.25rem;font-weight:600">${esc(s.status)}</div>` : ''}
        </div>
    `).join('');
}

/** رندر هر نوع سکشن — انواع متن، لیست، زمانی + جوایز/داوران/FAQ/سایر */
function renderSections() {
    const sections = SITE.sections.filter(s => s.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
    const container = document.getElementById('dynamicSections');
    container.innerHTML = sections.map((s, idx) => {
        const alt = idx % 2 === 1 ? 'section-alt' : '';
        let content = '';
        if (s.type === 'text-blocks') {
            const blocks = s.blocks || [];
            content = blocks.map(b => `
                <div class="text-block animate-on-scroll">
                    <h3>${esc(b.title)}</h3>
                    <p>${esc(b.text)}</p>
                </div>
            `).join('');
        } else if (s.type === 'content-list') {
            const items = s.items || [];
            content = `
                <div class="text-block animate-on-scroll">
                    <h3>${esc(s.heading || '')}</h3>
                    <ul class="feature-list">
                        ${items.map(i => `<li><strong>${esc(i.title)}:</strong> ${esc(i.text)}</li>`).join('')}
                    </ul>
                </div>
            `;
        } else if (s.type === 'timeline') {
            const items = s.items || [];
            content = `<div class="timeline">${items.map(i => `
                <div class="timeline-item animate-on-scroll">
                    <div class="timeline-date">${esc(i.date)}</div>
                    <div class="timeline-desc">${esc(i.desc)}</div>
                </div>
            `).join('')}</div>`;
        } else if (s.type === 'documents') {
            const docs = s.docs || [];
            content = `<div class="doc-list">${docs.map(d => `
                <a href="${esc(d.link || '#')}" class="doc-item animate-on-scroll" ${d.link && d.link !== '#' ? 'target="_blank" rel="noopener"' : ''}>
                    <span>${esc(d.title)}</span>
                    <span class="doc-icon">دریافت ←</span>
                </a>
            `).join('')}</div>`;
        } else if (s.type === 'prizes') {
            const items = (s.data && s.data.length ? s.data : SITE.prizes)
                .filter(p => p.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
            content = `<div class="prizes-grid">${items.map(p => `
                <div class="prize-card animate-on-scroll ${p.special ? 'prize-special' : ''}">
                    <div class="prize-rank">${esc(p.rank)}${p.special ? ' ⭐' : ''}</div>
                    <div class="prize-amount">${esc(p.amount)}</div>
                </div>
            `).join('')}</div>`;
        } else if (s.type === 'jury') {
            const items = (s.data && s.data.length ? s.data : SITE.jury)
                .filter(j => j.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
            content = `<div class="jury-grid">${items.map(j => `
                <div class="jury-card animate-on-scroll">
                    <div class="jury-image-wrapper"><img src="${esc(j.photo || '')}" alt="${esc(j.name)}" class="jury-img" onerror="this.style.display='none'"></div>
                    <div class="jury-info">
                        <h3 class="jury-name">${esc(j.name)}</h3>
                        <span class="jury-role">${esc(j.role)}</span>
                        ${j.specialty ? `<span class="jury-specialty">${esc(j.specialty)}</span>` : ''}
                        <p class="jury-bio">${esc(j.bio)}</p>
                    </div>
                </div>
            `).join('')}</div>`;
        } else if (s.type === 'faq') {
            const items = (s.data && s.data.length ? s.data : SITE.faq)
                .filter(f => f.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
            content = `<div class="faq-container">${items.map(f => `
                <div class="faq-item animate-on-scroll">
                    <div class="faq-question">${esc(f.question)}</div>
                    <div class="faq-answer">${esc(f.answer)}</div>
                </div>
            `).join('')}</div>`;
        } else {
            const items = (s.items || []);
            if (items.length) {
                content = `<div class="prizes-grid">${items.map(i => `
                    <div class="prize-card animate-on-scroll">
                        ${i.image ? `<div style="height:140px;background:url('${esc(i.image)}') center/cover;border-radius:.5rem;margin-bottom:1rem"></div>` : ''}
                        <div class="prize-rank">${esc(i.title)}</div>
                        <p style="color:var(--text2);font-size:.9rem">${esc(i.description || i.body || '')}</p>
                        ${i.link_url ? `<a href="${esc(i.link_url)}" class="btn btn-sm" style="margin-top:1rem">${esc(i.link_text || 'مشاهده')}</a>` : ''}
                    </div>
                `).join('')}</div>`;
            }
        }
        return `<section id="${esc(s.id)}" class="section ${alt}"><div class="container"><h2 class="section-title animate-on-scroll">${esc(s.title)}</h2>${content}</div></section>`;
    }).join('');

    // آکاردئون FAQ
    container.querySelectorAll('.faq-item').forEach(item => {
        item.querySelector('.faq-question').addEventListener('click', () => {
            item.classList.toggle('active');
        });
    });
}

function renderMenu() {
    const menu = SITE.menu.filter(m => m.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
    document.getElementById('sideNav').innerHTML = menu.map((m, i) => `
        <a href="#${esc(m.id)}" class="side-nav-item ${i === 0 ? 'active' : ''}" data-target="${esc(m.id)}">
            <span class="nav-indicator"></span>
            <span>${m.icon ? esc(m.icon) + ' ' : ''}${esc(m.label)}</span>
        </a>
    `).join('');

    document.querySelectorAll('.side-nav-item').forEach(item => {
        item.addEventListener('click', e => {
            e.preventDefault();
            const target = document.getElementById(item.dataset.target);
            if (target) target.scrollIntoView({behavior: 'smooth'});
        });
    });
}

function renderFooter() {
    const s = SITE.settings;
    document.getElementById('footerOrg').textContent = s.footerOrg || '';
    document.getElementById('footerCo').textContent = s.footerCo || '';
    document.getElementById('footerCopy').textContent = s.footerCopy || '';
    document.getElementById('ctaTitle').textContent = s.ctaTitle || '';
    document.getElementById('ctaText').textContent = s.ctaText || '';
    document.getElementById('ctaBtn').textContent = s.ctaBtn || '';
    document.title = s.siteName || document.title;
}

function setupScrollAnimations() {
    const obs = new IntersectionObserver(entries => {
        entries.forEach(e => {
            if (e.isIntersecting) {
                e.target.classList.add('animated');
                obs.unobserve(e.target);
            }
        });
    }, {threshold: 0.15});
    document.querySelectorAll('.animate-on-scroll').forEach(elx => obs.observe(elx));
}

function setupNavScrollSpy() {
    const sections = document.querySelectorAll('#dynamicSections section[id], #hero');
    const navItems = document.querySelectorAll('.side-nav-item');
    const obs = new IntersectionObserver(entries => {
        entries.forEach(e => {
            if (e.isIntersecting) {
                navItems.forEach(n => n.classList.remove('active'));
                const active = document.querySelector(`.side-nav-item[data-target="${e.target.id}"]`);
                if (active) active.classList.add('active');
            }
        });
    }, {rootMargin: '-30% 0px -60% 0px'});
    sections.forEach(sx => obs.observe(sx));
}

/* ============================================================
   چت‌بات — پاسخ‌ها از داده‌های واقعی سرور (FAQ/جوایز/مهلت‌ها)
   ============================================================ */
const QUICK_REPLIES = ['جوایز مسابقه', 'شرایط شرکت', 'مهلت ارسال'];

function _normFa(s) {
    return String(s || '').toLowerCase()
        .replace(/[يى]/g, 'ی').replace(/[ك]/g, 'ک')
        .replace(/[\u200c\u064b-\u0652]/g, '')
        .replace(/\s+/g, ' ').trim();
}

function botAnswer(msg) {
    const m = _normFa(msg);

    // ۱) جستجو در پرسش‌های متداول واقعی سرور
    let best = null, bestScore = 0;
    (SITE.faq || []).forEach(f => {
        const q = _normFa(f.question);
        const words = q.split(' ').filter(w => w.length > 1);
        const score = words.reduce((acc, w) => acc + (m.includes(w) ? 1 : 0), 0);
        if (score > bestScore) { bestScore = score; best = f; }
    });
    if (best && bestScore >= 2) {
        return {response: `<strong>${esc(best.question)}</strong><br>${esc(best.answer)}`, quickReplies: QUICK_REPLIES};
    }

    // ۲) پاسخ‌های پویا از داده‌های سرور
    if (m.includes('جایزه') || m.includes('جوایز') || m.includes('مبلغ')) {
        const rows = (SITE.prizes || []).filter(p => p.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
        const list = rows.slice(0, 5).map(p => `• ${esc(p.rank)}: ${esc(p.amount)}`).join('<br>');
        return {
            response: `🏆 <strong>جوایز مسابقه</strong>${rows.length ? '<br>' + list : '<br>اطلاعاتی ثبت نشده است.'}`,
            quickReplies: ['شرایط شرکت', 'مهلت ارسال'],
        };
    }
    if (m.includes('ثبت نام') || m.includes('ثبت‌نام') || m.includes('شرایط') || m.includes('شرکت')) {
        return {
            response: '✅ شرکت برای دانش‌آموختگان کارشناسی و بالاتر معماری، شهرسازی و دفاتر حرفه‌ای مجاز است. ' +
                'برای ثبت‌نام به بخش «<a href="#register" style="color:var(--accent)">ثبت‌نام</a>» مراجعه کنید.',
            quickReplies: ['هزینه ثبت‌نام', 'مهلت ارسال'],
        };
    }
    if (m.includes('هزینه') || m.includes('رایگان') || m.includes('قیمت')) {
        return {response: '🎉 ثبت‌نام و شرکت در مسابقه <strong>کاملاً رایگان</strong> است.', quickReplies: QUICK_REPLIES};
    }
    if (m.includes('مهلت') || m.includes('تاریخ') || m.includes('زمان') || m.includes('ارسال')) {
        const rows = (SITE.stats || []).filter(s => s.active !== false).sort((a, b) => (a.order || 0) - (b.order || 0));
        if (rows.length) {
            const list = rows.map(s => `• <strong>${esc(s.value)}</strong>: ${esc(s.label)}${s.status ? ' (' + esc(s.status) + ')' : ''}`).join('<br>');
            return {response: '📅 <strong>تقویم و مهلت‌ها</strong><br>' + list, quickReplies: QUICK_REPLIES};
        }
        return {response: '📅 مهلت‌های مسابقه در بخش «تقویم مسابقه» سایت اعلام می‌شود.', quickReplies: QUICK_REPLIES};
    }
    return {
        response: 'متأسفانه پاسخ دقیق این سؤال را ندارم. 😊 می‌توانید درباره این موضوعات بپرسید:',
        quickReplies: QUICK_REPLIES,
    };
}

function addMessage(text, sender = 'bot') {
    const chatbotMessages = document.getElementById('chatbotMessages');
    const div = document.createElement('div');
    div.className = `message ${sender}`;
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = text;
    div.appendChild(bubble);
    chatbotMessages.appendChild(div);
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
}

function updateQuickReplies(replies) {
    const quickRepliesContainer = document.getElementById('quickReplies');
    quickRepliesContainer.innerHTML = '';
    if (!replies) return;
    replies.forEach(r => {
        const btn = document.createElement('button');
        btn.className = 'quick-reply-btn';
        btn.textContent = r;
        btn.addEventListener('click', () => handleUserMessage(r));
        quickRepliesContainer.appendChild(btn);
    });
}

async function handleUserMessage(text) {
    if (!text || !text.trim()) return;
    addMessage(esc(text), 'user');
    document.getElementById('chatbotInput').value = '';
    document.getElementById('quickReplies').innerHTML = '';
    showTyping();
    setTimeout(() => {
        removeTyping();
        const r = botAnswer(text);
        addMessage(r.response, 'bot');
        updateQuickReplies(r.quickReplies);
    }, 500);
}

function showTyping() {
    const chatbotMessages = document.getElementById('chatbotMessages');
    const t = document.createElement('div');
    t.className = 'typing-indicator';
    t.id = 'typingIndicator';
    t.innerHTML = '<span></span><span></span><span></span>';
    chatbotMessages.appendChild(t);
    chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
}

function removeTyping() {
    const t = document.getElementById('typingIndicator');
    if (t) t.remove();
}

function initChatbot() {
    const chatbotToggle = document.getElementById('chatbotToggle');
    const chatbotWindow = document.getElementById('chatbotWindow');
    const chatbotClose = document.getElementById('chatbotClose');
    const chatbotInput = document.getElementById('chatbotInput');
    const chatbotSend = document.getElementById('chatbotSend');

    chatbotToggle.addEventListener('click', () => {
        const isOpen = chatbotWindow.classList.contains('active');
        if (isOpen) {
            chatbotWindow.classList.remove('active');
            chatbotToggle.classList.remove('active');
        } else {
            chatbotWindow.classList.add('active');
            chatbotToggle.classList.add('active');
            const dot = chatbotToggle.querySelector('.notification-dot');
            if (dot) dot.remove();
            const chatbotMessages = document.getElementById('chatbotMessages');
            if (chatbotMessages.children.length === 0) {
                setTimeout(() => {
                    addMessage('سلام! 👋 من دستیار هوشمند مسابقه میناب هستم. چطور می‌توانم کمکتان کنم؟', 'bot');
                    updateQuickReplies(QUICK_REPLIES);
                }, 300);
            }
            setTimeout(() => chatbotInput.focus(), 500);
        }
    });

    chatbotClose.addEventListener('click', () => {
        chatbotWindow.classList.remove('active');
        chatbotToggle.classList.remove('active');
    });

    chatbotSend.addEventListener('click', () => handleUserMessage(chatbotInput.value));
    chatbotInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handleUserMessage(chatbotInput.value);
    });
}

/* ============================================================
   ثبت‌نام عمومی — فرم‌های فردی/گروهی/حقوقی متصل به API واقعی
   ============================================================ */
const EDUCATION_OPTIONS = [
    ['diploma', 'دیپلم'], ['associate', 'کاردانی'], ['bachelor', 'کارشناسی'],
    ['master', 'کارشناسی ارشد'], ['phd', 'دکتری'],
];

function renderRegisterCards() {
    const cards = document.getElementById('registerCards');
    if (!cards) return;
    const defs = [
        {type: 'individual', icon: '👤', title: 'ثبت‌نام فردی', desc: 'برای معماران، طراحان منظر، شهرسازان و دانش‌آموختگان واجد شرایط'},
        {type: 'group', icon: '👥', title: 'ثبت‌نام گروهی (تیمی)', desc: 'تیم ۲ تا ۵ نفره با سرگروه و اعضا'},
        {type: 'legal', icon: '🏢', title: 'ثبت‌نام حقوقی', desc: 'شرکت‌ها و دفاتر معماری با نماینده قانونی'},
    ];
    cards.innerHTML = defs.map(d => `
        <div class="prize-card animate-on-scroll">
            <div style="font-size:2.5rem;margin-bottom:1rem">${d.icon}</div>
            <div class="prize-rank">${d.title}</div>
            <p style="color:var(--text2);font-size:.9rem">${d.desc}</p>
            <button class="btn btn-sm" style="margin-top:1rem" onclick="openRegisterModal('${d.type}')">✍️ شروع ثبت‌نام</button>
        </div>
    `).join('');
}

function openRegisterModal(type = 'individual') {
    const modal = document.getElementById('registerModal');
    document.getElementById('registerModalBody').innerHTML = buildRegisterForm(type);
    document.getElementById('registerModalResult').innerHTML = '';
    modal.classList.add('active');
    bindRegisterForm(type);
}

function closeRegisterModal() {
    document.getElementById('registerModal').classList.remove('active');
}

function _eduSelect(id, required = true) {
    return `<select class="form-control" id="${id}" ${required ? 'required' : ''}>
        <option value="">— انتخاب مدرک تحصیلی —</option>
        ${EDUCATION_OPTIONS.map(o => `<option value="${o[0]}">${o[1]}</option>`).join('')}
    </select>`;
}

function _memberRow(idx) {
    return `<div style="background:var(--bg2);padding:1rem;border-radius:.5rem;margin-bottom:.75rem" class="member-row">
        <div class="form-row">
            <div class="form-group"><label>نام عضو ${idx + 1}</label><input type="text" class="form-control" data-member="first_name"></div>
            <div class="form-group"><label>نام خانوادگی عضو ${idx + 1}</label><input type="text" class="form-control" data-member="last_name"></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>کد ملی عضو ${idx + 1}</label><input type="text" class="form-control" data-member="national_id" maxlength="10"></div>
            <div class="form-group"><label>موبایل عضو ${idx + 1}</label><input type="tel" class="form-control" data-member="phone" placeholder="09..."></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>مدرک تحصیلی عضو ${idx + 1}</label>${_eduSelect('', false).replace('id=""', '') .replace('<select', `<select data-member="education"`)}</div>
            <div class="form-group"><label>ایمیل عضو ${idx + 1} (اختیاری)</label><input type="email" class="form-control" data-member="email"></div>
        </div>
        <button type="button" class="btn btn-sm btn-danger" onclick="this.closest('.member-row').remove()">🗑️ حذف عضو</button>
    </div>`;
}

function buildRegisterForm(type) {
    const terms = `<div class="form-group">
        <label style="display:flex;align-items:center;gap:.5rem;font-weight:600">
            <input type="checkbox" id="rgTerms" required> پذیرش قوانین و مقررات مسابقه الزامی است
        </label></div>`;
    const fileField = (label, id) => `<div class="form-group"><label>${label} (اختیاری)</label>
        <input type="file" class="form-control" id="${id}" accept=".pdf,.doc,.docx,.jpg,.jpeg,.png,.webp">
        <small style="color:var(--text2)" id="${id}Hint"></small></div>`;

    if (type === 'individual') {
        return `
        <form id="registerForm" data-type="individual">
            <div class="form-row">
                <div class="form-group"><label>نام *</label><input type="text" class="form-control" id="rgFirstName" required></div>
                <div class="form-group"><label>نام خانوادگی *</label><input type="text" class="form-control" id="rgLastName" required></div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>کد ملی *</label><input type="text" class="form-control" id="rgNationalId" maxlength="10" required></div>
                <div class="form-group"><label>شماره موبایل *</label><input type="tel" class="form-control" id="rgPhone" placeholder="09..." required></div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>ایمیل *</label><input type="email" class="form-control" id="rgEmail" required></div>
                <div class="form-group"><label>مدرک تحصیلی *</label>${_eduSelect('rgEducation')}</div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>رشته تحصیلی</label><input type="text" class="form-control" id="rgField"></div>
                <div class="form-group"><label>سال فارغ‌التحصیلی</label><input type="number" class="form-control" id="rgGradYear" min="1330" max="1450"></div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>شهر *</label><input type="text" class="form-control" id="rgCity" required></div>
                <div class="form-group"><label>لینک نمونه‌کار (پورتفولیو)</label><input type="url" class="form-control" id="rgPortfolio" placeholder="https://..."></div>
            </div>
            <div class="form-group"><label>دلیل شرکت در مسابقه</label><textarea class="form-control" id="rgMotivation" rows="3" maxlength="2000"></textarea></div>
            ${fileField('فایل رزومه', 'rgResume')}
            ${terms}
            <div id="rgError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            <button type="submit" class="btn" style="width:100%;justify-content:center">🚀 ارسال درخواست ثبت‌نام</button>
        </form>`;
    }
    if (type === 'group') {
        return `
        <form id="registerForm" data-type="group">
            <div class="form-row">
                <div class="form-group"><label>نام تیم *</label><input type="text" class="form-control" id="rgTeamName" required></div>
                <div class="form-group"><label>شهر تیم *</label><input type="text" class="form-control" id="rgCity" required></div>
            </div>
            <h4 style="color:var(--accent);margin:1rem 0 .75rem">👤 سرگروه</h4>
            <div class="form-row">
                <div class="form-group"><label>نام *</label><input type="text" class="form-control" id="rgLeaderFirst" required></div>
                <div class="form-group"><label>نام خانوادگی *</label><input type="text" class="form-control" id="rgLeaderLast" required></div>
            </div>
            <div class="form-row">
                <div class="form-group"><label>کد ملی *</label><input type="text" class="form-control" id="rgLeaderNid" maxlength="10" required></div>
                <div class="form-group"><label>موبایل *</label><input type="tel" class="form-control" id="rgLeaderPhone" required></div>
            </div>
            <div class="form-group"><label>مدرک تحصیلی سرگروه *</label>${_eduSelect('rgLeaderEdu')}</div>
            <h4 style="color:var(--accent);margin:1rem 0 .75rem">👥 اعضای تیم (۱ تا ۴ نفر)</h4>
            <div id="rgMembers">${_memberRow(0)}</div>
            <button type="button" class="btn btn-sm btn-outline" id="rgAddMember" style="margin-bottom:1rem">➕ افزودن عضو</button>
            <div class="form-row">
                <div class="form-group"><label>ایمیل ارتباطی تیم *</label><input type="email" class="form-control" id="rgContactEmail" required></div>
                <div class="form-group"><label>موبایل ارتباطی *</label><input type="tel" class="form-control" id="rgContactPhone" required></div>
            </div>
            <div class="form-group"><label>لینک نمونه‌کار تیم</label><input type="url" class="form-control" id="rgPortfolio" placeholder="https://..."></div>
            <div class="form-group"><label>معرفی کوتاه تیم</label><textarea class="form-control" id="rgTeamDesc" rows="3" maxlength="2000"></textarea></div>
            ${terms}
            <div id="rgError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            <button type="submit" class="btn" style="width:100%;justify-content:center">🚀 ارسال درخواست ثبت‌نام</button>
        </form>`;
    }
    return `
    <form id="registerForm" data-type="legal">
        <div class="form-row">
            <div class="form-group"><label>نام شرکت/دفتر *</label><input type="text" class="form-control" id="rgCompanyName" required></div>
            <div class="form-group"><label>شماره ثبت *</label><input type="text" class="form-control" id="rgRegNumber" required></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>شناسه ملی/اقتصادی *</label><input type="text" class="form-control" id="rgEconomicCode" maxlength="12" required></div>
            <div class="form-group"><label>زمینه فعالیت</label><input type="text" class="form-control" id="rgField"></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>نام نماینده قانونی *</label><input type="text" class="form-control" id="rgRepName" required></div>
            <div class="form-group"><label>کد ملی نماینده *</label><input type="text" class="form-control" id="rgRepNid" maxlength="10" required></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>سمت نماینده</label><input type="text" class="form-control" id="rgRepPosition"></div>
            <div class="form-group"><label>تلفن شرکت *</label><input type="tel" class="form-control" id="rgCompanyPhone" required></div>
        </div>
        <div class="form-row">
            <div class="form-group"><label>ایمیل شرکت *</label><input type="email" class="form-control" id="rgCompanyEmail" required></div>
            <div class="form-group"><label>وبسایت</label><input type="url" class="form-control" id="rgWebsite" placeholder="https://..."></div>
        </div>
        <div class="form-group"><label>آدرس دفتر مرکزی *</label><textarea class="form-control" id="rgAddress" rows="2" required></textarea></div>
        ${fileField('فایل پروانه/مدارک', 'rgLicense')}
        ${terms}
        <div id="rgError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
        <button type="submit" class="btn" style="width:100%;justify-content:center">🚀 ارسال درخواست ثبت‌نام</button>
    </form>`;
}

async function _uploadFormFile(inputEl) {
    if (!inputEl || !inputEl.files || !inputEl.files[0]) return null;
    const fd = new FormData();
    fd.append('file', inputEl.files[0]);
    const resp = await api('/public/forms/upload-file/', {method: 'POST', form: fd, auth: false});
    return resp.media_id;
}

function _showFormErrors(form, err) {
    const box = form.querySelector('#rgError');
    let fieldMsgs = [];
    const errors = (err.data && (err.data.errors || err.data)) || {};
    if (errors && typeof errors === 'object') {
        Object.entries(errors).forEach(([k, v]) => {
            if (k === 'message' || k === 'success') return;
            const arr = Array.isArray(v) ? v : [v];
            arr.forEach(x => fieldMsgs.push(`<b>${esc(k)}:</b> ${esc(typeof x === 'object' ? (x.message || x.detail || JSON.stringify(x)) : x)}`));
        });
    }
    box.innerHTML = esc(err.message) + (fieldMsgs.length ? '<br>' + fieldMsgs.join('<br>') : '');
    box.style.display = 'block';
}

function bindRegisterForm(type) {
    const form = document.getElementById('registerForm');
    if (!form) return;
    const addBtn = document.getElementById('rgAddMember');
    if (addBtn) {
        addBtn.addEventListener('click', () => {
            const count = form.querySelectorAll('.member-row').length;
            if (count >= 4) { toast('حداکثر ۴ عضو در کنار سرگروه مجاز است.', 'warning'); return; }
            const div = document.createElement('div');
            div.innerHTML = _memberRow(count);
            document.getElementById('rgMembers').appendChild(div.firstElementChild);
        });
    }
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const errBox = form.querySelector('#rgError');
        errBox.style.display = 'none';
        const btn = form.querySelector('button[type=submit]');
        const val = id => { const elx = document.getElementById(id); return elx ? elx.value.trim() : ''; };
        try {
            btn.disabled = true;
            btn.textContent = '⏳ در حال ارسال...';
            const termsOk = document.getElementById('rgTerms').checked;
            if (!termsOk) throw new ApiError('پذیرش قوانین مسابقه الزامی است.', 400);

            let payload;
            if (type === 'individual') {
                const resumeId = await _uploadFormFile(document.getElementById('rgResume'));
                payload = {
                    first_name: val('rgFirstName'), last_name: val('rgLastName'),
                    national_id: val('rgNationalId'), phone: val('rgPhone'),
                    email: val('rgEmail'), education: val('rgEducation'),
                    field_of_study: val('rgField'),
                    graduation_year: val('rgGradYear') ? parseInt(val('rgGradYear')) : null,
                    city: val('rgCity'), portfolio_url: val('rgPortfolio'),
                    motivation: val('rgMotivation'), terms_accepted: true,
                };
                if (resumeId) payload.resume_media = resumeId;
            } else if (type === 'group') {
                const members = [];
                form.querySelectorAll('.member-row').forEach(row => {
                    const get = k => { const elx = row.querySelector(`[data-member="${k}"]`); return elx ? elx.value.trim() : ''; };
                    const ed = row.querySelector('[data-member="education"]');
                    members.push({
                        first_name: get('first_name'), last_name: get('last_name'),
                        national_id: get('national_id'), phone: get('phone'),
                        email: get('email'), education: ed ? ed.value : '',
                    });
                });
                payload = {
                    team_name: val('rgTeamName'), city: val('rgCity'),
                    leader: {
                        first_name: val('rgLeaderFirst'), last_name: val('rgLeaderLast'),
                        national_id: val('rgLeaderNid'), phone: val('rgLeaderPhone'),
                        education: val('rgLeaderEdu'),
                    },
                    members,
                    contact_email: val('rgContactEmail'), contact_phone: val('rgContactPhone'),
                    portfolio_url: val('rgPortfolio'), team_description: val('rgTeamDesc'),
                    terms_accepted: true,
                };
            } else {
                const licenseId = await _uploadFormFile(document.getElementById('rgLicense'));
                payload = {
                    company_name: val('rgCompanyName'), registration_number: val('rgRegNumber'),
                    economic_code: val('rgEconomicCode'),
                    representative_name: val('rgRepName'), representative_national_id: val('rgRepNid'),
                    representative_position: val('rgRepPosition'),
                    company_phone: val('rgCompanyPhone'), company_email: val('rgCompanyEmail'),
                    website: val('rgWebsite'), company_address: val('rgAddress'),
                    field_of_activity: val('rgField'), terms_accepted: true,
                };
                if (licenseId) payload.license_media = licenseId;
            }

            const resp = await api(`/public/forms/register/${type}/`, {method: 'POST', body: payload, auth: false});
            document.getElementById('registerModalResult').innerHTML = `
                <div class="settings-section" style="text-align:center">
                    <div style="font-size:2.5rem">✅</div>
                    <h4 style="color:var(--success);border:none">${esc(resp.message || 'درخواست شما ثبت شد.')}</h4>
                    <p style="margin:.5rem 0">شماره پیگیری شما:</p>
                    <div style="font-size:1.6rem;font-weight:900;color:var(--accent);background:var(--bg2);padding:.75rem;border-radius:.5rem;direction:ltr">${esc(resp.tracking_code)}</div>
                    <p style="color:var(--text2);font-size:.85rem;margin-top:.75rem">این شماره را برای پیگیری وضعیت درخواست نگه دارید.</p>
                    <button class="btn btn-outline btn-sm" style="margin-top:1rem" onclick="closeRegisterModal()">بستن</button>
                </div>`;
            document.getElementById('registerModalBody').innerHTML = '';
            toast('درخواست ثبت‌نام با موفقیت ارسال شد.');
        } catch (err) {
            _showFormErrors(form, err);
            btn.disabled = false;
            btn.textContent = '🚀 ارسال درخواست ثبت‌نام';
        }
    });
}

async function trackRequest() {
    const input = document.getElementById('trackCode');
    const box = document.getElementById('trackResult');
    const code = (input.value || '').trim();
    if (!code) { toast('شماره پیگیری را وارد کنید.', 'warning'); return; }
    box.innerHTML = '<p style="color:var(--text2)">⏳ در حال جستجو...</p>';
    try {
        const r = await api(`/public/forms/track/${encodeURIComponent(code)}/`, {auth: false});
        box.innerHTML = `
            <div style="background:var(--bg2);padding:1rem;border-radius:.5rem">
                <div><strong>نوع فرم:</strong> ${esc(r.form_type)}</div>
                <div><strong>وضعیت:</strong> <span class="status-badge ${r.status === 'approved' ? 'status-active' : 'status-draft'}">${esc(r.status_label)}</span></div>
                <div><strong>تاریخ ارسال:</strong> ${esc(faTime(r.submitted_at))}</div>
                ${r.reviewed_at ? `<div><strong>تاریخ بررسی:</strong> ${esc(faTime(r.reviewed_at))}</div>` : ''}
            </div>`;
    } catch (err) {
        box.innerHTML = `<p style="color:var(--danger)">${esc(err.message)}</p>`;
    }
}

/* ============================================================
   ورود به پنل — JWT واقعی (بدون رمز ثابت)
   ============================================================ */
function showLoginScreen() {
    document.getElementById('adminPanel').classList.remove('active');
    document.getElementById('publicSite').style.display = 'none';
    document.getElementById('loginScreen').classList.add('active');
}

async function handleLogin(e) {
    e.preventDefault();
    const u = document.getElementById('loginUsername').value.trim();
    const p = document.getElementById('loginPassword').value;
    const errBox = document.getElementById('loginError');
    errBox.classList.remove('show');
    const btn = document.querySelector('#loginForm button[type=submit]');
    btn.disabled = true;
    btn.textContent = '⏳ در حال بررسی...';
    try {
        const data = await api('/auth/login/', {method: 'POST', body: {username: u, password: p}, auth: false});
        Session.set({access: data.access, refresh: data.refresh}, data.user);
        document.getElementById('loginScreen').classList.remove('active');
        document.getElementById('adminPanel').classList.add('active');
        updateAdminUserInfo();
        loadAdminPage('dashboard');
        toast('خوش آمدید، ' + (data.user.full_name || data.user.username) + '!');
    } catch (err) {
        errBox.textContent = err.message || 'نام کاربری یا رمز عبور اشتباه است';
        errBox.classList.add('show');
        setTimeout(() => errBox.classList.remove('show'), 6000);
    } finally {
        btn.disabled = false;
        btn.textContent = 'ورود به پنل';
    }
}

async function logout() {
    if (!confirm('آیا از خروج مطمئن هستید؟')) return;
    try { if (Session.tokens && Session.tokens.refresh) await api('/auth/logout/', {method: 'POST', body: {refresh: Session.tokens.refresh}}); } catch (_) { /* بی‌صدا */ }
    Session.clear();
    document.getElementById('adminPanel').classList.remove('active');
    document.getElementById('loginScreen').classList.remove('active');
    document.getElementById('publicSite').style.display = 'block';
    location.hash = '';
    renderPublicSite();
    toast('با موفقیت خارج شدید');
}

function viewSite() {
    document.getElementById('adminPanel').classList.remove('active');
    document.getElementById('loginScreen').classList.remove('active');
    document.getElementById('publicSite').style.display = 'block';
    renderPublicSite();
}
