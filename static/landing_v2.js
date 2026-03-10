// ══════════════════════════════════════════════════════════
//  PRECISE — LANDING AUTH LOGIC  (v200 — Telegram-First)
//  Eng ishonchli yo'l: Telegram WebApp → auto-login
//  Browser orqali: username/password (o'qituvchilar/adminlar)
// ══════════════════════════════════════════════════════════

let currentLang = localStorage.getItem('prec_lang') || 'uz';
let selectedRole = 'student';

// ── Language UI ────────────────────────────────────────────────────────────────
const T = {
    uz: {
        login_title: "Tizimga kirish",
        tg_login_btn: "🚀 Telegram orqali kirish",
        tg_login_hint: "Bot orqali ro'yxatdan o'tganlar uchun",
        or_text: "yoki o'qituvchi/admin uchun",
        username_pl: "Username (teacher_XXXXXXX)",
        password_pl: "Parol",
        login_btn: "Kirish",
        no_account: "Hisobingiz yo'qmi?",
        register_via_bot: "Botdan ro'yxatdan o'ting",
        loading: "Kirish...",
        tg_loading: "Telegram orqali kirilmoqda...",
        err_fill: "Barcha maydonlarni to'ldiring!",
        err_server: "Server bilan aloqa uzildi!",
        err_not_found: "Foydalanuvchi topilmadi. Bot orqali ro'yxatdan o'ting.",
        err_wrong_pw: "Parol noto'g'ri",
        err_not_approved: "Hisobingiz hali tasdiqlanmagan. Tasdiqlash xabarini kuting.",
    },
    en: {
        login_title: "Login",
        tg_login_btn: "🚀 Login via Telegram",
        tg_login_hint: "For users registered via Bot",
        or_text: "or for teachers/admins",
        username_pl: "Username (teacher_XXXXXXX)",
        password_pl: "Password",
        login_btn: "Login",
        no_account: "No account?",
        register_via_bot: "Register via Bot",
        loading: "Logging in...",
        tg_loading: "Logging in via Telegram...",
        err_fill: "Please fill all fields!",
        err_server: "Server connection failed!",
        err_not_found: "User not found. Register via Bot.",
        err_wrong_pw: "Wrong password",
        err_not_approved: "Your account is not approved yet.",
    }
};

function t(key) { return (T[currentLang] || T.uz)[key] || key; }

// ── Language switcher ──────────────────────────────────────────────────────────
const ls = document.getElementById('langSwitch');
if (ls) {
    ls.value = currentLang;
    ls.addEventListener('change', (e) => {
        currentLang = e.target.value;
        localStorage.setItem('prec_lang', currentLang);
        refreshModalText();
    });
}

function refreshModalText() {
    const el = (id) => document.getElementById(id);
    if (el('modalTitle')) el('modalTitle').textContent = t('login_title');
    if (el('tgLoginBtn')) el('tgLoginBtn').innerHTML = t('tg_login_btn');
    if (el('tgLoginHint')) el('tgLoginHint').textContent = t('tg_login_hint');
    if (el('orText')) el('orText').textContent = t('or_text');
    if (el('loginEmail')) el('loginEmail').placeholder = t('username_pl');
    if (el('loginPassword')) el('loginPassword').placeholder = t('password_pl');
    if (el('btnText')) el('btnText').textContent = t('login_btn');
}

// ── Role selection ─────────────────────────────────────────────────────────────
function selectRole(role) {
    selectedRole = role;
    ['roleTeacher', 'roleStudent'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.remove('active');
    });
    const target = role === 'teacher' ? 'roleTeacher' : 'roleStudent';
    const el = document.getElementById(target);
    if (el) el.classList.add('active');
}

// ── Modal open / close ─────────────────────────────────────────────────────────
function openLoginModal() {
    const modal = document.getElementById('loginModal');
    if (!modal) return;
    modal.classList.remove('hidden');
    modal.classList.add('flex');
    document.body.style.overflow = 'hidden';
    selectRole('student');
    refreshModalText();
}

function closeLoginModal() {
    const modal = document.getElementById('loginModal');
    if (!modal) return;
    modal.classList.add('hidden');
    modal.classList.remove('flex');
    document.body.style.overflow = 'auto';
}

// Close on outside click
document.addEventListener('click', (e) => {
    if (e.target && e.target.id === 'loginModal') closeLoginModal();
});

// ══════════════════════════════════════════════════════════
//  METHOD 1: TELEGRAM WEBAPP AUTO-LOGIN (most reliable)
//  Works when user opens the site via Telegram bot button
// ══════════════════════════════════════════════════════════
async function checkTelegramLogin() {
    const tg = window.Telegram?.WebApp;
    if (!tg || !tg.initDataUnsafe?.user) return false;

    const tgUser = tg.initDataUnsafe.user;
    tg.expand();
    tg.setHeaderColor('#080818');

    // Show loading overlay
    showTgLoader(tgUser.first_name);

    try {
        const res = await fetch('/api/auth/telegram_login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                telegram_id: tgUser.id,
                username: tgUser.username || '',
                first_name: tgUser.first_name || '',
                last_name: tgUser.last_name || ''
            })
        });

        const data = await res.json();
        if (res.ok && data.access_token) {
            localStorage.setItem('precise_token', data.access_token);
            localStorage.setItem('role', data.role);
            localStorage.setItem('full_name', data.full_name || tgUser.first_name);
            // Small delay for UX then redirect
            setTimeout(() => { window.location.href = '/static/dashboard.html'; }, 600);
            return true;
        } else {
            hideTgLoader();
            if (data.detail && data.detail.includes('tasdiqlanmagan')) {
                showNotice('⏳ ' + (data.detail || t('err_not_approved')), 'warning');
            }
        }
    } catch (e) {
        hideTgLoader();
        console.error('[TG-LOGIN] Error:', e);
    }
    return false;
}

function showTgLoader(name) {
    // Create full-screen loader
    const loader = document.createElement('div');
    loader.id = 'tgLoader';
    loader.style.cssText = `
        position:fixed;inset:0;background:#080818;z-index:9999;
        display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;
    `;
    loader.innerHTML = `
        <div style="width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,#7C3AED,#06B6D4);
            display:flex;align-items:center;justify-content:center;font-size:28px;animation:pulse 1.5s infinite;">🚀</div>
        <div style="font-family:Outfit,sans-serif;font-size:18px;font-weight:700;color:white;">
            Xush kelibsiz, <span style="color:#a78bfa">${name}</span>!
        </div>
        <div style="font-size:13px;color:rgba(255,255,255,0.4);">Platformaga kirilmoqda...</div>
        <div style="width:200px;height:3px;background:rgba(255,255,255,0.1);border-radius:10px;overflow:hidden;">
            <div style="width:0;height:100%;background:linear-gradient(90deg,#7C3AED,#06B6D4);border-radius:10px;
                animation:loadBar 1.2s ease-out forwards;"></div>
        </div>
        <style>
            @keyframes loadBar { to { width: 100%; } }
            @keyframes pulse { 0%,100%{transform:scale(1)} 50%{transform:scale(1.1)} }
        </style>
    `;
    document.body.appendChild(loader);
}

function hideTgLoader() {
    const l = document.getElementById('tgLoader');
    if (l) l.remove();
}

// ══════════════════════════════════════════════════════════
//  METHOD 2: MANUAL LOGIN (for teachers with credentials)
// ══════════════════════════════════════════════════════════
async function handleAuth() {
    const email = document.getElementById('loginEmail')?.value?.trim();
    const password = document.getElementById('loginPassword')?.value?.trim();
    const btnText = document.getElementById('btnText');
    const spinner = document.getElementById('btnSpinner');
    const btn = document.getElementById('loginSubmitBtn');

    if (!email || !password) {
        showNotice(t('err_fill'), 'error');
        return;
    }

    // Lock UI
    if (btnText) { btnText.style.opacity = '0.4'; btnText.textContent = t('loading'); }
    if (spinner) spinner.classList.remove('hidden');
    if (btn) btn.disabled = true;

    try {
        const form = new URLSearchParams();
        form.append('username', email);
        form.append('password', password);

        const res = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: form
        });

        const data = await res.json();

        if (res.ok && data.access_token) {
            localStorage.setItem('precise_token', data.access_token);
            localStorage.setItem('role', data.role);
            localStorage.setItem('full_name', data.full_name || '');
            showNotice('✅ Kirish muvaffaqiyatli!', 'success');
            setTimeout(() => { window.location.href = '/static/dashboard.html'; }, 500);
        } else {
            const msg = data.detail || t('err_server');
            showNotice('❌ ' + msg, 'error');
            resetAuthBtn();
        }
    } catch (e) {
        console.error('[LOGIN] Error:', e);
        showNotice('❌ ' + t('err_server'), 'error');
        resetAuthBtn();
    }
}

function resetAuthBtn() {
    const btnText = document.getElementById('btnText');
    const spinner = document.getElementById('btnSpinner');
    const btn = document.getElementById('loginSubmitBtn');
    if (btnText) { btnText.style.opacity = '1'; btnText.textContent = t('login_btn'); }
    if (spinner) spinner.classList.add('hidden');
    if (btn) btn.disabled = false;
}

// ══════════════════════════════════════════════════════════
//  METHOD 3: TELEGRAM LOGIN BUTTON (for browser users)
//  Opens bot in new tab — user clicks WebApp button there
// ══════════════════════════════════════════════════════════
function loginViaTelegram() {
    // Open the bot — the bot will send a WebApp button
    window.open('https://t.me/FlowSafeGarant_bot', '_blank');
    // Show instructions
    showNotice('📱 Botda "Platformaga kirish" tugmasini bosing!', 'info');
}

// ── Notice helper ──────────────────────────────────────────────────────────────
function showNotice(msg, type = 'info') {
    const colors = { error: '#ef4444', success: '#22c55e', warning: '#f59e0b', info: '#7C3AED' };
    const n = document.createElement('div');
    n.style.cssText = `
        position:fixed;top:20px;left:50%;transform:translateX(-50%);
        background:${colors[type] || colors.info};color:white;
        padding:12px 20px;border-radius:12px;font-size:13px;font-weight:700;
        font-family:Outfit,sans-serif;z-index:9999;box-shadow:0 8px 30px rgba(0,0,0,0.4);
        max-width:90vw;text-align:center;transition:opacity 0.3s;
    `;
    n.textContent = msg;
    document.body.appendChild(n);
    setTimeout(() => { n.style.opacity = '0'; setTimeout(() => n.remove(), 300); }, 3500);
}

// ── Auto-redirect if already logged in ────────────────────────────────────────
function checkExistingSession() {
    // We always show the Login button as requested, but we can also show Dashboard if token exists
    const token = localStorage.getItem('precise_token');
    const dashBtn = document.getElementById('dashboardBtn');
    const loginBtn = document.getElementById('navLoginBtn');

    if (!token) {
        if (dashBtn) dashBtn.classList.add('hidden');
        if (loginBtn) loginBtn.classList.remove('hidden');
        return;
    }

    // Verify token
    fetch('/api/users/me', { headers: { Authorization: `Bearer ${token}` } })
        .then(async r => {
            if (r.ok) {
                // Show BOTH or just Dashboard? User specifically said "dashboard emas hisobga kirish tugmasi bolsin"
                // This implies they prefer the Login button or want it available.
                // Let's keep Login button and ADD Dashboard link.
                if (dashBtn) dashBtn.classList.remove('hidden');
                // We keep navLoginBtn visible if they want to switch or see it.
            } else {
                if (dashBtn) dashBtn.classList.add('hidden');
                localStorage.removeItem('precise_token');
            }
        })
        .catch(() => { });
}

// ── PWA Installation ──────────────────────────────────────────────────────────
let deferredPrompt;
window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    // Show install button if it exists
    const installBtn = document.getElementById('installAppBtn');
    if (installBtn) installBtn.style.display = 'flex';
});

function installApp() {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then((choiceResult) => {
        if (choiceResult.outcome === 'accepted') {
            console.log('User accepted the PWA prompt');
        }
        deferredPrompt = null;
    });
}

// ── Init ───────────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', async () => {
    refreshModalText();
    // 1. First, try Telegram WebApp auto-login
    const tgOk = await checkTelegramLogin();
    if (!tgOk) {
        // 2. Check if user already has a valid session
        checkExistingSession();
    }
});
