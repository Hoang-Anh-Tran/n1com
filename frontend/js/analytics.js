/**
 * Analytics.js — RNN vs LSTM vs BiLSTM comparison UI
 */
const ANALYTICS_API = 'http://localhost:8006';

const Analytics = {
    initialized: false,

    async init() {
        if (this.initialized) return;
        this.initialized = true;
        this.checkModels();
    },

    // ─── Tab switcher ──────────────────────────────
    switchMode(mode) {
        document.querySelectorAll('.analysis-mode').forEach(m => m.classList.remove('active'));
        document.querySelectorAll('.analysis-tab').forEach(t => t.classList.remove('active'));
        const modeEl = document.getElementById(`mode-${mode}`);
        const tabEl  = document.getElementById(`tab-${mode}`);
        if (modeEl) modeEl.classList.add('active');
        if (tabEl)  tabEl.classList.add('active');
    },

    // ─── Model status & comparison ─────────────────
    async checkModels() {
        try {
            // 1. Status
            const status = await (await fetch(`${ANALYTICS_API}/api/analytics/models/status`)).json();
            this.renderModelStatus(status);

            // 2. Comparison
            const comp = await (await fetch(`${ANALYTICS_API}/api/analytics/models/comparison`)).json();
            this.renderComparison(comp);
            this.renderPlots(comp.plots || []);

            showToast('Model status loaded', 'success');
        } catch (err) {
            console.error('checkModels error:', err);
            showToast('Không thể kết nối Analytics Service', 'error');
        }
    },

    renderModelStatus(data) {
        const models = data.models || [];
        models.forEach(m => {
            const name = m.name.toLowerCase().replace(' ', '');
            const dot = document.getElementById(`model-dot-${name}`);
            if (dot) {
                dot.className = 'model-dot ' + (m.loaded ? 'dot-active' : 'dot-inactive');
                if (m.is_best) dot.classList.add('dot-best');
            }
            const card = document.querySelector(`[data-model="${name}"]`);
            if (card) {
                if (m.is_best) card.classList.add('model-best');
                const typeEl = card.querySelector('.model-type');
                if (typeEl && m.accuracy) {
                    typeEl.textContent = `Acc: ${(m.accuracy*100).toFixed(1)}% | F1: ${(m.f1_macro*100).toFixed(1)}%`;
                }
            }
        });
    },

    renderComparison(data) {
        const el = document.getElementById('comparison-result');
        const empty = document.getElementById('comparison-empty');
        if (!data.models) { el.innerHTML = ''; return; }

        empty.style.display = 'none';
        const models = data.models;
        const best = data.model_best;

        let html = `
        <div class="comparison-header">
            <h3>📊 Kết quả so sánh 3 mô hình</h3>
            <div class="model-best-badge">🏆 model_best = <strong>${best}</strong> (score: ${data.scores[best]})</div>
        </div>
        <div class="comparison-table-wrap">
            <table class="comparison-table">
                <thead>
                    <tr>
                        <th>Model</th>
                        <th>Accuracy</th>
                        <th>F1 Macro</th>
                        <th>F1 Weighted</th>
                        <th>Precision</th>
                        <th>Recall</th>
                        <th>Parameters</th>
                        <th>Time</th>
                    </tr>
                </thead>
                <tbody>`;

        for (const [name, m] of Object.entries(models)) {
            const isBest = name === best;
            html += `
                <tr class="${isBest ? 'row-best' : ''}">
                    <td><strong>${name}</strong> ${isBest ? '🏆' : ''}</td>
                    <td>${(m.accuracy*100).toFixed(2)}%</td>
                    <td>${(m.f1_macro*100).toFixed(2)}%</td>
                    <td>${(m.f1_weighted*100).toFixed(2)}%</td>
                    <td>${(m.precision*100).toFixed(2)}%</td>
                    <td>${(m.recall*100).toFixed(2)}%</td>
                    <td>${Number(m.params).toLocaleString()}</td>
                    <td>${Number(m.time).toFixed(1)}s</td>
                </tr>`;
        }

        html += `</tbody></table></div>`;

        // Evaluation text
        html += `
        <div class="evaluation-card">
            <h4>📝 Đánh giá mô hình</h4>
            <div class="eval-grid">
                <div class="eval-item">
                    <span class="eval-color" style="background:#ef4444;"></span>
                    <div>
                        <strong>RNN (Vanilla RNN)</strong>
                        <p>Ưu điểm: Đơn giản, ít tham số (${Number(models.RNN?.params||0).toLocaleString()}), train nhanh</p>
                        <p>Nhược điểm: Vanishing gradient → khó học chuỗi dài</p>
                    </div>
                </div>
                <div class="eval-item">
                    <span class="eval-color" style="background:#3b82f6;"></span>
                    <div>
                        <strong>LSTM (Long Short-Term Memory)</strong>
                        <p>Ưu điểm: Cell state + gates giải quyết vanishing gradient, nhớ dài hạn</p>
                        <p>Nhược điểm: Tham số nhiều hơn RNN, thời gian train tăng</p>
                    </div>
                </div>
                <div class="eval-item">
                    <span class="eval-color" style="background:#10b981;"></span>
                    <div>
                        <strong>BiLSTM (Bidirectional LSTM)</strong>
                        <p>Ưu điểm: Xử lý context 2 chiều (forward + backward), bắt pattern phức tạp</p>
                        <p>Nhược điểm: Gấp đôi tham số LSTM, dễ overfitting trên data nhỏ</p>
                    </div>
                </div>
            </div>
            <div class="eval-conclusion">
                <strong>🏆 Kết luận:</strong> <strong>${best}</strong> được chọn làm model_best với composite score cao nhất,
                thể hiện khả năng cân bằng tốt giữa accuracy, F1-score trên bài toán dự đoán hành vi người dùng (8 classes).
            </div>
        </div>`;

        el.innerHTML = html;
    },

    renderPlots(plots) {
        const gallery = document.getElementById('plots-gallery');
        if (!plots.length) return;

        let html = '<h3 style="margin-bottom:16px;">📈 Training & Evaluation Plots</h3><div class="plots-grid">';
        for (const p of plots) {
            html += `
            <div class="plot-card">
                <h4>${p.name}</h4>
                <img src="${p.url}" alt="${p.name}" loading="lazy" onclick="Analytics.openPlot('${p.url}', '${p.name}')">
            </div>`;
        }
        html += '</div>';
        gallery.innerHTML = html;
    },

    openPlot(url, title) {
        window.open(url, '_blank');
    },

    // ─── Predict next action ──────────────────────
    async predictAction() {
        const actionsStr = document.getElementById('predict-actions').value.trim();
        const productsStr = document.getElementById('predict-products').value.trim();
        if (!actionsStr) { showToast('Nhập chuỗi hành vi', 'error'); return; }

        const actions = actionsStr.split(',').map(s => s.trim());
        const products = productsStr.split(',').map(s => s.trim());

        try {
            const res = await fetch(`${ANALYTICS_API}/api/analytics/predict`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({actions, product_ids: products}),
            });
            const data = await res.json();
            this.renderPrediction(data, actions);
        } catch (err) {
            showToast('Lỗi dự đoán: ' + err.message, 'error');
        }
    },

    renderPrediction(data, inputActions) {
        const el = document.getElementById('predict-result');
        el.style.display = 'block';

        const probs = data.probabilities || {};
        const sorted = Object.entries(probs).sort((a,b) => b[1] - a[1]);

        let barsHtml = sorted.map(([action, prob]) => {
            const pct = (prob * 100).toFixed(1);
            const isPred = action === data.predicted_action;
            return `
            <div class="prob-bar-row ${isPred ? 'predicted' : ''}">
                <span class="prob-label">${action}</span>
                <div class="prob-bar-bg">
                    <div class="prob-bar-fill" style="width:${pct}%"></div>
                </div>
                <span class="prob-value">${pct}%</span>
            </div>`;
        }).join('');

        el.innerHTML = `
        <div class="predict-result-card">
            <div class="predict-header">
                <h3>🔮 Kết quả dự đoán</h3>
                <span class="model-tag">Model: ${data.model || 'N/A'} (model_best)</span>
            </div>
            <div class="predict-sequence">
                <span class="seq-label">Input:</span>
                ${inputActions.map(a => `<span class="action-chip">${a}</span>`).join(' → ')}
                <span class="seq-arrow">→</span>
                <span class="action-chip predicted-chip">${data.predicted_action}</span>
            </div>
            <div class="predict-confidence">
                Confidence: <strong>${(data.confidence * 100).toFixed(1)}%</strong>
            </div>
            <div class="prob-bars">${barsHtml}</div>
        </div>`;

        if (typeof lucide !== 'undefined') lucide.createIcons();
    },
};
