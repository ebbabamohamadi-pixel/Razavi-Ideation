/* ============================================================
   پنل مدیریت — همه عملیات به API واقعی متصل است (CRUD کامل)
   ============================================================ */

const ADMIN_TITLES = {
    dashboard: 'داشبورد', sections: 'مدیریت سکشن‌ها', slider: 'مدیریت اسلایدشو',
    stats: 'مدیریت آمار', prizes: 'مدیریت جوایز', jury: 'مدیریت هیئت داوران',
    faq: 'مدیریت پرسش‌های متداول', menu: 'مدیریت منوی ناوبری', media: 'کتابخانه رسانه',
    history: 'تاریخچه تغییرات', settings: 'تنظیمات سایت', preview: 'پیش‌نمایش سایت'
};

const _idCache = {};
async function findId(kind) {
    if (_idCache[kind]) return _idCache[kind];
    let list;
    if (kind === 'homePage') {
        list = resultsOf(await api('/cms/pages/?is_home=true&page_size=1'));
        if (!list.length) list = resultsOf(await api('/cms/pages/?page_size=1'));
    } else if (kind === 'heroGroup') {
        list = resultsOf(await api('/sliders/groups/?code=hero&page_size=1'));
    } else if (kind === 'mainMenu') {
        list = resultsOf(await api('/navigation/menus/?code=main&page_size=1'));
    }
    const pk = list.length ? list[0].pk || list[0].id : null;
    if (pk) _idCache[kind] = pk;
    return pk;
}

function _loading(msg = 'در حال بارگذاری...') {
    document.getElementById('adminContent').innerHTML =
        `<p style="text-align:center;color:var(--text2);padding:3rem">${msg}</p>`;
}

function _loadError(err) {
    document.getElementById('adminContent').innerHTML = `
        <div class="admin-card"><div class="admin-card-body" style="text-align:center;padding:3rem">
            <p style="color:var(--danger);font-size:1.1rem;margin-bottom:1rem">❌ ${esc(err.message)}</p>
            <button class="btn btn-sm" onclick="loadAdminPage(getCurrentPage())">🔄 تلاش مجدد</button>
        </div></div>`;
}

/* ---------- جدول عمومی CRUD (سازگار با drag&drop قبلی) ---------- */
function renderCrudTable(config, items) {
    document.getElementById('adminContent').innerHTML = `
        <div class="admin-card">
            <div class="admin-card-header">
                <h3>${config.icon} ${config.title}</h3>
                <button class="btn btn-sm" onclick="${config.addFn}()">➕ افزودن</button>
            </div>
            <div class="admin-card-body">
                ${items.length === 0 ? '<p style="text-align:center;color:var(--text2);padding:2rem">موردی وجود ندارد</p>' : `
                <table class="admin-table">
                    <thead><tr><th></th>${config.columns.map(c => `<th>${c.label}</th>`).join('')}<th>وضعیت</th><th>عملیات</th></tr></thead>
                    <tbody id="crudTableBody">
                        ${items.map(item => `
                            <tr class="draggable" data-id="${esc(item.id)}">
                                <td><span class="drag-handle">⋮⋮</span></td>
                                ${config.columns.map(c => `<td>${c.render ? c.render(item) : esc(item[c.field] || '')}</td>`).join('')}
                                <td><span class="status-badge ${item.active ? 'status-active' : 'status-inactive'}">${item.active ? 'فعال' : 'غیرفعال'}</span></td>
                                <td>
                                    <div class="action-btns">
                                        <button class="icon-btn" onclick="${config.editFn}(${esc(item.id)})" title="ویرایش">✏️</button>
                                        <button class="icon-btn" onclick="${config.toggleFn}(${esc(item.id)})" title="تغییر وضعیت">${item.active ? '🔓' : '🔒'}</button>
                                        <button class="icon-btn danger" onclick="${config.deleteFn}(${esc(item.id)})" title="حذف">🗑️</button>
                                    </div>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
                `}
            </div>
        </div>
    `;
    setupDragAndDrop(config);
}

function setupDragAndDrop(config) {
    const tbody = document.getElementById('crudTableBody');
    if (!tbody) return;
    let dragItem = null;
    tbody.querySelectorAll('tr').forEach(row => {
        row.setAttribute('draggable', true);
        row.addEventListener('dragstart', () => { dragItem = row; row.classList.add('dragging'); });
        row.addEventListener('dragend', async () => {
            row.classList.remove('dragging');
            const orderedIds = Array.from(tbody.querySelectorAll('tr')).map(r => {
                const id = r.dataset.id;
                return /^\d+$/.test(id) ? parseInt(id) : id;
            });
            try {
                await config.onReorder(orderedIds);
                toast('ترتیب ذخیره شد');
                loadAdminPage(getCurrentPage());
            } catch (err) { toast(err.message, 'error'); }
        });
        row.addEventListener('dragover', e => {
            e.preventDefault();
            const afterElement = getDragAfterElement(tbody, e.clientY);
            if (afterElement == null) tbody.appendChild(dragItem);
            else tbody.insertBefore(dragItem, afterElement);
        });
    });
}

function getDragAfterElement(container, y) {
    const elements = [...container.querySelectorAll('tr:not(.dragging)')];
    return elements.reduce((closest, child) => {
        const box = child.getBoundingClientRect();
        const offset = y - box.top - box.height / 2;
        if (offset < 0 && offset > closest.offset) return {offset, element: child};
        return closest;
    }, {offset: Number.NEGATIVE_INFINITY}).element;
}

function openModal(title, body, footer) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = body;
    document.getElementById('modalFooter').innerHTML = footer ||
        `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveModal()">💾 ذخیره</button>`;
    document.getElementById('adminModal').classList.add('active');
}
function closeModal() {
    document.getElementById('adminModal').classList.remove('active');
}
function modalError(err) {
    let msgs = esc(err.message);
    const errors = (err.data && err.data.errors) || {};
    Object.entries(errors).forEach(([k, v]) => {
        const arr = Array.isArray(v) ? v : [v];
        arr.forEach(x => msgs += `<br><b>${esc(k)}:</b> ${esc(typeof x === 'object' ? (x.message || JSON.stringify(x)) : x)}`);
    });
    const box = document.getElementById('modalError');
    if (box) { box.innerHTML = msgs; box.style.display = 'block'; }
    else toast(err.message, 'error');
}

function getCurrentPage() {
    const active = document.querySelector('.admin-menu-item.active');
    return active ? active.dataset.page : 'dashboard';
}

/* ============================================================
   داشبورد
   ============================================================ */
async function renderDashboard() {
    _loading();
    try {
        const d = await api('/dashboard/');
        const cards = [
            ['📑', d.sections.active, 'سکشن‌های فعال'],
            ['🎬', d.slides.total, 'اسلایدها'],
            ['🏆', d.awards.total, 'جوایز'],
            ['👥', d.jury.total, 'اعضای هیئت داوران'],
            ['❓', d.faq.total, 'پرسش‌های متداول'],
            ['📈', d.statistics.total, 'آمار و ارقام'],
        ];
        const history = (d.recent_activity || []).slice(0, 10);
        document.getElementById('adminContent').innerHTML = `
            <div class="dashboard-grid">
                ${cards.map(c => `<div class="dash-card"><div class="dash-card-icon">${c[0]}</div><div class="dash-card-value">${c[1]}</div><div class="dash-card-label">${c[2]}</div></div>`).join('')}
            </div>
            <div class="admin-card">
                <div class="admin-card-header"><h3>📜 آخرین فعالیت‌ها</h3></div>
                <div class="admin-card-body">
                    ${history.length === 0 ? '<p style="text-align:center;color:var(--text2);padding:2rem">هنوز فعالیتی ثبت نشده است</p>' :
                    history.map(h => `
                        <div class="history-item">
                            <div class="time">${esc(faTime(h.time))}</div>
                            <div class="action"><span class="user">${esc(h.user)}</span> — ${esc(h.action)} ${h.details ? `<small style="color:var(--text2)">(${esc(h.details)})</small>` : ''}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
            <div class="admin-card">
                <div class="admin-card-header"><h3>⚡ دسترسی سریع</h3></div>
                <div class="admin-card-body" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem">
                    <button class="btn" onclick="loadAdminPage('sections')">📑 مدیریت سکشن‌ها</button>
                    <button class="btn" onclick="loadAdminPage('slider')">🎬 مدیریت اسلایدشو</button>
                    <button class="btn" onclick="loadAdminPage('settings')">⚙️ تنظیمات سایت</button>
                    <button class="btn btn-outline" onclick="exportData()">📥 خروجی داده‌ها</button>
                </div>
            </div>
        `;
    } catch (err) { _loadError(err); }
}

/* ============================================================
   ماژول‌های محتوایی ساده: آمار / جوایز / داوران / FAQ
   ============================================================ */
const CONTENT_MODULES = {
    stats: {
        key: 'stats', endpoint: '/content/statistics/', title: 'مدیریت آمار', icon: '📈',
        columns: [
            {label: 'مقدار', render: i => `<strong style="color:var(--accent)">${esc(i.value)}</strong>`},
            {label: 'توضیح', render: i => esc(i.label)},
            {label: 'وضعیت نمایشی', render: i => i.status ? `<span style="color:var(--danger);font-weight:600">${esc(i.status)}</span>` : '—'},
        ],
        fields: [
            {k: 'value', label: 'مقدار', type: 'text', req: true},
            {k: 'label', label: 'توضیح', type: 'text', req: true},
            {k: 'status', label: 'وضعیت نمایشی (مثلاً: به پایان رسید)', type: 'text'},
        ],
        toView: s => ({id: s.id, value: s.value, label: s.label, status: s.status_text || '', active: s.is_active, order: s.sort_order}),
        toPayload: f => ({value: f.value, label: f.label, status_text: f.status || ''}),
    },
    prizes: {
        key: 'prizes', endpoint: '/content/awards/', title: 'مدیریت جوایز', icon: '🏆',
        columns: [
            {label: 'رتبه', render: i => `<strong>${esc(i.rank)}</strong>${i.special ? ' ⭐' : ''}`},
            {label: 'مبلغ', render: i => `<span style="color:var(--accent);font-weight:700">${esc(i.amount)}</span>`},
        ],
        fields: [
            {k: 'rank', label: 'رتبه', type: 'text', req: true},
            {k: 'amount', label: 'مبلغ', type: 'text', req: true},
            {k: 'special', label: 'جایزه ویژه', type: 'checkbox'},
        ],
        toView: s => ({id: s.id, rank: s.rank_title, amount: s.amount_text, special: !!s.special, active: s.is_active, order: s.sort_order}),
        toPayload: f => ({rank_title: f.rank, amount_text: f.amount, special: !!f.special}),
    },
    jury: {
        key: 'jury', endpoint: '/content/jury/', title: 'مدیریت هیئت داوران', icon: '👥',
        columns: [
            {label: 'تصویر', render: i => i.photo_url ? `<img src="${esc(i.photo_url)}" style="width:44px;height:44px;border-radius:50%;object-fit:cover">` : '<span style="color:var(--text2)">—</span>'},
            {label: 'نام', render: i => `<strong>${esc(i.name)}</strong>`},
            {label: 'تخصص', render: i => esc(i.specialty || '—')},
            {label: 'سمت', render: i => esc(i.role)},
        ],
        fields: [
            {k: 'name', label: 'نام و نام خانوادگی', type: 'text', req: true},
            {k: 'role', label: 'عنوان و سمت', type: 'text', req: true},
            {k: 'specialty', label: 'تخصص و حوزه فعالیت', type: 'text'},
            {k: 'bio', label: 'معرفی و رزومه کوتاه', type: 'textarea'},
            {k: 'photo', label: 'تصویر داور', type: 'image'},
        ],
        toView: s => ({id: s.id, name: s.full_name, role: s.role_title, specialty: s.specialty || '', bio: s.bio,
                       photo: s.photo || '', photo_url: s.photo_url || '', active: s.is_active, order: s.sort_order}),
        toPayload: f => ({full_name: f.name, role_title: f.role, specialty: f.specialty || '',
                          bio: f.bio || '', photo: f.photo || null}),
    },
    faq: {
        key: 'faq', endpoint: '/content/faq/', title: 'مدیریت پرسش‌های متداول', icon: '❓',
        columns: [
            {label: 'پرسش', render: i => `<strong>${esc(i.question.length > 50 ? i.question.substring(0, 50) + '...' : i.question)}</strong>`},
            {label: 'پاسخ', render: i => esc(i.answer.substring(0, 60) + (i.answer.length > 60 ? '...' : ''))},
        ],
        fields: [
            {k: 'question', label: 'پرسش', type: 'text', req: true},
            {k: 'answer', label: 'پاسخ', type: 'textarea', req: true},
        ],
        toView: s => ({id: s.id, question: s.question, answer: s.answer, active: s.is_active, order: s.sort_order}),
        toPayload: f => ({question: f.question, answer: f.answer}),
    },
};

async function loadModuleList(mod) {
    const results = resultsOf(await api(mod.endpoint + '?page_size=100'));
    return results.map(mod.toView);
}

function renderModuleAdmin(mod, items) {
    renderCrudTable({
        title: mod.title, icon: mod.icon,
        addFn: `addModuleItem('${mod.key}')`, editFn: `editModuleItem`,
        toggleFn: `toggleModuleItem('${mod.key}',`, deleteFn: `deleteModuleItem('${mod.key}',`,
        onReorder: ids => api(mod.endpoint + 'reorder/', {method: 'POST', body: {ordered_ids: ids}}),
        columns: mod.columns,
    }, items.sort((a, b) => (a.order || 0) - (b.order || 0)));
}

async function renderContentModule(modKey) {
    const mod = CONTENT_MODULES[modKey];
    _loading();
    try {
        renderModuleAdmin(mod, await loadModuleList(mod));
    } catch (err) { _loadError(err); }
}

function _moduleFormFields(mod, item = {}) {
    return mod.fields.map(f => {
        const v = item[f.k] != null ? item[f.k] : '';
        if (f.type === 'checkbox') {
            return `<div class="form-group"><label style="display:flex;align-items:center;gap:.5rem"><input type="checkbox" id="mf_${f.k}" ${v ? 'checked' : ''}> ${f.label}</label></div>`;
        }
        if (f.type === 'textarea') {
            return `<div class="form-group"><label>${f.label}${f.req ? ' *' : ''}</label><textarea class="form-control" id="mf_${f.k}" rows="3">${esc(v)}</textarea></div>`;
        }
        if (f.type === 'image') {
            const preview = v ? `<img src="${esc(item[f.k + '_url'] || v)}" style="width:88px;height:88px;border-radius:50%;object-fit:cover;border:2px solid var(--border);display:block;margin:0 auto .5rem">` : '';
            return `<div class="form-group"><label>${f.label}</label>
                ${preview}
                <div class="file-upload-wrapper">
                    <input type="file" id="mf_${f.k}" accept="image/jpeg,image/png,image/webp" data-current="${esc(v)}">
                    <p style="color:var(--text2);font-size:.85rem">📷 برای انتخاب تصویر کلیک کنید (JPG، PNG، WebP — حداکثر 5MB)<br><small>تصویر در کتابخانه رسانه بارگذاری و به رکورد متصل می‌شود</small></p>
                </div></div>`;
        }
        return `<div class="form-group"><label>${f.label}${f.req ? ' *' : ''}</label><input type="text" class="form-control" id="mf_${f.k}" value="${esc(v)}"></div>`;
    }).join('');
}

/** بارگذاری فایل تصویر در کتابخانه رسانه و بازگرداندن شناسه MediaFile */
async function _uploadImageField(inputEl) {
    if (!inputEl || !inputEl.files || !inputEl.files[0]) {
        return inputEl && inputEl.dataset.current ? Number(inputEl.dataset.current) || null : null;
    }
    const f = inputEl.files[0];
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(f.type)) {
        throw new ApiError('فرمت تصویر مجاز نیست؛ فقط JPG، PNG یا WebP.', 400);
    }
    if (f.size > 5 * 1024 * 1024) {
        throw new ApiError('حجم تصویر نباید بیشتر از ۵ مگابایت باشد.', 400);
    }
    const fd = new FormData();
    fd.append('file', f);
    fd.append('title', f.name);
    const created = await api('/media/files/', {method: 'POST', form: fd});
    return created.id || created.pk || null;
}

function _readModuleForm(mod) {
    const out = {};
    let valid = true;
    mod.fields.forEach(f => {
        const elx = document.getElementById('mf_' + f.k);
        if (!elx) return;
        if (f.type === 'image') { out[f.k] = elx; return; } // بعداً به‌صورت async بارگذاری می‌شود
        out[f.k] = f.type === 'checkbox' ? elx.checked : elx.value.trim();
        if (f.req && (out[f.k] === '' || out[f.k] === false)) valid = false;
    });
    return valid ? out : null;
}

async function addModuleItem(modKey) {
    const mod = CONTENT_MODULES[modKey];
    openModal('افزودن — ' + mod.title, `
        <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
        ${_moduleFormFields(mod)}
    `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button>
        <button class="btn" onclick="saveNewModuleItem('${modKey}')">💾 ذخیره</button>`);
}

async function saveNewModuleItem(modKey) {
    const mod = CONTENT_MODULES[modKey];
    const fields = _readModuleForm(mod);
    if (!fields) { toast('لطفاً فیلدهای الزامی را پر کنید.', 'error'); return; }
    try {
        // فیلدهای تصویر: بارگذاری در کتابخانه رسانه و اتصال شناسه فایل
        for (const f of mod.fields.filter(x => x.type === 'image')) {
            if (fields[f.k] instanceof HTMLInputElement) {
                const mediaId = await _uploadImageField(fields[f.k]);
                fields[f.k] = mediaId;
            }
        }
        const existing = await loadModuleList(mod);
        await api(mod.endpoint, {
            method: 'POST',
            body: {...mod.toPayload(fields), status: 'published', is_active: true, sort_order: existing.length + 1},
        });
        closeModal();
        toast('مورد جدید افزوده شد');
        loadAdminPage(getCurrentPage());
    } catch (err) { modalError(err); }
}

async function editModuleItem(id) {
    const modKey = getCurrentPage();
    const mod = CONTENT_MODULES[modKey];
    if (!mod) return;
    try {
        const obj = (resultsOf(await api(mod.endpoint + id + '/')));
        const item = mod.toView(obj);
        openModal('ویرایش — ' + mod.title, `
            <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            ${_moduleFormFields(mod, item)}
        `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button>
            <button class="btn" onclick="saveModuleItemEdit(${id})">💾 ذخیره</button>`);
    } catch (err) { toast(err.message, 'error'); }
}

async function saveModuleItemEdit(id) {
    const mod = CONTENT_MODULES[getCurrentPage()];
    if (!mod) return;
    const fields = _readModuleForm(mod);
    if (!fields) { toast('لطفاً فیلدهای الزامی را پر کنید.', 'error'); return; }
    try {
        for (const f of mod.fields.filter(x => x.type === 'image')) {
            if (fields[f.k] instanceof HTMLInputElement) {
                const mediaId = await _uploadImageField(fields[f.k]);
                fields[f.k] = mediaId;
            }
        }
        await api(mod.endpoint + id + '/', {method: 'PATCH', body: mod.toPayload(fields)});
        closeModal();
        toast('ذخیره شد');
        loadAdminPage(getCurrentPage());
    } catch (err) { modalError(err); }
}

async function toggleModuleItem(modKey, id) {
    const mod = CONTENT_MODULES[modKey];
    try {
        await api(mod.endpoint + id + '/toggle/', {method: 'POST'});
        toast('وضعیت تغییر کرد');
        loadAdminPage(getCurrentPage());
    } catch (err) { toast(err.message, 'error'); }
}

async function deleteModuleItem(modKey, id) {
    if (!confirm('آیا از حذف مطمئن هستید؟')) return;
    const mod = CONTENT_MODULES[modKey];
    try {
        await api(mod.endpoint + id + '/', {method: 'DELETE'});
        toast('حذف شد', 'warning');
        loadAdminPage(getCurrentPage());
    } catch (err) { toast(err.message, 'error'); }
}

/* ============================================================
   سکشن‌ها — CRUD کامل + آیتم‌های هر نوع
   ============================================================ */
const SECTION_TYPE_LABELS = {
    'text-blocks': 'متن‌های چندگانه', 'content-list': 'لیست محتوا', 'timeline': 'جدول زمانی',
    'documents': 'اسناد و نقشه‌ها',
    'prizes': 'جوایز', 'jury': 'هیئت داوران', 'faq': 'پرسش‌های متداول',
};

async function renderSectionsAdmin() {
    _loading();
    try {
        const pageId = await findId('homePage');
        if (!pageId) throw new ApiError('هیچ صفحه‌ای یافت نشد؛ ابتدا داده اولیه را seed کنید.', 404);
        const results = resultsOf(await api('/cms/sections/?page=' + pageId + '&page_size=100'));
        const items = results.map(s => ({
            id: s.id, id2: s.slug || '', title: s.title, type: s.section_type,
            typeLabel: SECTION_TYPE_LABELS[s.section_type] || s.section_type,
            active: s.is_active, order: s.sort_order, itemsCount: s.items_count,
        }));
        renderCrudTable({
            title: 'مدیریت سکشن‌ها', icon: '📑',
            addFn: 'addSection', editFn: 'editSection',
            toggleFn: 'toggleSection(', deleteFn: 'deleteSection(',
            onReorder: ids => api('/cms/sections/reorder/', {method: 'POST', body: {ordered_ids: ids}}),
            columns: [
                {label: 'عنوان', render: i => `<strong>${esc(i.title)}</strong>`},
                {label: 'شناسه', render: i => `<code style="background:var(--bg2);padding:.2rem .5rem;border-radius:.25rem">#${esc(i.id2 || '')}</code>`},
                {label: 'نوع', render: i => `<span class="status-badge status-draft">${esc(i.typeLabel)}</span>`},
                {label: 'آیتم‌ها', render: i => esc(i.itemsCount)},
            ],
        }, items.sort((a, b) => (a.order || 0) - (b.order || 0)));
    } catch (err) { _loadError(err); }
}

async function toggleSection(pk) {
    try {
        await api('/cms/sections/' + pk + '/toggle/', {method: 'POST'});
        toast('وضعیت تغییر کرد');
        loadAdminPage('sections');
    } catch (err) { toast(err.message, 'error'); }
}

async function deleteSection(pk) {
    if (!confirm('آیا از حذف این سکشن و همه آیتم‌های آن مطمئن هستید؟')) return;
    try {
        await api('/cms/sections/' + pk + '/', {method: 'DELETE'});
        toast('سکشن حذف شد', 'warning');
        loadAdminPage('sections');
    } catch (err) { toast(err.message, 'error'); }
}

async function addSection() {
    openModal('افزودن سکشن', `
        <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
        <div class="form-group"><label>شناسه (ID — لنگر منو) *</label><input type="text" class="form-control" id="secId" placeholder="gallery"></div>
        <div class="form-group"><label>عنوان *</label><input type="text" class="form-control" id="secTitle"></div>
        <div class="form-group"><label>نوع *</label>
            <select class="form-control" id="secType">
                <option value="text-blocks">متن‌های چندگانه</option>
                <option value="content-list">لیست محتوا</option>
                <option value="timeline">جدول زمانی</option>
                <option value="documents">اسناد و نقشه‌ها (فایل)</option>
            </select>
        </div>
    `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveNewSection()">💾 ذخیره</button>`);
}

async function saveNewSection() {
    const id = document.getElementById('secId').value.trim();
    const title = document.getElementById('secTitle').value.trim();
    const type = document.getElementById('secType').value;
    if (!id || !title) { toast('لطفاً همه فیلدها را پر کنید.', 'error'); return; }
    try {
        const pageId = await findId('homePage');
        const created = await api('/cms/sections/', {
            method: 'POST',
            body: {page: pageId, slug: id, title, section_type: type, is_active: true},
        });
        // محتوای پیش‌فرض برای شروع ویرایش
        const secPk = created.id;
        if (type === 'text-blocks') {
            await api(`/cms/sections/${secPk}/items/`, {method: 'POST', body: {title: 'عنوان جدید', body_text: 'متن جدید'}});
        } else if (type === 'content-list') {
            await api('/cms/sections/' + secPk + '/', {method: 'PATCH', body: {settings: {heading: ''}}});
            await api(`/cms/sections/${secPk}/items/`, {method: 'POST', body: {title: 'مورد جدید', body_text: 'توضیحات'}});
        } else if (type === 'timeline') {
            await api(`/cms/sections/${secPk}/items/`, {method: 'POST', body: {title: 'تاریخ', description: 'توضیحات'}});
        } else if (type === 'documents') {
            await api(`/cms/sections/${secPk}/items/`, {method: 'POST', body: {title: 'سند جدید', link_url: '#'}});
        }
        closeModal();
        toast('سکشن افزوده شد');
        loadAdminPage('sections');
    } catch (err) { modalError(err); }
}

async function editSection(pk) {
    try {
        const sec = await api('/cms/sections/' + pk + '/');
        let contentEditor = '';
        const secType = sec.section_type;
        const items = (sec.items || []).slice().sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));

        if (secType === 'text-blocks') {
            contentEditor = items.map(it => `
                <div style="background:var(--bg2);padding:1rem;border-radius:.5rem;margin-bottom:.75rem">
                    <input type="text" class="form-control" value="${esc(it.title)}" onchange="saveSecItem(${it.id},'title',this.value)" style="margin-bottom:.5rem">
                    <textarea class="form-control" onchange="saveSecItem(${it.id},'body_text',this.value)">${esc(it.body_text)}</textarea>
                    <button class="btn btn-sm btn-danger" style="margin-top:.5rem" onclick="removeSecItem(${it.id})">🗑️ حذف</button>
                </div>
            `).join('') + `<button class="btn btn-sm btn-outline" onclick="addSecItem(${pk},'text')">➕ افزودن بلوک</button>`;
        } else if (secType === 'content-list') {
            contentEditor = `<div class="form-group"><label>عنوان اصلی</label><input type="text" class="form-control" value="${esc((sec.settings || {}).heading || '')}" onchange="saveSecHeading(${pk},this.value)"></div>` +
                items.map(it => `
                    <div style="background:var(--bg2);padding:1rem;border-radius:.5rem;margin-bottom:.75rem">
                        <input type="text" class="form-control" value="${esc(it.title)}" onchange="saveSecItem(${it.id},'title',this.value)" style="margin-bottom:.5rem">
                        <textarea class="form-control" onchange="saveSecItem(${it.id},'body_text',this.value)">${esc(it.body_text)}</textarea>
                        <button class="btn btn-sm btn-danger" style="margin-top:.5rem" onclick="removeSecItem(${it.id})">🗑️ حذف</button>
                    </div>
                `).join('') + `<button class="btn btn-sm btn-outline" onclick="addSecItem(${pk},'text')">➕ افزودن</button>`;
        } else if (secType === 'timeline') {
            contentEditor = items.map(it => `
                <div style="background:var(--bg2);padding:1rem;border-radius:.5rem;margin-bottom:.75rem">
                    <input type="text" class="form-control" value="${esc(it.title)}" onchange="saveSecItem(${it.id},'title',this.value)" style="margin-bottom:.5rem">
                    <input type="text" class="form-control" value="${esc(it.description)}" onchange="saveSecItem(${it.id},'description',this.value)">
                    <button class="btn btn-sm btn-danger" style="margin-top:.5rem" onclick="removeSecItem(${it.id})">🗑️ حذف</button>
                </div>
            `).join('') + `<button class="btn btn-sm btn-outline" onclick="addSecItem(${pk},'timeline')">➕ افزودن</button>`;
        } else if (secType === 'documents') {
            contentEditor = items.map(it => `
                <div style="background:var(--bg2);padding:1rem;border-radius:.5rem;margin-bottom:.75rem">
                    <input type="text" class="form-control" value="${esc(it.title)}" onchange="saveSecItem(${it.id},'title',this.value)" style="margin-bottom:.5rem" placeholder="عنوان سند">
                    <input type="text" class="form-control" value="${esc(it.link_url)}" onchange="saveSecItem(${it.id},'link_url',this.value)" placeholder="آدرس لینک یا فایل (برای فایل واقعی از کتابخانه رسانه + اتصال در ادمین جنگو)" dir="ltr">
                    <button class="btn btn-sm btn-danger" style="margin-top:.5rem" onclick="removeSecItem(${it.id})">🗑️ حذف</button>
                </div>
            `).join('') + `<button class="btn btn-sm btn-outline" onclick="addSecItem(${pk},'document')">➕ افزودن سند</button>` +
            `<p style="color:var(--text2);font-size:.8rem;margin-top:.75rem">💡 برای اتصال فایل واقعی (PDF/نقشه): فایل را در «رسانه» بارگذاری کنید و از ادمین جنگو (سکشن‌ها) به فیلد «فایل پیوست» آیتم وصل کنید؛ لینک خالی '#' یعنی سند هنوز پیوست نشده است.</p>`;
        } else {
            contentEditor = '<p style="color:var(--text2)">این نوع سکشن در سرور مدیریت می‌شود؛ از ماژول مربوطه استفاده کنید.</p>';
        }
        openModal(`ویرایش: ${sec.title}`, `
            <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            <div class="form-group"><label>عنوان</label><input type="text" class="form-control" id="editSecTitle" value="${esc(sec.title)}"></div>
            ${contentEditor}
        `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveSectionEdit(${pk})">💾 ذخیره و بستن</button>`);
    } catch (err) { toast(err.message, 'error'); }
}

async function saveSecItem(itemId, field, value) {
    try {
        await api('/cms/items/' + itemId + '/', {method: 'PATCH', body: {[field]: value}});
    } catch (err) { toast(err.message, 'error'); }
}

async function saveSecHeading(pk, value) {
    try {
        const sec = await api('/cms/sections/' + pk + '/');
        const settings = {...(sec.settings || {}), heading: value};
        await api('/cms/sections/' + pk + '/', {method: 'PATCH', body: {settings}});
    } catch (err) { toast(err.message, 'error'); }
}

async function addSecItem(pk, kind) {
    try {
        const body = kind === 'timeline' ? {title: 'تاریخ', description: 'توضیحات'}
            : kind === 'document' ? {title: 'سند جدید', link_url: '#'}
            : {title: 'عنوان جدید', body_text: 'متن جدید'};
        await api(`/cms/sections/${pk}/items/`, {method: 'POST', body});
        editSection(pk);
    } catch (err) { modalError(err); }
}

async function removeSecItem(itemId) {
    if (!confirm('حذف این آیتم؟')) return;
    try {
        await api('/cms/items/' + itemId + '/', {method: 'DELETE'});
        const modal = document.getElementById('adminModal');
        const pkMatch = document.getElementById('modalFooter').innerHTML.match(/saveSectionEdit\((\d+)\)/);
        if (modal.classList.contains('active') && pkMatch) editSection(parseInt(pkMatch[1]));
    } catch (err) { toast(err.message, 'error'); }
}

async function saveSectionEdit(pk) {
    const title = document.getElementById('editSecTitle').value.trim();
    if (!title) { toast('عنوان نمی‌تواند خالی باشد.', 'error'); return; }
    try {
        await api('/cms/sections/' + pk + '/', {method: 'PATCH', body: {title}});
        closeModal();
        toast('ذخیره شد');
        loadAdminPage('sections');
    } catch (err) { modalError(err); }
}

/* ============================================================
   اسلایدشو
   ============================================================ */
async function renderSliderAdmin() {
    _loading();
    try {
        const groupId = await findId('heroGroup');
        if (!groupId) throw new ApiError('گروه اسلایدشو «hero» یافت نشد؛ داده اولیه را seed کنید.', 404);
        const results = resultsOf(await api('/sliders/slides/?group=' + groupId + '&page_size=100'));
        const items = results.map(s => ({
            id: s.id, badge: s.badge, title: s.title, subtitle: s.subtitle,
            image: s.image_desktop_url || s.external_image_url || s.cover_image_url || '',
            active: s.is_active, order: s.sort_order,
        }));
        renderCrudTable({
            title: 'مدیریت اسلایدشو', icon: '🎬',
            addFn: 'addSlide', editFn: 'editSlide',
            toggleFn: 'toggleSlide(', deleteFn: 'deleteSlide(',
            onReorder: ids => api('/sliders/slides/reorder/', {method: 'POST', body: {ordered_ids: ids}}),
            columns: [
                {label: 'تصویر', render: i => i.image ? `<img src="${esc(i.image)}" style="width:80px;height:50px;object-fit:cover;border-radius:.25rem">` : '—'},
                {label: 'عنوان', render: i => `<strong>${esc(String(i.title || '').replace(/<br>/g, ' ').substring(0, 40))}${String(i.title || '').length > 40 ? '...' : ''}</strong>`},
                {label: 'نشان', render: i => esc(i.badge)},
            ],
        }, items.sort((a, b) => (a.order || 0) - (b.order || 0)));
    } catch (err) { _loadError(err); }
}

function _slideFormFields(sl = {}) {
    return `
        <div class="form-group"><label>نشان (Badge)</label><input type="text" class="form-control" id="slBadge" value="${esc(sl.badge || '')}"></div>
        <div class="form-group"><label>عنوان</label><textarea class="form-control" id="slTitle" rows="2">${esc(sl.title || '')}</textarea></div>
        <div class="form-group"><label>توضیحات</label><textarea class="form-control" id="slSubtitle" rows="2">${esc(sl.subtitle || '')}</textarea></div>
        <div class="form-group"><label>آدرس تصویر</label><input type="url" class="form-control" id="slImage" placeholder="https://..." value="${esc(sl.image || '')}">
        <small style="color:var(--text2)">آدرس تصویر از کتابخانه رسانه یا منابع بیرونی</small></div>`;
}

async function addSlide() {
    openModal('افزودن اسلاید', `
        <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
        ${_slideFormFields()}
    `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveNewSlide()">💾 ذخیره</button>`);
}

async function saveNewSlide() {
    try {
        const groupId = await findId('heroGroup');
        const existing = resultsOf(await api('/sliders/slides/?group=' + groupId + '&page_size=100'));
        await api('/sliders/slides/', {
            method: 'POST',
            body: {
                group: groupId,
                badge: document.getElementById('slBadge').value,
                title: document.getElementById('slTitle').value,
                subtitle: document.getElementById('slSubtitle').value,
                external_image_url: document.getElementById('slImage').value,
                button1_text: 'ثبت‌نام در مسابقه', button1_link: '#register', button1_style: 'primary',
                is_active: true, sort_order: existing.length + 1,
            },
        });
        closeModal();
        toast('اسلاید افزوده شد');
        loadAdminPage('slider');
    } catch (err) { modalError(err); }
}

async function editSlide(id) {
    try {
        const s = await api('/sliders/slides/' + id + '/');
        openModal('ویرایش اسلاید', `
            <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            ${_slideFormFields({badge: s.badge, title: s.title, subtitle: s.subtitle,
                image: s.image_desktop_url || s.external_image_url || s.cover_image_url || ''})}
        `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveSlideEdit(${id})">💾 ذخیره</button>`);
    } catch (err) { toast(err.message, 'error'); }
}

async function saveSlideEdit(id) {
    try {
        const img = document.getElementById('slImage').value.trim();
        const body = {
            badge: document.getElementById('slBadge').value,
            title: document.getElementById('slTitle').value,
            subtitle: document.getElementById('slSubtitle').value,
        };
        if (img) body.external_image_url = img;
        await api('/sliders/slides/' + id + '/', {method: 'PATCH', body});
        closeModal();
        toast('اسلاید ذخیره شد');
        loadAdminPage('slider');
    } catch (err) { modalError(err); }
}

async function toggleSlide(id) {
    try {
        await api('/sliders/slides/' + id + '/toggle/', {method: 'POST'});
        toast('وضعیت تغییر کرد');
        loadAdminPage('slider');
    } catch (err) { toast(err.message, 'error'); }
}

async function deleteSlide(id) {
    if (!confirm('آیا از حذف مطمئن هستید؟')) return;
    try {
        await api('/sliders/slides/' + id + '/', {method: 'DELETE'});
        toast('اسلاید حذف شد', 'warning');
        loadAdminPage('slider');
    } catch (err) { toast(err.message, 'error'); }
}

/* ============================================================
   منو
   ============================================================ */
async function renderMenuAdmin() {
    _loading();
    try {
        const menuId = await findId('mainMenu');
        if (!menuId) throw new ApiError('منوی «main» یافت نشد؛ داده اولیه را seed کنید.', 404);
        const results = resultsOf(await api('/navigation/items/?menu=' + menuId + '&page_size=100'));
        const items = results.map(m => ({
            id: m.id, anchor: m.anchor || m.url || '', label: m.title, icon: m.icon,
            active: m.is_active, order: m.sort_order,
        }));
        renderCrudTable({
            title: 'مدیریت منوی ناوبری', icon: '🧭',
            addFn: 'addMenuItem', editFn: 'editMenuItem',
            toggleFn: 'toggleMenuItem(', deleteFn: 'deleteMenuItem(',
            onReorder: ids => api('/navigation/items/reorder/', {method: 'POST', body: {ordered_ids: ids}}),
            columns: [
                {label: 'آیکون', render: i => `<span style="font-size:1.5rem">${esc(i.icon)}</span>`},
                {label: 'عنوان', render: i => `<strong>${esc(i.label)}</strong>`},
                {label: 'شناسه مقصد', render: i => `<code style="background:var(--bg2);padding:.2rem .5rem;border-radius:.25rem">#${esc(i.anchor)}</code>`},
            ],
        }, items.sort((a, b) => (a.order || 0) - (b.order || 0)));
    } catch (err) { _loadError(err); }
}

async function addMenuItem() {
    openModal('افزودن آیتم منو', `
        <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
        <div class="form-group"><label>عنوان *</label><input type="text" class="form-control" id="mnLabel"></div>
        <div class="form-group"><label>شناسه مقصد (لنگر سکشن) *</label><input type="text" class="form-control" id="mnId" placeholder="gallery"></div>
        <div class="form-group"><label>آیکون (ایموجی)</label><input type="text" class="form-control" id="mnIcon" value="📌" maxlength="2"></div>
    `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveNewMenuItem()">💾 ذخیره</button>`);
}

async function saveNewMenuItem() {
    const label = document.getElementById('mnLabel').value.trim();
    const anchor = document.getElementById('mnId').value.trim();
    const icon = document.getElementById('mnIcon').value;
    if (!label || !anchor) { toast('عنوان و شناسه مقصد الزامی است.', 'error'); return; }
    try {
        const menuId = await findId('mainMenu');
        const existing = resultsOf(await api('/navigation/items/?menu=' + menuId + '&page_size=100'));
        await api('/navigation/items/', {
            method: 'POST',
            body: {menu: menuId, title: label, anchor, icon, is_active: true, sort_order: existing.length + 1},
        });
        closeModal();
        toast('آیتم افزوده شد');
        loadAdminPage('menu');
    } catch (err) { modalError(err); }
}

async function editMenuItem(pk) {
    try {
        const m = await api('/navigation/items/' + pk + '/');
        openModal('ویرایش آیتم منو', `
            <div id="modalError" style="color:var(--danger);font-size:.875rem;margin-bottom:.75rem;display:none"></div>
            <div class="form-group"><label>عنوان *</label><input type="text" class="form-control" id="edMnLabel" value="${esc(m.title)}"></div>
            <div class="form-group"><label>شناسه مقصد *</label><input type="text" class="form-control" id="edMnId" value="${esc(m.anchor || '')}"></div>
            <div class="form-group"><label>آیکون</label><input type="text" class="form-control" id="edMnIcon" value="${esc(m.icon)}" maxlength="2"></div>
        `, `<button class="btn btn-outline" onclick="closeModal()">انصراف</button><button class="btn" onclick="saveMenuItemEdit(${pk})">💾 ذخیره</button>`);
    } catch (err) { toast(err.message, 'error'); }
}

async function saveMenuItemEdit(pk) {
    const title = document.getElementById('edMnLabel').value.trim();
    const anchor = document.getElementById('edMnId').value.trim();
    const icon = document.getElementById('edMnIcon').value;
    if (!title || !anchor) { toast('عنوان و شناسه مقصد الزامی است.', 'error'); return; }
    try {
        await api('/navigation/items/' + pk + '/', {method: 'PATCH', body: {title, anchor, icon}});
        closeModal();
        toast('ذخیره شد');
        loadAdminPage('menu');
    } catch (err) { modalError(err); }
}

async function toggleMenuItem(pk) {
    try {
        await api('/navigation/items/' + pk + '/toggle/', {method: 'POST'});
        toast('وضعیت تغییر کرد');
        loadAdminPage('menu');
    } catch (err) { toast(err.message, 'error'); }
}

async function deleteMenuItem(pk) {
    if (!confirm('آیا از حذف مطمئن هستید؟')) return;
    try {
        await api('/navigation/items/' + pk + '/', {method: 'DELETE'});
        toast('حذف شد', 'warning');
        loadAdminPage('menu');
    } catch (err) { toast(err.message, 'error'); }
}

/* ============================================================
   کتابخانه رسانه — آپلود واقعی + حذف امن + کپی آدرس
   ============================================================ */
async function renderMediaAdmin() {
    _loading();
    try {
        const results = resultsOf(await api('/media/files/?page_size=100'));
        const mediaIcons = {image: '🖼️', video: '🎬', audio: '🎵', document: '📄', archive: '🗜️', other: '📦'};
        document.getElementById('adminContent').innerHTML = `
            <div class="admin-card">
                <div class="admin-card-header">
                    <h3>🖼️ کتابخانه رسانه (${results.length})</h3>
                    <label class="btn btn-sm" style="cursor:pointer">
                        ➕ بارگذاری
                        <input type="file" multiple accept="image/*,.pdf,.doc,.docx,.mp4,.webm,.zip" style="display:none" onchange="handleMediaUpload(event)">
                    </label>
                </div>
                <div class="admin-card-body">
                    ${results.length === 0 ? '<p style="text-align:center;color:var(--text2);padding:2rem">هنوز فایلی بارگذاری نشده است</p>' : `
                    <div class="media-grid">
                        ${results.map(m => `
                            <div class="media-item" title="کلیک: کپی آدرس فایل">
                                ${(m.media_type === 'image' && (m.thumbnail_url || m.file_url))
                                    ? `<img src="${esc(m.thumbnail_url || m.file_url)}" alt="${esc(m.title)}">`
                                    : `<div style="display:flex;align-items:center;justify-content:center;height:100%;font-size:2.5rem">${mediaIcons[m.media_type] || '📦'}</div>`}
                                <div class="media-item-overlay">
                                    <span>${esc(m.title || m.original_filename)} (${esc(m.human_size || '')})</span>
                                    <button class="icon-btn danger" style="position:absolute;top:6px;left:6px" onclick="deleteMedia(${m.id},event)" title="حذف">🗑️</button>
                                </div>
                            </div>
                        `).join('')}
                    </div>
                    <p style="color:var(--text2);font-size:.85rem;margin-top:1rem">💡 برای استفاده از تصویر در اسلایدشو، روی فایل کلیک کنید تا آدرس آن کپی شود؛ سپس در فرم اسلاید بچسبانید.</p>`}
                </div>
            </div>
        `;
        document.querySelectorAll('.media-item').forEach(item => {
            item.addEventListener('click', e => {
                if (e.target.closest('button')) return;
                const img = item.querySelector('img');
                const src = img ? img.src : '';
                if (src && navigator.clipboard) {
                    navigator.clipboard.writeText(src).then(() => toast('آدرس فایل کپی شد'));
                }
            });
        });
    } catch (err) { _loadError(err); }
}

async function handleMediaUpload(e) {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;
    toast(`در حال بارگذاری ${files.length} فایل...`, 'warning');
    let ok = 0, fail = 0;
    for (const f of files) {
        const fd = new FormData();
        fd.append('file', f);
        fd.append('title', f.name);
        try {
            await api('/media/files/', {method: 'POST', form: fd});
            ok++;
        } catch (err) {
            fail++;
            toast('«' + f.name + '»: ' + err.message, 'error');
        }
    }
    if (ok) toast(ok + ' فایل بارگذاری شد');
    renderMediaAdmin();
}

async function deleteMedia(id, ev) {
    ev.stopPropagation();
    if (!confirm('آیا از حذف این فایل مطمئن هستید؟')) return;
    try {
        await api('/media/files/' + id + '/', {method: 'DELETE'});
        toast('فایل حذف شد', 'warning');
        renderMediaAdmin();
    } catch (err) {
        if (err.status === 409) {
            if (confirm('این فایل در حال استفاده است و حذف امن انجام نشد.\n' + err.message + '\n\nحذف اجباری؟')) {
                try {
                    await api('/media/files/' + id + '/?force=true', {method: 'DELETE'});
                    toast('فایل با حذف اجباری پاک شد', 'warning');
                    renderMediaAdmin();
                } catch (err2) { toast(err2.message, 'error'); }
            }
        } else toast(err.message, 'error');
    }
}

/* ============================================================
   تاریخچه تغییرات — از API واقعی
   ============================================================ */
async function renderHistory() {
    _loading();
    try {
        const results = resultsOf(await api('/audit/logs/?page_size=100'));
        document.getElementById('adminContent').innerHTML = `
            <div class="admin-card">
                <div class="admin-card-header">
                    <h3>📜 تاریخچه تغییرات (${results.length} مورد اخیر)</h3>
                    <button class="btn btn-sm btn-danger" onclick="clearHistory()">🗑️ پاک کردن</button>
                </div>
                <div class="admin-card-body">
                    ${results.length === 0 ? '<p style="text-align:center;color:var(--text2);padding:2rem">تاریخچه‌ای وجود ندارد</p>' :
                    results.map(h => `
                        <div class="history-item">
                            <div class="time">${esc(faTime(h.created_at))}</div>
                            <div class="action"><span class="user">${esc(h.user_display)}</span> — ${esc(h.action_label)} ${h.object_repr ? `<small style="color:var(--text2);display:block;margin-top:.25rem">${esc(h.object_repr)}</small>` : ''}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (err) { _loadError(err); }
}

async function clearHistory() {
    if (!confirm('پاک کردن تاریخچه؟ (فقط مدیر ارشد)')) return;
    try {
        await api('/audit/logs/clear/', {method: 'POST', body: {keep_last: 100}});
        toast('تاریخچه پاکسازی شد', 'warning');
        renderHistory();
    } catch (err) { toast(err.message, 'error'); }
}

/* ============================================================
   تنظیمات سایت — خواندن و ذخیره در سرور
   ============================================================ */
const SETTINGS_MAP = {
    siteName: 'site_name', tagline: 'tagline', email: 'email',
    primaryColor: 'primary_color', secondaryColor: 'secondary_color',
    ctaTitle: 'cta_title', ctaText: 'cta_text', ctaBtn: 'cta_btn_text',
    footerOrg: 'footer_org', footerCo: 'footer_co', footerCopy: 'footer_copy',
};

async function renderSettings() {
    _loading();
    try {
        const s = await api('/settings/site/');
        document.getElementById('adminContent').innerHTML = `
            <div class="settings-section">
                <h4>🌐 اطلاعات عمومی</h4>
                <div class="form-row">
                    <div class="form-group"><label>نام سایت</label><input type="text" class="form-control" id="stSiteName" value="${esc(s.site_name || '')}"></div>
                    <div class="form-group"><label>شعار</label><input type="text" class="form-control" id="stTagline" value="${esc(s.tagline || '')}"></div>
                </div>
                <div class="form-group"><label>ایمیل</label><input type="email" class="form-control" id="stEmail" value="${esc(s.email || '')}"></div>
            </div>
            <div class="settings-section">
                <h4>🎨 رنگ‌بندی</h4>
                <div class="form-row">
                    <div class="form-group">
                        <label>رنگ اصلی</label>
                        <div class="color-picker-group">
                            <input type="color" class="color-picker" id="stPrimaryColor" value="${esc(s.primary_color || '#087F78')}">
                            <input type="text" class="form-control" id="stPrimaryColorText" value="${esc(s.primary_color || '#087F78')}" style="flex:1">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>رنگ فرعی</label>
                        <div class="color-picker-group">
                            <input type="color" class="color-picker" id="stSecondaryColor" value="${esc(s.secondary_color || '#b45309')}">
                            <input type="text" class="form-control" id="stSecondaryColorText" value="${esc(s.secondary_color || '#b45309')}" style="flex:1">
                        </div>
                    </div>
                </div>
            </div>
            <div class="settings-section">
                <h4>📝 بخش CTA</h4>
                <div class="form-group"><label>عنوان</label><input type="text" class="form-control" id="stCtaTitle" value="${esc(s.cta_title || '')}"></div>
                <div class="form-group"><label>متن</label><textarea class="form-control" id="stCtaText" rows="3">${esc(s.cta_text || '')}</textarea></div>
                <div class="form-group"><label>متن دکمه</label><input type="text" class="form-control" id="stCtaBtn" value="${esc(s.cta_btn_text || '')}"></div>
            </div>
            <div class="settings-section">
                <h4>🦶 فوتر</h4>
                <div class="form-group"><label>سازمان</label><input type="text" class="form-control" id="stFooterOrg" value="${esc(s.footer_org || '')}"></div>
                <div class="form-group"><label>همکاری</label><input type="text" class="form-control" id="stFooterCo" value="${esc(s.footer_co || '')}"></div>
                <div class="form-group"><label>کپی‌رایت</label><input type="text" class="form-control" id="stFooterCopy" value="${esc(s.footer_copy || '')}"></div>
            </div>
            <div style="display:flex;gap:.75rem">
                <button class="btn" onclick="saveSettings()">💾 ذخیره</button>
                <button class="btn btn-outline" onclick="resetSettings()">🔄 بازگردانی ذخیره‌شده</button>
            </div>
        `;
        const bindPair = (colorId, textId) => {
            document.getElementById(colorId).addEventListener('input', e => document.getElementById(textId).value = e.target.value);
            document.getElementById(textId).addEventListener('input', e => document.getElementById(colorId).value = e.target.value);
        };
        bindPair('stPrimaryColor', 'stPrimaryColorText');
        bindPair('stSecondaryColor', 'stSecondaryColorText');
    } catch (err) { _loadError(err); }
}

async function saveSettings() {
    const payload = {};
    Object.entries(SETTINGS_MAP).forEach(([fe, be]) => {
        const elx = document.getElementById('st' + fe.charAt(0).toUpperCase() + fe.slice(1));
        if (elx) payload[be] = elx.value;
    });
    try {
        await api('/settings/site/', {method: 'PATCH', body: payload});
        Object.assign(SITE.settings, {
            siteName: payload.site_name, tagline: payload.tagline, email: payload.email,
            primaryColor: payload.primary_color, secondaryColor: payload.secondary_color,
            ctaTitle: payload.cta_title, ctaText: payload.cta_text, ctaBtn: payload.cta_btn_text,
            footerOrg: payload.footer_org, footerCo: payload.footer_co, footerCopy: payload.footer_copy,
        });
        document.documentElement.style.setProperty('--accent', payload.primary_color || '#087F78');
        document.documentElement.style.setProperty('--accent3', payload.secondary_color || '#b45309');
        renderPublicSite();
        toast('تنظیمات ذخیره شد');
    } catch (err) {
        toast(err.message, 'error');
    }
}

async function resetSettings() {
    if (!confirm('بازگردانی مقادیر ذخیره‌شده در سرور؟')) return;
    renderSettings();
    toast('مقادیر ذخیره‌شده بازیابی شد', 'warning');
}

/* ============================================================
   پیش‌نمایش / خروجی / ذخیره
   ============================================================ */
function renderPreview() {
    document.getElementById('adminContent').innerHTML = `
        <div class="admin-card">
            <div class="admin-card-header"><h3>👁️ پیش‌نمایش سایت</h3></div>
            <div class="admin-card-body">
                <p style="color:var(--text2);margin-bottom:1rem">برای مشاهده سایت، از دکمه «مشاهده سایت» در پایین منوی کناری استفاده کنید.</p>
                <button class="btn" onclick="viewSite()">🌐 باز کردن سایت</button>
            </div>
        </div>
    `;
}

async function saveAll() {
    try {
        await loadSiteBundle();
        renderPublicSite();
        toast('همه تغییرات در سرور ذخیره شده است ✅');
    } catch (err) { toast('بروزرسانی داده‌ها: ' + err.message, 'error'); }
}

async function exportData() {
    try {
        const data = await api('/export/site/');
        const blob = new Blob([JSON.stringify(data, null, 2)], {type: 'application/json'});
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `cms-backup-${Date.now()}.json`;
        a.click();
        URL.revokeObjectURL(url);
        toast('فایل خروجی دانلود شد');
    } catch (err) { toast(err.message, 'error'); }
}

function updateAdminUserInfo() {
    const u = Session.user || {};
    const avatar = document.querySelector('.admin-avatar');
    const info = document.querySelector('.admin-user-info');
    if (avatar) avatar.textContent = (u.username || 'م').charAt(0).toUpperCase();
    if (info) {
        info.innerHTML = `<strong>${esc(u.full_name || u.username || 'کاربر')}</strong>
            <small>${esc(u.username || '')}${u.role_label ? ' — ' + esc(u.role_label) : ''}</small>`;
    }
}

/* ============================================================
   دیسپچر صفحات مدیریت
   ============================================================ */
async function loadAdminPage(page) {
    document.getElementById('pageTitle').textContent = ADMIN_TITLES[page] || 'داشبورد';
    const renderers = {
        dashboard: renderDashboard, sections: renderSectionsAdmin, slider: renderSliderAdmin,
        stats: () => renderContentModule('stats'), prizes: () => renderContentModule('prizes'),
        jury: () => renderContentModule('jury'), faq: () => renderContentModule('faq'),
        menu: renderMenuAdmin, media: renderMediaAdmin,
        history: renderHistory, settings: renderSettings, preview: renderPreview,
    };
    (renderers[page] || renderDashboard)();
}
