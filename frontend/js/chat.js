/**
 * Chat.js - Multi-Category AI Consultation Chat
 * Each category routes to an isolated bot with its own knowledge base.
 */

const CATEGORIES = {
    y_te:       { name: 'Chuyên gia Y tế AI',       icon: 'heart-pulse', color: '#22c55e', desc: 'Tư vấn thuốc, thiết bị y tế và thực phẩm chức năng.' },
    dien_tu:    { name: 'Chuyên gia Điện tử AI',    icon: 'cpu', color: '#3b82f6', desc: 'Tư vấn laptop, điện thoại và thiết bị công nghệ.' },
    thoi_trang: { name: 'Chuyên gia Thời trang AI', icon: 'shirt', color: '#ec4899', desc: 'Tư vấn quần áo, trang sức và phong cách ăn mặc.' },
    do_choi:    { name: 'Chuyên gia Đồ chơi AI',    icon: 'toy-brick', color: '#f59e0b', desc: 'Tư vấn đồ chơi và sản phẩm giáo dục cho trẻ em.' },
    nha_cua:    { name: 'Chuyên gia Nhà cửa AI',    icon: 'home', color: '#8b5cf6', desc: 'Tư vấn nội thất, đồ gia dụng và trang trí nhà.' },
    the_thao:   { name: 'Chuyên gia Thể thao AI',   icon: 'activity', color: '#f97316', desc: 'Tư vấn dụng cụ thể thao và thiết bị outdoor.' },
    sach:       { name: 'Chuyên gia Sách AI',        icon: 'book-open', color: '#06b6d4', desc: 'Tư vấn sách, văn phòng phẩm và tài liệu học tập.' },
    lam_dep:    { name: 'Chuyên gia Làm đẹp AI',    icon: 'sparkles', color: '#e11d48', desc: 'Tư vấn mỹ phẩm, skincare và chăm sóc cá nhân.' },
    thuc_pham:  { name: 'Chuyên gia Thực phẩm AI',  icon: 'utensils', color: '#84cc16', desc: 'Tư vấn thực phẩm sạch, đồ uống và dinh dưỡng.' },
    o_to:       { name: 'Chuyên gia Ô tô & Xe AI',  icon: 'car', color: '#64748b', desc: 'Tư vấn phụ tùng, phụ kiện xe và chăm sóc xe.' },
};

const Chat = {
    sessionId: null,
    customerId: null,
    currentCategory: 'y_te',
    isProcessing: false,
    initialized: false,

    init() {
        if (this.initialized) return;
        this.initialized = true;

        const input = document.getElementById('chat-input');
        const sendBtn = document.getElementById('chat-send-btn');

        // Auto-resize textarea
        input.addEventListener('input', () => {
            input.style.height = 'auto';
            input.style.height = Math.min(input.scrollHeight, 120) + 'px';
            sendBtn.disabled = !input.value.trim();
        });

        // Send on Enter
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.send();
            }
        });

        // Customer search
        const searchInput = document.getElementById('customer-search-input');
        if (searchInput) {
            searchInput.addEventListener('input', debounce(() => this.searchCustomers(searchInput.value), 300));
            searchInput.addEventListener('focus', () => {
                if (searchInput.value.trim()) this.searchCustomers(searchInput.value);
            });
            document.addEventListener('click', (e) => {
                if (!e.target.closest('.customer-select-wrapper')) {
                    const dd = document.getElementById('customer-dropdown');
                    if (dd) dd.classList.remove('show');
                }
            });
        }

        // Apply default category styling
        this._applyCategoryTheme('y_te');
        // Load suggestions for default category
        this.loadSuggestions('y_te');
    },

    // ─── Category Selection ────────────────────────────────────────────────────

    selectCategory(categoryId) {
        if (!CATEGORIES[categoryId]) return;
        if (categoryId === this.currentCategory) return;

        this.currentCategory = categoryId;
        const cat = CATEGORIES[categoryId];

        // Update active tab
        document.querySelectorAll('.category-tab').forEach(tab => {
            tab.classList.toggle('active', tab.dataset.category === categoryId);
        });

        // Apply theme
        this._applyCategoryTheme(categoryId);

        // Reset session (new bot = new conversation)
        this.sessionId = null;
        this.isProcessing = false;

        // Clear messages and show welcome for new category
        const container = document.getElementById('chat-messages');
        container.innerHTML = `
            <div class="chat-welcome" id="chat-welcome">
                <div class="welcome-icon" id="welcome-icon" style="background:${cat.color}20; color:${cat.color}; padding: 24px; border-radius: 50%;">
                    <i data-lucide="${cat.icon}" style="width:48px;height:48px;"></i>
                </div>
                <h3 id="welcome-title">Xin chào! Tôi là ${cat.name}.</h3>
                <p id="welcome-desc">${cat.desc} Hãy hỏi tôi bất cứ điều gì!</p>
                <div class="suggested-questions" id="suggested-questions"></div>
            </div>
        `;
        if (typeof lucide !== 'undefined') lucide.createIcons();

        // Reset send button
        const input = document.getElementById('chat-input');
        const sendBtn = document.getElementById('chat-send-btn');
        input.value = '';
        input.style.height = 'auto';
        sendBtn.disabled = true;

        // Load category-specific suggestions
        this.loadSuggestions(categoryId);

        showToast(`Đã chuyển sang ${cat.name}`, 'info');
    },

    _applyCategoryTheme(categoryId) {
        const cat = CATEGORIES[categoryId];
        if (!cat) return;

        // Update bot avatar
        const avatar = document.getElementById('chat-bot-avatar');
        if (avatar) {
            avatar.style.background = `linear-gradient(135deg, ${cat.color}, ${cat.color}cc)`;
            avatar.innerHTML = `<i data-lucide="${cat.icon}" style="width:24px;height:24px;"></i>`;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }

        // Update bot name
        const nameEl = document.getElementById('chat-bot-name');
        if (nameEl) nameEl.textContent = cat.name;

        // Update CSS custom property for accent color
        document.documentElement.style.setProperty('--cat-color', cat.color);

        // Update send button color
        const sendBtn = document.getElementById('chat-send-btn');
        if (sendBtn) {
            sendBtn.style.background = `linear-gradient(135deg, ${cat.color}, ${cat.color}cc)`;
        }
    },

    // ─── Suggestions ──────────────────────────────────────────────────────────

    async loadSuggestions(categoryId) {
        categoryId = categoryId || this.currentCategory;
        try {
            const data = await API.get(`/api/products/chat/suggestions/${categoryId}`);
            const container = document.getElementById('suggested-questions');
            if (container && data.suggestions) {
                container.innerHTML = data.suggestions.slice(0, 5).map(q =>
                    `<button class="suggestion-chip" onclick="Chat.sendMessage('${q.replace(/'/g, "\\'")}')">${q}</button>`
                ).join('');
            }
        } catch (err) {
            // Fallback: hide suggestions on error
            console.error('Failed to load suggestions:', err);
        }
    },

    // ─── Customer Search ──────────────────────────────────────────────────────

    async searchCustomers(query) {
        const dropdown = document.getElementById('customer-dropdown');
        if (!query || query.length < 2) {
            dropdown.classList.remove('show');
            return;
        }
        try {
            const data = await API.get(`/api/analytics/customers/search?q=${encodeURIComponent(query)}`);
            if (data.results && data.results.length > 0) {
                dropdown.innerHTML = data.results.map(c => `
                    <div class="customer-dropdown-item" onclick="Chat.selectCustomer('${c.customer_id}', '${c.name}')">
                        <div class="name">${c.name}</div>
                        <div class="meta">${c.customer_id} | ${c.segment} | ${formatCurrency(c.total_spent)} ₫</div>
                    </div>
                `).join('');
                dropdown.classList.add('show');
            } else {
                dropdown.innerHTML = '<div class="customer-dropdown-item"><div class="meta">Không tìm thấy</div></div>';
                dropdown.classList.add('show');
            }
        } catch (err) {
            console.error('Search error:', err);
        }
    },

    async selectCustomer(customerId, name) {
        this.customerId = customerId;
        document.getElementById('customer-search-input').value = `${name} (${customerId})`;
        document.getElementById('customer-dropdown').classList.remove('show');
        await this.loadCustomerContext(customerId);
        showToast(`Đã chọn khách hàng: ${name}`, 'success');
    },

    async loadCustomerContext(customerId) {
        const container = document.getElementById('customer-context');
        try {
            const data = await API.get(`/api/analytics/customer/${customerId}`);
            const c = data.customer;
            const p = data.prediction;
            container.innerHTML = `
                <div class="customer-info-card">
                    <div style="text-align:center;margin-bottom:8px;">
                        <div style="background:var(--bg);width:60px;height:60px;display:flex;align-items:center;justify-content:center;border-radius:50%;margin:0 auto 8px;">
                            <i data-lucide="user" style="width:32px;height:32px;color:var(--primary)"></i>
                        </div>
                        <strong>${c.name}</strong>
                        <div style="font-size:0.78rem;color:var(--text-muted)">${c.customer_id}</div>
                        <span class="badge ${getSegmentBadgeClass(c.segment)}" style="margin-top:6px;display:inline-block;">${c.segment}</span>
                    </div>
                    <div class="mini-stats-grid">
                        <div class="mini-stat">
                            <span class="mini-stat-value">${formatCurrency(c.total_spent)}₫</span>
                            <span class="mini-stat-label">Tổng chi tiêu</span>
                        </div>
                        <div class="mini-stat">
                            <span class="mini-stat-value">${c.order_count}</span>
                            <span class="mini-stat-label">Đơn hàng</span>
                        </div>
                        <div class="mini-stat">
                            <span class="mini-stat-value" style="color:var(--accent-green)">${(p.purchase_probability * 100).toFixed(0)}%</span>
                            <span class="mini-stat-label">Xác suất mua</span>
                        </div>
                        <div class="mini-stat">
                            <span class="mini-stat-value" style="color:${p.churn_risk > 0.5 ? 'var(--accent-red)' : 'var(--accent-green)'}">${(p.churn_risk * 100).toFixed(0)}%</span>
                            <span class="mini-stat-label">Rủi ro rời bỏ</span>
                        </div>
                    </div>
                    <div style="margin-top:8px;">
                        <div class="customer-info-row"><span class="label">Email</span><span class="value" style="font-size:0.78rem">${c.email}</span></div>
                        <div class="customer-info-row"><span class="label">Vị trí</span><span class="value">${c.location}</span></div>
                        <div class="customer-info-row"><span class="label">Tuổi</span><span class="value">${c.age}</span></div>
                    </div>
                </div>
            `;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        } catch (err) {
            container.innerHTML = '<div class="empty-state-sm"><i data-lucide="alert-triangle" style="width:24px;height:24px;margin-bottom:8px;"></i><p>Không thể tải thông tin</p></div>';
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    },

    // ─── Send Message ─────────────────────────────────────────────────────────

    sendMessage(text) {
        const input = document.getElementById('chat-input');
        input.value = text;
        input.dispatchEvent(new Event('input'));
        this.send();
    },

    async send() {
        const input = document.getElementById('chat-input');
        const message = input.value.trim();
        if (!message || this.isProcessing) return;

        this.isProcessing = true;
        const sendBtn = document.getElementById('chat-send-btn');
        sendBtn.disabled = true;

        // Remove welcome screen on first message
        const welcome = document.getElementById('chat-welcome');
        if (welcome) welcome.remove();

        this.addMessage('user', message);
        input.value = '';
        input.style.height = 'auto';

        const typingId = this.addTypingIndicator();

        try {
            // POST to product-service with category
            const data = await API.post('/api/products/chat', {
                message,
                category: this.currentCategory,
                session_id: this.sessionId,
                customer_id: this.customerId,
            });

            this.sessionId = data.session_id;
            this.removeTypingIndicator(typingId);
            this.addMessage('bot', data.answer, data.sources, data.suggestions);
        } catch (err) {
            this.removeTypingIndicator(typingId);
            this.addMessage('bot', '⚠️ Xin lỗi, đã xảy ra lỗi kết nối. Vui lòng thử lại.');
            console.error('Chat error:', err);
        }

        this.isProcessing = false;
        sendBtn.disabled = !input.value.trim();
        input.focus();
    },

    // ─── Message Rendering ────────────────────────────────────────────────────

    addMessage(role, content, sources = [], suggestions = []) {
        const container = document.getElementById('chat-messages');
        const div = document.createElement('div');
        div.className = `message ${role}`;

        const cat = CATEGORIES[this.currentCategory];
        const botAvatar = cat ? cat.icon : '🤖';
        const avatarStyle = role === 'bot' && cat
            ? `style="background:linear-gradient(135deg,${cat.color},${cat.color}cc);"`
            : '';

        let formattedContent = content;
        if (role === 'bot' && typeof marked !== 'undefined') {
            try { formattedContent = marked.parse(content); }
            catch (e) { formattedContent = content.replace(/\n/g, '<br>'); }
        } else {
            formattedContent = content.replace(/\n/g, '<br>');
        }

        let sourcesHtml = '';
        if (sources && sources.length > 0) {
            sourcesHtml = `<div class="message-sources"><i data-lucide="book-open" style="width:12px;height:12px;margin-right:4px;"></i> Nguồn: ${sources.join(', ')}</div>`;
        }

        let suggestionsHtml = '';
        if (suggestions && suggestions.length > 0) {
            suggestionsHtml = `<div class="message-suggestions">
                ${suggestions.map(s => `<button class="suggestion-chip" onclick="Chat.sendMessage('${s.replace(/'/g, "\\'")}')">${s}</button>`).join('')}
            </div>`;
        }

        const avatarHtml = role === 'bot'
            ? `<div class="message-avatar bot-avatar" ${avatarStyle}><i data-lucide="${botAvatar || 'bot'}" style="width:18px;height:18px;"></i></div>`
            : `<div class="message-avatar"><i data-lucide="user" style="width:18px;height:18px;"></i></div>`;

        div.innerHTML = `
            ${avatarHtml}
            <div class="message-content">
                ${formattedContent}
                ${sourcesHtml}
                ${suggestionsHtml}
            </div>
        `;

        container.appendChild(div);
        if (typeof lucide !== 'undefined') lucide.createIcons();
        container.scrollTop = container.scrollHeight;
    },

    addTypingIndicator() {
        const container = document.getElementById('chat-messages');
        const id = 'typing-' + Date.now();
        const cat = CATEGORIES[this.currentCategory];
        const div = document.createElement('div');
        div.className = 'message bot';
        div.id = id;
        div.innerHTML = `
            <div class="message-avatar bot-avatar" style="background:linear-gradient(135deg,${cat?.color || '#6366f1'},${cat?.color || '#6366f1'}cc);">
                <i data-lucide="${cat?.icon || 'bot'}" style="width:18px;height:18px;"></i>
            </div>
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        `;
        container.appendChild(div);
        if (typeof lucide !== 'undefined') lucide.createIcons();
        container.scrollTop = container.scrollHeight;
        return id;
    },

    removeTypingIndicator(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    },

    newSession() {
        this.sessionId = null;
        this.isProcessing = false;
        const cat = CATEGORIES[this.currentCategory];

        const container = document.getElementById('chat-messages');
        container.innerHTML = `
            <div class="chat-welcome" id="chat-welcome">
                <div class="welcome-icon" style="background:${cat.color}20; color:${cat.color}; padding: 24px; border-radius: 50%;">
                    <i data-lucide="${cat.icon}" style="width:48px;height:48px;"></i>
                </div>
                <h3>Cuộc trò chuyện mới — ${cat.name}</h3>
                <p>${cat.desc} Hãy hỏi tôi bất cứ điều gì!</p>
                <div class="suggested-questions" id="suggested-questions"></div>
            </div>
        `;
        if (typeof lucide !== 'undefined') lucide.createIcons();

        const input = document.getElementById('chat-input');
        const sendBtn = document.getElementById('chat-send-btn');
        input.value = '';
        input.style.height = 'auto';
        sendBtn.disabled = true;

        this.loadSuggestions(this.currentCategory);
        showToast('Đã tạo cuộc trò chuyện mới', 'info');
    },
};
