/**
 * App.js - Main application logic, routing, and utilities
 * Updated for Django + FastAPI microservices architecture
 */

// ─── Service URLs ───
const API_PRODUCT   = 'http://localhost:8001';  // Django Product Service
const API_ANALYTICS = 'http://localhost:8006';  // FastAPI Analytics Service
const API_CHAT_SVC  = 'http://localhost:8007';  // FastAPI Chat Service

// === API Service (auto-routes to correct backend) ===
const API = {
    _resolveBase(url) {
        // Route to correct backend based on URL path
        if (url.startsWith('/api/analytics/')) return API_ANALYTICS;
        if (url.startsWith('/api/products/chat')) return API_CHAT_SVC;
        if (url.startsWith('/api/kb/')) return API_CHAT_SVC;
        return API_PRODUCT;
    },

    async get(url) {
        const base = this._resolveBase(url);
        const res = await fetch(`${base}${url}`);
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        return res.json();
    },

    async post(url, data) {
        const base = this._resolveBase(url);
        const res = await fetch(`${base}${url}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        return res.json();
    },

    async put(url, data) {
        const base = this._resolveBase(url);
        const res = await fetch(`${base}${url}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        return res.json();
    },

    async del(url) {
        const base = this._resolveBase(url);
        const res = await fetch(`${base}${url}`, { method: 'DELETE' });
        if (!res.ok) throw new Error(`API Error: ${res.status}`);
        return res.json();
    },
};

// === Router ===
const Router = {
    init() {
        window.addEventListener('hashchange', () => this.navigate());
        this.navigate();
    },

    navigate() {
        const hash = window.location.hash.slice(1) || 'dashboard';
        const pages = document.querySelectorAll('.page');
        const links = document.querySelectorAll('.nav-link');

        pages.forEach(p => p.classList.remove('active'));
        links.forEach(l => l.classList.remove('active'));

        const page = document.getElementById(`page-${hash}`);
        const link = document.querySelector(`[data-page="${hash}"]`);

        if (page) page.classList.add('active');
        if (link) link.classList.add('active');

        // Trigger page-specific load
        switch (hash) {
            case 'dashboard': Dashboard.load(); break;
            case 'chat': Chat.init(); break;
            case 'analytics': Analytics.init(); break;
            case 'kb': KB.load(); break;
        }
    },
};

// === Toast Notifications ===
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = { success: 'check-circle', error: 'alert-circle', info: 'info' };
    toast.innerHTML = `<i data-lucide="${icons[type] || 'info'}" style="width:18px;height:18px;margin-right:8px;"></i><span>${message}</span>`;

    container.appendChild(toast);
    if (typeof lucide !== 'undefined') lucide.createIcons();
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(40px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// === Utility Functions ===
function formatCurrency(amount) {
    if (amount >= 1_000_000_000) return `${(amount / 1_000_000_000).toFixed(1)} tỷ`;
    if (amount >= 1_000_000) return `${(amount / 1_000_000).toFixed(1)} tr`;
    if (amount >= 1_000) return `${(amount / 1_000).toFixed(0)}k`;
    return amount.toLocaleString('vi-VN');
}

function formatNumber(num) {
    return Number(num).toLocaleString('vi-VN');
}

function formatDate(dateStr) {
    if (!dateStr) return '--';
    const d = new Date(dateStr);
    return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function getSegmentBadgeClass(segment) {
    const map = {
        'VIP': 'badge-vip',
        'Thân thiết': 'badge-loyal',
        'Thường xuyên': 'badge-regular',
        'Mới': 'badge-new',
        'Tiềm năng rời bỏ': 'badge-atrisk',
    };
    return map[segment] || 'badge-regular';
}

function debounce(fn, delay = 300) {
    let timer;
    return function (...args) {
        clearTimeout(timer);
        timer = setTimeout(() => fn.apply(this, args), delay);
    };
}

// === Chart.js Global Config ===
if (typeof Chart !== 'undefined') {
    Chart.defaults.color = '#8888a8';
    Chart.defaults.borderColor = 'rgba(255,255,255,0.05)';
    Chart.defaults.font.family = 'Inter, sans-serif';
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.padding = 16;
}

// === Initialize ===
document.addEventListener('DOMContentLoaded', () => {
    Router.init();
});
