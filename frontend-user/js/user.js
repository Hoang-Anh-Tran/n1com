/**
 * user.js — ShopAI User Frontend Logic
 * Integrated with Django Microservices: User (8000), Product (8001), AI (8006/8007)
 */

/* ── Config ─────────────────────────────────────────────── */
const API_PRODUCT = 'http://localhost:8001';
const API_USER = 'http://localhost:8000';
const API_STAFF = 'http://localhost:8000';
const API_ANALYTICS = 'http://localhost:8006';
const API_CHAT = 'http://localhost:8007';
const API_ORDER = 'http://localhost:8003';

const CATEGORIES_DATA = {
    y_te: { name: 'Y tế & Dược phẩm', icon: 'heart-pulse', lucide: 'heart-pulse', color: '#22c55e', desc: 'Thuốc, thiết bị y tế, thực phẩm chức năng' },
    dien_tu: { name: 'Điện tử & Công nghệ', icon: 'cpu', lucide: 'cpu', color: '#3b82f6', desc: 'Laptop, điện thoại, máy tính bảng, phụ kiện' },
    thoi_trang: { name: 'Thời trang & Trang sức', icon: 'shirt', lucide: 'shirt', color: '#ec4899', desc: 'Quần áo, giày dép, trang sức, phụ kiện' },
    do_choi: { name: 'Đồ chơi & Trẻ em', icon: 'toy-brick', lucide: 'toy-brick', color: '#f59e0b', desc: 'Đồ chơi, sách thiếu nhi, đồ dùng học tập' },
    nha_cua: { name: 'Nhà cửa & Nội thất', icon: 'home', lucide: 'home', color: '#8b5cf6', desc: 'Nội thất, đồ gia dụng, trang trí nhà' },
    the_thao: { name: 'Thể thao & Outdoor', icon: 'activity', lucide: 'activity', color: '#f97316', desc: 'Dụng cụ thể thao, gym, hoạt động ngoài trời' },
    sach: { name: 'Sách & Văn phòng phẩm', icon: 'book-open', lucide: 'book-open', color: '#06b6d4', desc: 'Sách, bút, sổ, dụng cụ học tập' },
    lam_dep: { name: 'Làm đẹp & Skincare', icon: 'sparkles', lucide: 'sparkles', color: '#e11d48', desc: 'Mỹ phẩm, skincare, chăm sóc cá nhân' },
    thuc_pham: { name: 'Thực phẩm & Đồ uống', icon: 'utensils', lucide: 'utensils', color: '#84cc16', desc: 'Thực phẩm sạch, đồ uống, gia vị, hữu cơ' },
    o_to: { name: 'Ô tô & Xe máy', icon: 'car', lucide: 'car', color: '#64748b', desc: 'Phụ tùng, phụ kiện xe, chăm sóc xe' },
};

// Global state for real products
let ALL_PRODUCTS = [];

/* ── Utils ───────────────────────────────────────────────── */
function fmt(n) {
    return new Intl.NumberFormat('vi-VN').format(n) + '₫';
}

function showToast(msg, type = 'info') {
    const c = document.getElementById('toast-container');
    const t = document.createElement('div');
    t.className = `toast ${type}`;
    const icons = { success: 'check-circle', error: 'alert-circle', info: 'info' };
    t.innerHTML = `<i data-lucide="${icons[type] || 'info'}" style="width:18px;height:18px;margin-right:8px;"></i> <span>${msg}</span>`;
    c.appendChild(t);
    if (typeof lucide !== 'undefined') lucide.createIcons();
    setTimeout(() => { t.style.opacity = '0'; t.style.transform = 'translateX(20px)'; t.style.transition = '0.3s'; setTimeout(() => t.remove(), 300); }, 3000);
}

async function apiCall(base, url, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (Auth && Auth.token) {
        options.headers['Authorization'] = 'Bearer ' + Auth.token;
    }
    if (body) options.body = JSON.stringify(body);

    try {
        const res = await fetch(base + url, options);
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'API Error');
        return data;
    } catch (err) {
        console.error(`[API ERROR] ${url}`, err);
        throw err;
    }
}

/* ── Page Router ─────────────────────────────────────────── */
const Page = {
    show(id) {
        document.querySelectorAll('.user-page').forEach(p => p.classList.remove('active'));
        const pg = document.getElementById('page-' + id);
        if (pg) { pg.classList.add('active'); window.scrollTo(0, 0); }
        if (id === 'shop') Shop.load();
        if (id === 'orders') Orders.load();
        if (id === 'profile') Profile.load();
        if (id === 'wishlist') Wishlist.load();
    },
    showCategory(cat) {
        Shop.setCategory(cat);
        this.show('shop');
    }
};

/* ── Auth ────────────────────────────────────────────────── */
const Auth = {
    user: null,
    async init() {
        const savedToken = localStorage.getItem('shopai_token');
        if (savedToken) this.token = savedToken;
        
        const saved = localStorage.getItem('shopai_user');
        if (saved) {
            this.user = JSON.parse(saved);

            // Fetch fresh data if token exists
            if (this.token) {
                try {
                    const fresh = await apiCall(API_USER, '/users/me/');
                    this.user = { ...this.user, ...fresh };
                    // Ensure customer_id exists for legacy AI compat
                    if (!this.user.customer_id) this.user.customer_id = `CUST-${this.user.id.toString().padStart(4, '0')}`;
                    localStorage.setItem('shopai_user', JSON.stringify(this.user));
                } catch (e) { console.warn('Could not refresh user profile on init', e); }
            }

            // Auto-heal: if customer_id missing (from old registration bug), fetch it
            if (this.user && !this.user.customer_id && this.user.role === 'customer') {
                try {
                    console.log('[Auth] Attempting to heal missing customer_id...');
                    const stats = await apiCall(API_ANALYTICS, `/api/analytics/customers/search?q=${this.user.email}`);
                    const found = stats.results.find(u => u.email === this.user.email);
                    if (found) {
                        this.user.customer_id = found.customer_id;
                        localStorage.setItem('shopai_user', JSON.stringify(this.user));
                        console.log('[Auth] User session healed with ID:', found.customer_id);
                    }
                } catch (e) {
                    console.warn('[Auth] Post-registration heal failed:', e);
                }
            }

            this._updateUI();
        }
    },
    _updateUI() {
        const u = this.user;
        document.getElementById('btn-login').style.display = u ? 'none' : 'flex';
        document.getElementById('user-menu').style.display = u ? 'flex' : 'none';
        if (u) {
            document.getElementById('user-dropdown-name').textContent = u.name;
            document.getElementById('user-dropdown-email').textContent = u.email;

            // Show Admin UI if staff
            if (u.role === 'staff') {
                document.body.classList.add('admin-mode');
            } else {
                document.body.classList.remove('admin-mode');
            }
        }
    },
    async login(email, password) {
        try {
            const data = await apiCall(API_USER, '/api/user/login', 'POST', { email, password });
            this.user = data.user;
            if (data.tokens) {
                this.token = data.tokens.access;
                localStorage.setItem('shopai_token', this.token);
            }
            localStorage.setItem('shopai_user', JSON.stringify(this.user));
            this._updateUI();
            return { ok: true };
        } catch (err) {
            return { ok: false, msg: err.message };
        }
    },
    async register(name, email, phone, password) {
        try {
            const data = await apiCall(API_USER, '/api/user/register', 'POST', { name, email, phone, password });
            this.user = data.user;
            if (data.tokens) {
                this.token = data.tokens.access;
                localStorage.setItem('shopai_token', this.token);
            }
            localStorage.setItem('shopai_user', JSON.stringify(this.user));
            this._updateUI();
            return { ok: true };
        } catch (err) {
            return { ok: false, msg: err.message };
        }
    },
    async staffLogin(email, password) {
        try {
            // Staff Service on Port 8006
            const data = await apiCall(API_STAFF, '/api/staff/login', 'POST', { email, password });
            this.user = data.user;
            localStorage.setItem('shopai_user', JSON.stringify(this.user));
            this._updateUI();
            return { ok: true };
        } catch (err) {
            return { ok: false, msg: err.message };
        }
    },
    logout() {
        this.user = null;
        this.token = null;
        localStorage.removeItem('shopai_user');
        localStorage.removeItem('shopai_token');
        document.body.classList.remove('admin-mode');
        this._updateUI();
        Page.show('home');
        showToast('Đã đăng xuất', 'info');
    }
};

/* ── Auth UI ─────────────────────────────────────────────── */
const AuthUI = {
    open() { document.getElementById('auth-modal').style.display = 'flex'; },
    close() { document.getElementById('auth-modal').style.display = 'none'; },
    showTab(tab) {
        document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
        document.getElementById('tab-' + tab).classList.add('active');
        document.getElementById('form-' + tab).classList.add('active');
    },
    async login() {
        const email = document.getElementById('login-email').value.trim();
        const pass = document.getElementById('login-password').value;
        const result = await Auth.login(email, pass);
        if (result.ok) {
            this.close();
            showToast('Đăng nhập thành công! Chào ' + Auth.user.name, 'success');
        } else {
            document.getElementById('login-error').textContent = '⚠️ ' + result.msg;
        }
    },
    async register() {
        const result = await Auth.register(
            document.getElementById('reg-name').value.trim(),
            document.getElementById('reg-email').value.trim(),
            document.getElementById('reg-phone').value.trim(),
            document.getElementById('reg-password').value,
        );
        if (result.ok) {
            this.close();
            showToast('Đăng ký thành công! Chào ' + Auth.user.name + ' 🎉', 'success');
        } else {
            document.getElementById('register-error').textContent = '⚠️ ' + result.msg;
        }
    },
    staffLogin() {
        document.getElementById('auth-modal').style.display = 'none';
        document.getElementById('staff-modal').style.display = 'flex';
    },
    async staffLoginSubmit() {
        const email = document.getElementById('staff-id').value.trim();
        const pass = document.getElementById('staff-password').value;
        const result = await Auth.staffLogin(email, pass);
        if (result.ok) {
            document.getElementById('staff-modal').style.display = 'none';
            showToast('Đăng nhập Admin thành công! Hệ thống đã kích hoạt quyền quản trị.', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            document.getElementById('staff-error').textContent = '⚠️ ' + result.msg;
        }
    },
    logout() { Auth.logout(); }
};

/* ── Products Core ───────────────────────────────────────── */
const Products = {
    async fetchAll() {
        try {
            // Get from Product Service
            const data = await apiCall(API_PRODUCT, '/api/products/?limit=200');
            ALL_PRODUCTS = data.products;
            console.log(`[DB] Loaded ${ALL_PRODUCTS.length} products from Django API`);
            return ALL_PRODUCTS;
        } catch (err) {
            showToast('Không thể tải sản phẩm từ server', 'error');
            return [];
        }
    }
};

/* ── Cart ────────────────────────────────────────────────── */
const Cart = {
    items: [],
    init() {
        const saved = localStorage.getItem('shopai_cart');
        if (saved) this.items = JSON.parse(saved);
        this._updateUI();
    },
    _save() { localStorage.setItem('shopai_cart', JSON.stringify(this.items)); },
    _updateUI() {
        const total = this.items.reduce((s, i) => s + i.qty, 0);
        ['nav-cart-count', 'cart-count-badge'].forEach(id => {
            const el = document.getElementById(id);
            if (el) { el.textContent = total; el.style.display = total > 0 ? 'flex' : 'none'; }
        });
        this._renderItems();
    },
    _renderItems() {
        const container = document.getElementById('cart-items');
        const footer = document.getElementById('cart-footer');
        if (!container) return;
        if (this.items.length === 0) {
            container.innerHTML = '<div class="cart-empty"><i data-lucide="shopping-bag" style="width:48px;height:48px;color:var(--text-muted);margin-bottom:12px;"></i><p>Giỏ hàng trống</p><small>Thêm sản phẩm để bắt đầu mua sắm</small></div>';
            footer.style.display = 'none';
            if (typeof lucide !== 'undefined') lucide.createIcons();
            return;
        }
        const totalAmt = this.items.reduce((s, i) => s + i.price * i.qty, 0);
        container.innerHTML = this.items.map((item, idx) => `
            <div class="cart-item">
                <div class="cart-item-img">
                    <i data-lucide="${item.icon && item.icon.length > 2 ? item.icon : 'package'}" style="width:24px;height:24px;"></i>
                </div>
                <div>
                    <div class="cart-item-name">${item.name}</div>
                    <div class="cart-item-cat"><i data-lucide="${CATEGORIES_DATA[item.category]?.lucide || 'package'}" style="width:12px;height:12px;display:inline-block;vertical-align:middle;margin-right:4px;"></i> ${CATEGORIES_DATA[item.category]?.name || ''}</div>
                    <div class="cart-item-price">${fmt(item.price)}</div>
                </div>
                <div class="cart-item-qty">
                    <button class="qty-btn" onclick="Cart.decrease(${idx})">−</button>
                    <span class="qty-num">${item.qty}</span>
                    <button class="qty-btn" onclick="Cart.increase(${idx})">+</button>
                </div>
            </div>
        `).join('');
        document.getElementById('cart-total-amount').textContent = fmt(totalAmt);
        footer.style.display = 'block';
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },
    add(product) {
        const idx = this.items.findIndex(i => i.product_id === product.product_id);
        if (idx > -1) { this.items[idx].qty++; }
        else { this.items.push({ ...product, qty: 1 }); }
        this._save(); this._updateUI();
        showToast(`Đã thêm "${product.name.substring(0, 30)}..." vào giỏ`, 'success');

        // Show AI Recommendations in cart
        this._loadAIRecommendations(product);
    },
    async _loadAIRecommendations(addedProduct) {
        if (!Auth.user || !Auth.user.customer_id) return;
        try {
            // Predict what to buy next based on customer history
            const res = await apiCall(API_ANALYTICS, `/api/analytics/customer/${Auth.user.customer_id}`);
            if (res.prediction && res.prediction.next_items && res.prediction.next_items.length > 0) {
                const recs = res.prediction.next_items.slice(0, 3).map(p => p.product_id);
                const recProducts = ALL_PRODUCTS.filter(p => recs.includes(p.product_id) && p.product_id !== addedProduct.product_id);

                if (recProducts.length > 0) {
                    const container = document.getElementById('cart-items');
                    const aiBox = document.createElement('div');
                    aiBox.innerHTML = `
                        <div style="margin-top:20px; padding:12px; background:var(--primary-light); border-radius:var(--radius);">
                            <div style="font-size:0.85rem; font-weight:700; color:var(--primary); margin-bottom:8px;">✨ AI Gợi ý mua kèm (Dựa trên giỏ hàng)</div>
                            ${recProducts.map(p => `
                                <div style="display:flex; justify-content:space-between; align-items:center; background:var(--bg); padding:8px; border-radius:6px; margin-bottom:4px; font-size:0.8rem;">
                                    <div style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis; width:150px;">${p.name}</div>
                                    <div style="color:var(--primary); font-weight:700;">${fmt(p.price)}</div>
                                    <button style="background:var(--primary); color:white; border:none; border-radius:4px; cursor:pointer; padding:4px 8px;" onclick="Cart.add(${JSON.stringify(p).replace(/"/g, '&quot;')})">+</button>
                                </div>
                            `).join('')}
                        </div>
                    `;
                    container.appendChild(aiBox);
                }
            }
        } catch (e) {
            console.error('AI Suggestion error', e);
        }
    },
    increase(idx) { this.items[idx].qty++; this._save(); this._updateUI(); },
    decrease(idx) {
        this.items[idx].qty--;
        if (this.items[idx].qty <= 0) this.items.splice(idx, 1);
        this._save(); this._updateUI();
    },
    open() {
        document.getElementById('cart-drawer').classList.add('open');
        document.getElementById('cart-overlay').classList.add('show');
    },
    close() {
        document.getElementById('cart-drawer').classList.remove('open');
        document.getElementById('cart-overlay').classList.remove('show');
    },
    async checkout() {
        if (!Auth.user) {
            this.close();
            AuthUI.open();
            showToast('Vui lòng đăng nhập để thanh toán', 'info');
            return;
        }

        // Safety check for customer_id
        if (!Auth.user.customer_id) {
            showToast('⚠️ Phiên đăng nhập bị lỗi (thiếu ID). Đang thử khắc phục...', 'info');
            await Auth.init(); // Try to heal
            if (!Auth.user.customer_id) {
                showToast('❌ Không thể xác định ID người dùng. Vui lòng Đăng xuất và Đăng nhập lại.', 'error');
                return;
            }
        }

        // Close cart drawer and open checkout modal
        this.close();
        CheckoutUI.open();
    }
};

/* ── Checkout UI ─────────────────────────────────────────── */
const SHIPPING_FEES = { standard: 0, express: 30000, sameday: 55000 };
const SHIPPING_LABELS = { standard: 'Giao hàng tiêu chuẩn (3-5 ngày)', express: 'Giao hàng nhanh (1-2 ngày)', sameday: 'Giao trong ngày (2-4 giờ)' };
const PAYMENT_LABELS = { cod: 'Thanh toán khi nhận hàng (COD)', bank: 'Chuyển khoản ngân hàng', card: 'Thẻ tín dụng / Ghi nợ', momo: 'Ví MoMo', zalopay: 'ZaloPay' };

const CheckoutUI = {
    currentStep: 1,

    open() {
        this.currentStep = 1;
        document.getElementById('checkout-error').textContent = '';

        // Pre-fill user info if available
        if (Auth.user) {
            const nameEl = document.getElementById('checkout-name');
            const phoneEl = document.getElementById('checkout-phone');
            if (nameEl && !nameEl.value) nameEl.value = Auth.user.name || '';
            if (phoneEl && !phoneEl.value) phoneEl.value = Auth.user.phone || '';
        }

        this._updateSteps();
        this._initRadioHandlers();
        document.getElementById('checkout-modal').style.display = 'flex';
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    close() {
        document.getElementById('checkout-modal').style.display = 'none';
    },

    _initRadioHandlers() {
        // Shipping method selection
        document.querySelectorAll('.shipping-option').forEach(opt => {
            opt.addEventListener('click', () => {
                document.querySelectorAll('.shipping-option').forEach(o => o.classList.remove('active'));
                opt.classList.add('active');
                opt.querySelector('input[type="radio"]').checked = true;
            });
        });

        // Payment method selection
        document.querySelectorAll('.payment-option').forEach(opt => {
            opt.addEventListener('click', () => {
                document.querySelectorAll('.payment-option').forEach(o => o.classList.remove('active'));
                opt.classList.add('active');
                opt.querySelector('input[type="radio"]').checked = true;
            });
        });
    },

    _updateSteps() {
        // Update step indicators
        document.querySelectorAll('.checkout-step').forEach(el => {
            const step = parseInt(el.dataset.step);
            el.classList.remove('active', 'completed');
            if (step === this.currentStep) el.classList.add('active');
            else if (step < this.currentStep) el.classList.add('completed');
        });

        // Update step lines
        const lines = document.querySelectorAll('.step-line');
        lines.forEach((line, idx) => {
            line.classList.toggle('active', idx < this.currentStep - 1);
        });

        // Show/hide panels
        document.querySelectorAll('.checkout-panel').forEach(p => p.classList.remove('active'));
        const panel = document.getElementById('checkout-step-' + this.currentStep);
        if (panel) panel.classList.add('active');
    },

    goStep(step) {
        const errEl = document.getElementById('checkout-error');
        errEl.textContent = '';

        // Validate step 1 before proceeding
        if (step > 1 && this.currentStep === 1) {
            const name = document.getElementById('checkout-name').value.trim();
            const phone = document.getElementById('checkout-phone').value.trim();
            const address = document.getElementById('checkout-address').value.trim();

            if (!name) { errEl.textContent = '⚠️ Vui lòng nhập họ tên người nhận'; return; }
            if (!phone) { errEl.textContent = '⚠️ Vui lòng nhập số điện thoại'; return; }
            if (!address) { errEl.textContent = '⚠️ Vui lòng nhập địa chỉ giao hàng'; return; }
        }

        // If going to step 3, render summary
        if (step === 3) {
            this._renderSummary();
        }

        this.currentStep = step;
        this._updateSteps();

        // Scroll to top of modal
        document.getElementById('checkout-modal-content').scrollTop = 0;
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    _getShippingMethod() {
        const radio = document.querySelector('input[name="shipping-method"]:checked');
        return radio ? radio.value : 'standard';
    },

    _getPaymentMethod() {
        const radio = document.querySelector('input[name="payment-method"]:checked');
        return radio ? radio.value : 'cod';
    },

    _getFullAddress() {
        const address = document.getElementById('checkout-address').value.trim();
        const ward = document.getElementById('checkout-ward').value.trim();
        const district = document.getElementById('checkout-district').value.trim();
        const city = document.getElementById('checkout-city').value;

        return [address, ward, district, city].filter(Boolean).join(', ');
    },

    _renderSummary() {
        const container = document.getElementById('checkout-summary');
        const items = Cart.items;
        const shippingMethod = this._getShippingMethod();
        const paymentMethod = this._getPaymentMethod();
        const shippingFee = SHIPPING_FEES[shippingMethod] || 0;
        const subtotal = items.reduce((s, i) => s + i.price * i.qty, 0);
        const total = subtotal + shippingFee;

        const name = document.getElementById('checkout-name').value.trim();
        const phone = document.getElementById('checkout-phone').value.trim();
        const fullAddress = this._getFullAddress();
        const note = document.getElementById('checkout-note').value.trim();

        container.innerHTML = `
            <div class="summary-block">
                <div class="summary-block-title">📦 Sản phẩm</div>
                <div class="summary-items">
                    ${items.map(i => `
                        <div class="summary-item">
                            <div>
                                <span class="summary-item-name">${i.name}</span>
                                <span class="summary-item-qty">x${i.qty}</span>
                            </div>
                            <span class="summary-item-price">${fmt(i.price * i.qty)}</span>
                        </div>
                    `).join('')}
                </div>
            </div>
            <div class="summary-block">
                <div class="summary-block-title">🚚 Giao hàng</div>
                <div class="summary-block-value">
                    ${SHIPPING_LABELS[shippingMethod]}<br>
                    <strong>${name}</strong> — ${phone}<br>
                    ${fullAddress}
                    ${note ? `<br><em style="color:var(--text-muted);font-size:0.82rem;">📝 ${note}</em>` : ''}
                </div>
            </div>
            <div class="summary-block">
                <div class="summary-block-title">💳 Thanh toán</div>
                <div class="summary-block-value">${PAYMENT_LABELS[paymentMethod]}</div>
            </div>
            <div class="summary-block">
                <div class="summary-row">
                    <span>Tạm tính</span>
                    <span>${fmt(subtotal)}</span>
                </div>
                <div class="summary-row">
                    <span>Phí vận chuyển</span>
                    <span>${shippingFee === 0 ? '<span style="color:var(--accent-green);font-weight:700;">Miễn phí</span>' : fmt(shippingFee)}</span>
                </div>
                <div class="summary-row total">
                    <span>Tổng thanh toán</span>
                    <span>${fmt(total)}</span>
                </div>
            </div>
        `;
    },

    async placeOrder() {
        const btn = document.getElementById('btn-place-order');
        const errEl = document.getElementById('checkout-error');
        errEl.textContent = '';

        btn.disabled = true;
        btn.innerHTML = '<i data-lucide="loader-2" style="width:18px;height:18px;margin-right:8px;animation:spin 1s linear infinite;"></i> Đang xử lý...';

        const shippingMethod = this._getShippingMethod();
        const paymentMethod = this._getPaymentMethod();
        const shippingFee = SHIPPING_FEES[shippingMethod] || 0;
        const subtotal = Cart.items.reduce((s, i) => s + i.price * i.qty, 0);
        const total = subtotal + shippingFee;
        const fullAddress = this._getFullAddress();
        const note = document.getElementById('checkout-note').value.trim();

        const orderData = {
            customer_id: Auth.user.customer_id,
            user_id: Auth.user.id,
            items: Cart.items.map(i => ({
                product_id: i.product_id,
                name: i.name,
                price: i.price,
                quantity: i.qty,
                category: i.category
            })),
            total_amount: total,
            shipping_address: fullAddress,
            shipping_method: shippingMethod,
            payment_method: paymentMethod,
            note: note
        };

        try {
            const res = await apiCall(API_PRODUCT, '/api/products/checkout', 'POST', orderData);
            if (res.status === 'success') {
                showToast(`🎉 Đặt hàng thành công! Mã đơn: ${res.order_id}`, 'success');
                Cart.items = [];
                Cart._save();
                Cart._updateUI();
                this.close();

                // Reset checkout form
                ['checkout-name', 'checkout-phone', 'checkout-address', 'checkout-ward', 'checkout-district', 'checkout-note'].forEach(id => {
                    const el = document.getElementById(id);
                    if (el) el.value = '';
                });
                document.getElementById('checkout-city').value = '';
            } else {
                throw new Error(res.detail || 'Lỗi hệ thống');
            }
        } catch (err) {
            errEl.textContent = '❌ Lỗi thanh toán: ' + err.message;
            showToast('❌ Lỗi thanh toán: ' + err.message, 'error');
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<i data-lucide="shield-check" style="width:18px;height:18px;margin-right:8px"></i> Đặt hàng';
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    }
};

/* ── Admin Logic ────────────────────────────────────────── */
const Admin = {
    async deleteProduct(id) {
        if (!confirm('Bạn có chắc chắn muốn xóa sản phẩm này?')) return;
        try {
            await apiCall(API_PRODUCT, `/api/products/${id}`, 'DELETE');
            showToast('Đã xóa sản phẩm thành công', 'success');
            await Products.fetchAll();
            Shop.load();
            if (document.getElementById('page-home').classList.contains('active')) initHome();
        } catch (err) {
            showToast('Lỗi: ' + err.message, 'error');
        }
    },
    openAddForm() {
        document.getElementById('add-product-modal').style.display = 'flex';
        document.getElementById('add-product-error').textContent = '';
    },
    async submitAddProduct() {
        const btn = document.querySelector('#add-product-modal .btn-auth');
        const err = document.getElementById('add-product-error');

        const data = {
            product_id: 'PRD-' + Math.random().toString(36).substr(2, 6).toUpperCase(),
            name: document.getElementById('add-p-name').value.trim(),
            category: document.getElementById('add-p-category').value,
            icon: document.getElementById('add-p-icon').value.trim() || '📦',
            price: parseFloat(document.getElementById('add-p-price').value),
            description: document.getElementById('add-p-desc').value.trim(),
            rating: 5.0,
            review_count: 0,
            stock: 100
        };

        if (!data.name || isNaN(data.price)) {
            err.textContent = '⚠️ Vui lòng nhập tên và giá sản phẩm';
            return;
        }

        btn.disabled = true;
        btn.textContent = 'Đang lưu...';

        try {
            await apiCall(API_PRODUCT, '/api/products/', 'POST', data);
            showToast('🎉 Đã thêm sản phẩm mới!', 'success');
            document.getElementById('add-product-modal').style.display = 'none';

            // Refresh data
            await Products.fetchAll();
            Shop.load();
            if (document.getElementById('page-home').classList.contains('active')) initHome();

            // Clear form
            ['add-p-name', 'add-p-price', 'add-p-desc'].forEach(id => document.getElementById(id).value = '');
        } catch (error) {
            err.textContent = '❌ Lỗi: ' + error.message;
        } finally {
            btn.disabled = false;
            btn.textContent = 'Lưu sản phẩm →';
        }
    }
};

/* ── Chatbot Widget ──────────────────────────────────────── */
const ChatWidget = {
    isOpen: false,
    sessionId: null,
    category: 'y_te',
    isProcessing: false,

    open() { this.toggle(true); },
    close() { this.toggle(false); },
    toggle(forceOpen) {
        this.isOpen = forceOpen !== undefined ? forceOpen : !this.isOpen;
        const win = document.getElementById('chat-window');
        const notif = document.getElementById('bubble-notif');
        win.style.display = this.isOpen ? 'flex' : 'none';
        win.style.flexDirection = 'column';
        if (notif) notif.style.display = 'none';

        if (this.isOpen) {
            document.getElementById('cw-input').focus();
        }
    },
    newSession() {
        this.sessionId = null;
        this.isProcessing = false;
        const cat = CATEGORIES_DATA[this.category];
        document.getElementById('cw-messages').innerHTML = `
            <div class="cw-welcome">
                <div style="background:${cat.color}20; color:${cat.color}; padding:12px; border-radius:50%; margin-bottom:12px;">
                    <i data-lucide="${cat.lucide}" style="width:32px;height:32px;"></i>
                </div>
                <p>Cuộc trò chuyện mới với <strong>${cat.name} AI</strong></p>
            </div>
        `;
        document.getElementById('cw-input').value = '';
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    selectCategory(cat) {
        this.category = cat;
        this.sessionId = null;
        this.isProcessing = false;

        // Update active tab
        document.querySelectorAll('.cw-cat').forEach(b => b.classList.toggle('active', b.dataset.cat === cat));

        // Update header
        const data = CATEGORIES_DATA[cat];
        const avatar = document.getElementById('cw-avatar');
        const botName = document.getElementById('cw-bot-name');
        if (avatar) avatar.innerHTML = `<i data-lucide="${data.lucide}" style="width:20px;height:20px;"></i>`;
        if (botName) botName.textContent = data.name + ' AI';

        // Update header color
        const header = document.querySelector('.cw-header');
        if (header) header.style.background = data.color;

        // Clear messages
        document.getElementById('cw-messages').innerHTML = `
            <div class="cw-welcome">
                <div class="cw-welcome-icon" style="background:${data.color}20; color:${data.color}">
                    <i data-lucide="${data.lucide}" style="width:32px;height:32px;"></i>
                </div>
                <p>Xin chào! Tôi là <strong>${data.name} AI</strong>. ${data.desc}.</p>
            </div>
        `;
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    async send() {
        const input = document.getElementById('cw-input');
        const msg = input.value.trim();
        if (!msg || this.isProcessing) return;

        this.isProcessing = true;
        const welcome = document.getElementById('cw-welcome');
        if (welcome) welcome.remove();

        this._addMsg('user', msg);
        input.value = '';
        input.style.height = 'auto';

        const typingId = this._addTyping();

        try {
            const data = await apiCall(API_CHAT, '/api/products/chat', 'POST', {
                message: msg,
                category: this.category,
                session_id: this.sessionId,
            });
            this.sessionId = data.session_id;
            this._removeTyping(typingId);
            this._addMsg('bot', data.answer);
        } catch (err) {
            this._removeTyping(typingId);
            this._addMsg('bot', '⚠️ Không thể kết nối AI lúc này. Vui lòng thử lại sau.');
        }
        this.isProcessing = false;
    },

    _addMsg(role, text) {
        const c = document.getElementById('cw-messages');
        const div = document.createElement('div');
        div.className = 'cw-msg ' + role;
        const formatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
        div.innerHTML = `<div class="cw-msg-text">${formatted}</div>`;
        c.appendChild(div); c.scrollTop = c.scrollHeight;
    },
    _addTyping() {
        const c = document.getElementById('cw-messages');
        const id = 'cwt-' + Date.now();
        const div = document.createElement('div');
        div.className = 'cw-msg bot'; div.id = id;
        div.innerHTML = '<div class="cw-typing-dots"><div class="cw-dot"></div><div class="cw-dot"></div><div class="cw-dot"></div></div>';
        c.appendChild(div); c.scrollTop = c.scrollHeight;
        return id;
    },
    _removeTyping(id) { const el = document.getElementById(id); if (el) el.remove(); }
};

/* ── UI Components ───────────────────────────────────────── */
function renderProductCard(p) {
    const cat = CATEGORIES_DATA[p.category];
    const isWished = Wishlist.has(p.product_id);
    const isStaff = Auth.user && Auth.user.role === 'staff';

    return `
        <div class="product-card" onclick="ProductModal.open('${p.product_id}')">
            <div class="product-img">
                <div class="product-icon-wrapper">
                    <i data-lucide="${p.icon && p.icon.length > 2 ? p.icon : (cat?.lucide || 'package')}" style="width:40px;height:40px;color:var(--primary)"></i>
                </div>
                <div class="product-badge-cat">
                    <i data-lucide="${cat?.lucide || 'tag'}" style="width:12px;height:12px;display:inline-block;vertical-align:middle;margin-right:2px;"></i>
                    ${cat?.name?.split(' ')[0] || p.category}
                </div>
                <button class="product-wishlist ${isWished ? 'active' : ''}"
                    onclick="event.stopPropagation(); Wishlist.toggle('${p.product_id}')">
                    <i data-lucide="heart" style="width:16px;height:16px;${isWished ? 'fill:currentColor' : ''}"></i>
                </button>
                ${isStaff ? `
                    <div class="admin-actions">
                        <button class="admin-btn edit" onclick="event.stopPropagation(); ProductModal.open('${p.product_id}', true)">
                            <i data-lucide="edit-3" style="width:14px;height:14px;"></i>
                        </button>
                        <button class="admin-btn delete" onclick="event.stopPropagation(); Admin.deleteProduct('${p.product_id}')">
                            <i data-lucide="trash-2" style="width:14px;height:14px;"></i>
                        </button>
                    </div>
                ` : ''}
            </div>
            <div class="product-info">
                <div class="product-name">${p.name}</div>
                <div class="product-price">
                    ${fmt(p.price)}
                    ${p.original_price ? `<span class="product-original">${fmt(p.original_price)}</span>` : ''}
                </div>
                <div class="product-rating">
                    <span>★★★★★</span> ${p.rating || 0} (${p.review_count || 0} đánh giá)
                </div>
                <button class="btn-add-cart" onclick="event.stopPropagation(); Cart.add(${JSON.stringify(p).replace(/"/g, '&quot;')})">
                    <i data-lucide="shopping-cart" style="width:16px;height:16px;margin-right:8px;"></i> Thêm vào giỏ
                </button>
            </div>
        </div>
    `;
}

/* ── Home Page ───────────────────────────────────────────── */
function initHome() {
    // Render category cards
    const grid = document.getElementById('categories-grid');
    if (grid) {
        grid.innerHTML = Object.entries(CATEGORIES_DATA).map(([id, cat]) => `
            <div class="cat-card" style="--cat-color:${cat.color}" onclick="Page.showCategory('${id}')">
                <div class="cat-card-icon">
                    <i data-lucide="${cat.lucide}"></i>
                </div>
                <div class="cat-card-name">${cat.name}</div>
                <div class="cat-card-desc">${cat.desc}</div>
                <span class="cat-card-ai-badge">🤖 AI chuyên biệt</span>
            </div>
        `).join('');
    }
    if (typeof lucide !== 'undefined') lucide.createIcons();

    // Render featured products (first 8)
    const featGrid = document.getElementById('featured-products');
    if (featGrid) {
        const featured = ALL_PRODUCTS.slice(0, 8);
        featGrid.innerHTML = featured.length > 0
            ? featured.map(p => renderProductCard(p)).join('')
            : '<div class="loading-state">Đang tải sản phẩm...</div>';
    }
}

/* ── Search Features ─────────────────────────────────────── */
const Search = {
    async go() {
        const query = document.getElementById('search-input')?.value.trim().toLowerCase();

        // Update Shop State
        Shop.currentCategory = null;
        Shop.searchQuery = query || ''; // If empty, clear the search state

        Page.show('shop');
        // Page.show('shop') calls Shop.load() which will naturally invoke applyFilters() using the new searchQuery

        if (!query) {
            // User cleared the search box. No AI search needed, Shop.load() already rendered everything
            return;
        }

        // AI Component for Search
        this._renderAISearchSuggestions(query);
    },

    async _renderAISearchSuggestions(query) {
        if (!Auth.user || !Auth.user.customer_id) return;

        const grid = document.getElementById('shop-products');
        try {
            const res = await apiCall(API_ANALYTICS, `/api/analytics/customer/${Auth.user.customer_id}`);
            if (res.prediction && res.prediction.next_items && res.prediction.next_items.length > 0) {
                const recs = res.prediction.next_items.slice(0, 4).map(p => p.product_id);
                const recProducts = ALL_PRODUCTS.filter(p => recs.includes(p.product_id));

                if (recProducts.length > 0) {
                    const aiBan = document.createElement('div');
                    aiBan.style.gridColumn = "1/-1";
                    aiBan.innerHTML = `
                        <div style="background: linear-gradient(135deg, rgba(88,101,242,0.1), rgba(236,72,153,0.1)); border: 1px solid var(--primary-light); border-radius: 12px; padding: 16px; margin-bottom: 24px;">
                            <h3 style="color:var(--primary); margin-bottom:12px; font-size:1.1rem; display:flex; align-items:center; gap:8px;">
                                <i data-lucide="sparkles"></i> Dành riêng cho bạn (AI Predictive Khuyên Dùng)
                            </h3>
                            <div class="products-grid" style="grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));">
                                ${recProducts.map(p => renderProductCard(p)).join('')}
                            </div>
                        </div>
                    `;
                    grid.prepend(aiBan);
                    if (typeof lucide !== 'undefined') lucide.createIcons();
                }
            }
        } catch (e) {
            console.error('AI Predict Search', e);
        }
    }
};

/* ── Shop Page ───────────────────────────────────────────── */
const Shop = {
    currentCategory: null,
    searchQuery: '',
    currentPage: 1,
    perPage: 12,
    filtered: [],

    load() {
        this._renderFilters();
        this.applyFilters();
    },
    setCategory(cat) {
        this.currentCategory = cat;
        this.searchQuery = ''; // reset search when clicking category
        const input = document.getElementById('search-input');
        if (input) input.value = '';
    },
    _renderFilters() {
        const c = document.getElementById('filter-categories');
        if (!c) return;
        c.innerHTML = `
            <div class="filter-cat-item ${!this.currentCategory ? 'active' : ''}" onclick="Shop.setFilter(null)">
                <div class="icon-plate" style="background:var(--primary-light)">
                    <i data-lucide="layers" style="color:var(--primary)"></i>
                </div>
                <span>Tất cả danh mục</span>
            </div>
            ${Object.entries(CATEGORIES_DATA).map(([id, cat]) => `
                <div class="filter-cat-item ${this.currentCategory === id ? 'active' : ''}" onclick="Shop.setFilter('${id}')">
                    <div class="icon-plate" style="background:${cat.color}15">
                        <i data-lucide="${cat.lucide}" style="color:${cat.color}"></i>
                    </div>
                    <span>${cat.name.split(' &')[0]}</span>
                </div>
            `).join('')}
        `;
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },
    setFilter(cat) {
        this.currentCategory = cat;
        this.searchQuery = ''; // Reset query when clicking left sidebar filter
        const input = document.getElementById('search-input');
        if (input) input.value = '';
        this._renderFilters();
        this.applyFilters();
    },
    applyFilters() {
        let products = [...ALL_PRODUCTS];

        // Text Search Filter (Chỉ tìm TÊN sản phẩm theo y.c)
        if (this.searchQuery) {
            const q = this.searchQuery;
            products = products.filter(p => p.name && p.name.toLowerCase().includes(q));
        }

        // Category Filter
        if (this.currentCategory) {
            products = products.filter(p => p.category === this.currentCategory);
        }

        const pMin = parseFloat(document.getElementById('price-min')?.value) || 0;
        const pMax = parseFloat(document.getElementById('price-max')?.value) || Infinity;
        if (pMin || pMax < Infinity) products = products.filter(p => p.price >= pMin && p.price <= pMax);

        const sort = document.getElementById('sort-by')?.value || 'popular';
        if (sort === 'price_asc') products.sort((a, b) => a.price - b.price);
        else if (sort === 'price_desc') products.sort((a, b) => b.price - a.price);
        else if (sort === 'rating') products.sort((a, b) => b.rating - a.rating);
        else if (sort === 'popular') products.sort((a, b) => b.review_count - a.review_count);

        this.filtered = products;
        this.currentPage = 1;

        const baseTitle = this.searchQuery ? `Tìm kiếm: "${this.searchQuery}"` : (this.currentCategory ? CATEGORIES_DATA[this.currentCategory]?.name : 'Tất cả sản phẩm');
        const iconName = this.searchQuery ? 'search' : (this.currentCategory ? (CATEGORIES_DATA[this.currentCategory]?.lucide || 'layers') : 'layers');
        const iconColor = this.searchQuery ? 'var(--primary)' : (this.currentCategory ? CATEGORIES_DATA[this.currentCategory]?.color : 'currentColor');

        const titleEl = document.getElementById('shop-title');
        const countEl = document.getElementById('shop-count');
        if (titleEl) {
            const isStaff = Auth.user && Auth.user.role === 'staff';
            titleEl.innerHTML = `
                <div style="display:flex; align-items:center; gap:15px; width:100%; justify-content:space-between;">
                    <div style="display:flex; align-items:center; gap:8px;">
                        <i data-lucide="${iconName}" style="color:${iconColor}"></i>
                        <span>${baseTitle}</span>
                    </div>
                    ${isStaff ? `
                        <button class="btn-hero-primary" style="font-size:0.8rem; padding:8px 16px;" onclick="Admin.openAddForm()">
                            <i data-lucide="plus" style="width:14px;height:14px;margin-right:4px;"></i> Thêm sản phẩm
                        </button>
                    ` : ''}
                </div>
            `;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
        if (countEl) countEl.textContent = `${products.length} sản phẩm`;

        this._renderProducts();
    },
    _renderProducts() {
        const start = (this.currentPage - 1) * this.perPage;
        const page = this.filtered.slice(start, start + this.perPage);
        const grid = document.getElementById('shop-products');
        if (grid) {
            grid.innerHTML = page.length > 0
                ? page.map(p => renderProductCard(p)).join('')
                : '<div style="grid-column:1/-1;text-align:center;padding:48px;color:var(--text-muted)">Không tìm thấy sản phẩm nào trong database.</div>';
        }
        this._renderPagination();
    },
    _renderPagination() {
        const total = Math.ceil(this.filtered.length / this.perPage);
        const pg = document.getElementById('pagination');
        if (!pg || total <= 1) { if (pg) pg.innerHTML = ''; return; }
        pg.innerHTML = Array.from({ length: total }, (_, i) => i + 1).map(n =>
            `<button class="page-btn ${n === this.currentPage ? 'active' : ''}" onclick="Shop.goPage(${n})">${n}</button>`
        ).join('');
    },
    goPage(n) { this.currentPage = n; this._renderProducts(); window.scrollTo(0, 0); }
};

/* ── Product Modal ───────────────────────────────────────── */
const ProductModal = {
    open(id, isEdit = false) {
        const p = ALL_PRODUCTS.find(x => x.product_id === id);
        if (!p) return;
        const cat = CATEGORIES_DATA[p.category];
        const modal = document.getElementById('product-modal');
        const content = document.getElementById('product-modal-content');

        if (isEdit) {
            content.innerHTML = `
                <div class="edit-product-form">
                    <h3><i data-lucide="edit-3" style="margin-right:8px;"></i> Chỉnh sửa sản phẩm</h3>
                    <div class="form-group">
                        <label>Tên sản phẩm</label>
                        <input type="text" id="edit-p-name" value="${p.name}" class="form-input">
                    </div>
                    <div class="form-group">
                        <label>Giá (VNĐ)</label>
                        <input type="number" id="edit-p-price" value="${p.price}" class="form-input">
                    </div>
                    <div class="form-group">
                        <label>Mô tả</label>
                        <textarea id="edit-p-desc" class="form-input" rows="4">${p.description || ''}</textarea>
                    </div>
                    <div class="form-actions">
                        <button class="btn-auth" onclick="ProductModal.save('${id}')">Lưu thay đổi</button>
                        <button class="btn-auth btn-auth-outline" onclick="document.getElementById('product-modal').style.display='none'">Hủy</button>
                    </div>
                </div>
            `;
        } else {
            content.innerHTML = `
                <div style="display:flex;justify-content:center;padding:32px;background:var(--bg);border-radius:var(--radius);">
                    <i data-lucide="${p.icon && p.icon.length > 2 ? p.icon : (cat?.lucide || 'package')}" style="width:120px;height:120px;color:var(--primary)"></i>
                </div>
                <div>
                    <div style="display:flex;align-items:center;gap:6px;font-size:0.78rem;font-weight:600;color:${cat?.color || '#333'};margin-bottom:8px">
                        <i data-lucide="${cat?.lucide || 'tag'}" style="width:14px;height:14px;"></i>
                        ${cat?.name || p.category}
                    </div>
                    <h2 style="font-size:1.2rem;font-weight:800;margin-bottom:12px">${p.name}</h2>
                    <div style="color:var(--text-secondary);font-size:0.85rem;margin-bottom:16px">
                        <i data-lucide="star" style="width:14px;height:14px;display:inline-block;vertical-align:middle;fill:#f59e0b;color:#f59e0b;"></i> ${p.rating || 0} · ${p.review_count || 0} đánh giá
                    </div>
                    <div style="font-size:1.6rem;font-weight:900;color:var(--primary);margin-bottom:4px">${fmt(p.price)}</div>
                    ${p.original_price ? `<div style="text-decoration:line-through;color:var(--text-muted);font-size:0.9rem;margin-bottom:16px">${fmt(p.original_price)}</div>` : '<div style="margin-bottom:16px"></div>'}
                    <button class="btn-auth" onclick="Cart.add(${JSON.stringify(p).replace(/"/g, '&quot;')}); document.getElementById('product-modal').style.display='none'">
                        <i data-lucide="shopping-cart" style="width:18px;height:18px;margin-right:8px;"></i> Thêm vào giỏ hàng
                    </button>
                    <button style="display:flex;align-items:center;gap:6px;margin-top:8px;" class="btn-auth btn-auth-outline" onclick="ChatWidget.selectCategory('${p.category}'); ChatWidget.open(); document.getElementById('product-modal').style.display='none'">
                        <i data-lucide="message-square" style="width:18px;height:18px;"></i> Hỏi ${cat?.name.split(' ')[0] || 'AI'} chuyên gia về sản phẩm này
                    </button>
                </div>
            `;
        }
        modal.style.display = 'flex';
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },
    async save(id) {
        const updateData = {
            name: document.getElementById('edit-p-name').value,
            price: parseFloat(document.getElementById('edit-p-price').value),
            description: document.getElementById('edit-p-desc').value,
        };
        try {
            await apiCall(API_PRODUCT, `/api/products/${id}`, 'PUT', updateData);
            showToast('Đã cập nhật sản phẩm thành công', 'success');
            document.getElementById('product-modal').style.display = 'none';
            await Products.fetchAll();
            Shop.load();
            if (document.getElementById('page-home').classList.contains('active')) initHome();
        } catch (err) {
            showToast('Lỗi: ' + err.message, 'error');
        }
    }
};

/* ── Wishlist ────────────────────────────────────────────── */
const Wishlist = {
    items: new Set(),
    init() {
        const saved = localStorage.getItem('shopai_wishlist');
        if (saved) this.items = new Set(JSON.parse(saved));
    },
    has(id) { return this.items.has(id); },
    toggle(id) {
        if (this.items.has(id)) { this.items.delete(id); showToast('Đã xoá khỏi yêu thích', 'info'); }
        else { this.items.add(id); showToast('Đã thêm vào yêu thích', 'success'); }
        localStorage.setItem('shopai_wishlist', JSON.stringify([...this.items]));
        // Re-render
        const wishBtn = document.querySelector(`[onclick*="Wishlist.toggle('${id}')"]`);
        if (wishBtn) {
            wishBtn.classList.toggle('active', this.has(id));
            wishBtn.innerHTML = `<i data-lucide="heart" style="width:16px;height:16px;${this.has(id) ? 'fill:currentColor' : ''}"></i>`;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    },
    load() {
        const grid = document.getElementById('wishlist-products');
        if (!grid) return;
        const products = ALL_PRODUCTS.filter(p => this.items.has(p.product_id));
        grid.innerHTML = products.length > 0
            ? products.map(p => renderProductCard(p)).join('')
            : '<div style="text-align:center;padding:48px;color:var(--text-muted)">Chưa có sản phẩm yêu thích nào</div>';
    }
};

/* ── Orders ──────────────────────────────────────────────── */
const Orders = {
    async load() {
        const c = document.getElementById('orders-list');
        if (!c) return;
        if (!Auth.user) {
            c.innerHTML = '<div style="text-align:center;padding:40px;color:var(--text-muted)">Vui lòng đăng nhập để xem đơn hàng</div>';
            return;
        }

        c.innerHTML = '<div style="text-align:center;padding:40px;"><div class="spinner" style="margin: 0 auto;"></div>Đang tải đơn hàng...</div>';

        try {
            const data = await apiCall(API_ORDER, `/orders/?user_id=${Auth.user.id}`);
            const orders = data.orders || [];

            if (orders.length === 0) {
                c.innerHTML = '<div style="text-align:center;padding:40px;color:var(--text-muted)">Chưa có đơn hàng nào. Hãy mua sắm ngay! 🛍️</div>';
                return;
            }

            const statusMap = {
                'pending': '<span style="background:#fffbeb;color:#d97706;padding:4px 8px;border-radius:4px;font-size:0.85rem">Chờ xác nhận</span>',
                'confirmed': '<span style="background:#eff6ff;color:#2563eb;padding:4px 8px;border-radius:4px;font-size:0.85rem">Đã xác nhận</span>',
                'paid': '<span style="background:#f0fdf4;color:#16a34a;padding:4px 8px;border-radius:4px;font-size:0.85rem">Đã thanh toán</span>',
                'shipping': '<span style="background:#fefce8;color:#ca8a04;padding:4px 8px;border-radius:4px;font-size:0.85rem">Đang giao hàng</span>',
                'delivered': '<span style="background:#f0fdf4;color:#16a34a;padding:4px 8px;border-radius:4px;font-size:0.85rem">Hoàn thành</span>',
                'cancelled': '<span style="background:#fef2f2;color:#dc2626;padding:4px 8px;border-radius:4px;font-size:0.85rem">Đã hủy</span>'
            };

            c.innerHTML = orders.map(o => `
                <div style="border:1px solid var(--border);border-radius:var(--radius);padding:16px;margin-bottom:16px;">
                    <div style="display:flex;justify-content:space-between;margin-bottom:12px;border-bottom:1px solid var(--border);padding-bottom:12px;">
                        <div>
                            <strong style="color:var(--primary)">Mã ĐH: #${o.id}</strong>
                            <div style="color:var(--text-muted);font-size:0.85rem">${new Date(o.created_at).toLocaleString()}</div>
                        </div>
                        <div style="text-align:right">
                            ${statusMap[o.status] || `<span style="background:var(--bg);padding:4px 8px;border-radius:4px;font-size:0.85rem">${o.status}</span>`}
                            <div style="color:var(--primary);font-weight:700;margin-top:4px">${fmt(o.total_price)}</div>
                        </div>
                    </div>
                    <div>
                        ${o.items.map(i => `
                            <div style="display:flex;justify-content:space-between;font-size:0.9rem;margin-bottom:4px;">
                                <span>${i.quantity}x ${i.product_name}</span>
                                <span>${fmt(i.price * i.quantity)}</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `).join('');

        } catch (e) {
            c.innerHTML = '<div style="text-align:center;padding:40px;color:var(--accent-red)">Lỗi khi tải đơn hàng. Vui lòng thử lại sau.</div>';
            console.error('Order load error', e);
        }
    }
};

/* ── Profile ─────────────────────────────────────────────── */
const Profile = {
    async load() {
        const c = document.getElementById('profile-card');
        if (!c) return;
        const u = Auth.user;
        if (!u) {
            c.innerHTML = '<div style="text-align:center;padding:40px;color:var(--text-muted)">Vui lòng đăng nhập</div>';
            return;
        }

        // Fetch real-time stats from User Service
        let stats = { total_spent: u.total_spent || 0, order_count: u.order_count || 0, segment: u.segment || 'Mới' };
        try {
            if (Auth.token) {
                const data = await apiCall(API_USER, '/users/me/');
                stats = data;
                Auth.user = data;
                localStorage.setItem('shopai_user', JSON.stringify(data));
            }
        } catch (e) { console.warn('Could not fetch real-time profile stats', e); }

        c.innerHTML = `
            <div class="profile-header-box" style="display:flex;align-items:center;gap:24px;margin-bottom:32px;padding:24px;background:white;border-radius:var(--radius);box-shadow:var(--shadow-sm)">
                <div style="background:var(--bg);width:100px;height:100px;display:flex;align-items:center;justify-content:center;border-radius:50%">
                    <i data-lucide="user" style="width:48px;height:48px;color:var(--primary)"></i>
                </div>
                <div style="flex:1">
                    <h3 style="font-size:1.6rem;font-weight:900;margin-bottom:4px">${u.name}</h3>
                    <p style="color:var(--text-secondary);margin-bottom:12px">${u.email}</p>
                    <div style="display:flex;gap:10px;align-items:center">
                        <span style="background:var(--primary-light);color:var(--primary);padding:4px 12px;border-radius:20px;font-size:0.75rem;font-weight:700">
                            ${u.role === 'staff' ? '🏢 Cửa hàng trưởng' : '💎 Khách hàng'}
                        </span>
                        <span class="badge-segment" style="background:#f3f4f6;padding:4px 12px;border-radius:20px;font-size:0.75rem;font-weight:700">
                            ✨ ${stats.segment}
                        </span>
                    </div>
                </div>
                <button class="btn-auth btn-auth-outline" style="max-width:150px" onclick="AuthUI.logout()">🚪 Đăng xuất</button>
            </div>

            <div class="profile-stats-grid" style="display:grid;grid-template-columns:repeat(auto-fit, minmax(200px, 1fr));gap:20px;margin-bottom:32px">
                <div class="stat-card" style="background:white;padding:24px;border-radius:var(--radius);box-shadow:var(--shadow-sm);text-align:center">
                    <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:8px">Tổng chi tiêu</div>
                    <div style="font-size:1.8rem;font-weight:900;color:var(--primary)">${fmt(stats.total_spent)}</div>
                </div>
                <div class="stat-card" style="background:white;padding:24px;border-radius:var(--radius);box-shadow:var(--shadow-sm);text-align:center">
                    <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:8px">Đơn hàng đã mua</div>
                    <div style="font-size:1.8rem;font-weight:900">${stats.order_count}</div>
                </div>
                <div class="stat-card" style="background:white;padding:24px;border-radius:var(--radius);box-shadow:var(--shadow-sm);text-align:center">
                    <div style="font-size:0.85rem;color:var(--text-muted);margin-bottom:8px">Địa điểm</div>
                    <div style="font-size:1.2rem;font-weight:700">${stats.location || 'Việt Nam'}</div>
                </div>
            </div>

            <div class="profile-actions">
                <button class="btn-hero-primary" onclick="Page.show('shop')" style="width:auto;padding:12px 24px">Tiếp tục mua sắm →</button>
            </div>
        `;
    }
};

/* ── UI Helpers ──────────────────────────────────────────── */
const UI = {
    toggleUserMenu() {
        const dd = document.getElementById('user-dropdown');
        if (dd) dd.style.display = dd.style.display === 'block' ? 'none' : 'block';
    }
};


/* ── Main Init ───────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
    // 1. Init Auth & Cart
    Auth.init();
    Cart.init();
    Wishlist.init();

    // 2. Fetch real data from MongoDB
    await Products.fetchAll();

    // 3. Render initial views
    initHome();

    // 4. Input events
    const cwInput = document.getElementById('cw-input');
    if (cwInput) {
        cwInput.addEventListener('keydown', e => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ChatWidget.send(); }
        });
        cwInput.addEventListener('input', () => {
            cwInput.style.height = 'auto';
            cwInput.style.height = Math.min(cwInput.scrollHeight, 80) + 'px';
        });
    }

    document.addEventListener('click', e => {
        const dd = document.getElementById('user-dropdown');
        const menu = document.getElementById('user-menu');
        if (dd && menu && !menu.contains(e.target)) dd.style.display = 'none';
    });

    document.getElementById('auth-modal')?.addEventListener('click', e => {
        if (e.target === document.getElementById('auth-modal')) AuthUI.close();
    });

    console.log('✅ ShopAI Unified Frontend (Django Ready)');
});
