/**
 * Dashboard.js - Dashboard page with charts and stats
 */

const Dashboard = {
    charts: {},
    loaded: false,

    async load() {
        if (this.loaded) return;
        try {
            const data = await API.get('/api/analytics/dashboard');
            this.renderStats(data);
            this.renderRevenueChart(data.revenue_monthly);
            this.renderSegmentsChart(data.segments);
            this.renderActionsChart(data.action_distribution);
            this.renderTopProducts(data.top_products);
            this.loaded = true;
        } catch (err) {
            console.error('Dashboard load error:', err);
            showToast('Không thể tải dữ liệu dashboard', 'error');
        }
    },

    async refresh() {
        this.loaded = false;
        // Destroy existing charts
        Object.values(this.charts).forEach(c => c.destroy && c.destroy());
        this.charts = {};
        await this.load();
        showToast('Dashboard đã được làm mới', 'success');
    },

    renderStats(data) {
        document.getElementById('stat-customers').textContent = formatNumber(data.customers);
        document.getElementById('stat-products').textContent = formatNumber(data.products);
        document.getElementById('stat-orders').textContent = formatNumber(data.orders);
        document.getElementById('stat-revenue').textContent = formatCurrency(data.total_revenue);
    },

    renderRevenueChart(monthly) {
        const ctx = document.getElementById('chart-revenue');
        if (!ctx || !monthly.length) return;

        if (this.charts.revenue) this.charts.revenue.destroy();

        const labels = monthly.map(m => m.month);
        const revenues = monthly.map(m => m.revenue);
        const orders = monthly.map(m => m.orders);

        this.charts.revenue = new Chart(ctx, {
            type: 'line',
            data: {
                labels,
                datasets: [
                    {
                        label: 'Doanh thu (VNĐ)',
                        data: revenues,
                        borderColor: '#6c63ff',
                        backgroundColor: 'rgba(108, 99, 255, 0.1)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 4,
                        pointHoverRadius: 7,
                        borderWidth: 2,
                        yAxisID: 'y',
                    },
                    {
                        label: 'Số đơn hàng',
                        data: orders,
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.1)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                        borderWidth: 2,
                        yAxisID: 'y1',
                    },
                ],
            },
            options: {
                responsive: true,
                interaction: { mode: 'index', intersect: false },
                scales: {
                    y: {
                        position: 'left',
                        ticks: {
                            callback: v => formatCurrency(v),
                        },
                        grid: { color: 'rgba(255,255,255,0.03)' },
                    },
                    y1: {
                        position: 'right',
                        grid: { drawOnChartArea: false },
                    },
                    x: {
                        grid: { color: 'rgba(255,255,255,0.03)' },
                    },
                },
                plugins: {
                    tooltip: {
                        backgroundColor: 'rgba(15, 15, 35, 0.95)',
                        titleFont: { weight: '600' },
                        padding: 12,
                        borderColor: 'rgba(108,99,255,0.3)',
                        borderWidth: 1,
                        callbacks: {
                            label: ctx => {
                                if (ctx.datasetIndex === 0) {
                                    return ` Doanh thu: ${Number(ctx.parsed.y).toLocaleString('vi-VN')} VNĐ`;
                                }
                                return ` Đơn hàng: ${ctx.parsed.y}`;
                            },
                        },
                    },
                },
            },
        });
    },

    renderSegmentsChart(segments) {
        const ctx = document.getElementById('chart-segments');
        if (!ctx || !segments.length) return;

        if (this.charts.segments) this.charts.segments.destroy();

        const colors = ['#f59e0b', '#6c63ff', '#3b82f6', '#10b981', '#ef4444'];

        this.charts.segments = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: segments.map(s => s.name),
                datasets: [{
                    data: segments.map(s => s.count),
                    backgroundColor: colors,
                    borderColor: '#0a0a1a',
                    borderWidth: 3,
                    hoverOffset: 8,
                }],
            },
            options: {
                responsive: true,
                cutout: '65%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { padding: 16, font: { size: 12 } },
                    },
                    tooltip: {
                        backgroundColor: 'rgba(15, 15, 35, 0.95)',
                        padding: 12,
                        borderColor: 'rgba(108,99,255,0.3)',
                        borderWidth: 1,
                    },
                },
            },
        });
    },

    renderActionsChart(actions) {
        const ctx = document.getElementById('chart-actions');
        if (!ctx || !actions.length) return;

        if (this.charts.actions) this.charts.actions.destroy();

        const actionLabels = {
            'view': 'Xem',
            'click': 'Click',
            'add_to_cart': 'Thêm giỏ',
            'purchase': 'Mua',
            'review': 'Đánh giá',
            'search': 'Tìm kiếm',
            'wishlist': 'Yêu thích',
        };
        const colors = ['#6c63ff', '#3b82f6', '#06b6d4', '#10b981', '#f59e0b', '#ec4899', '#ef4444'];

        this.charts.actions = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: actions.map(a => actionLabels[a.action] || a.action),
                datasets: [{
                    label: 'Số lượng',
                    data: actions.map(a => a.count),
                    backgroundColor: colors.map(c => c + '40'),
                    borderColor: colors,
                    borderWidth: 1,
                    borderRadius: 6,
                    maxBarThickness: 50,
                }],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(15, 15, 35, 0.95)',
                        padding: 12,
                        borderColor: 'rgba(108,99,255,0.3)',
                        borderWidth: 1,
                    },
                },
                scales: {
                    y: {
                        grid: { color: 'rgba(255,255,255,0.03)' },
                        ticks: { callback: v => formatNumber(v) },
                    },
                    x: {
                        grid: { display: false },
                    },
                },
            },
        });
    },

    renderTopProducts(products) {
        const container = document.getElementById('top-products-list');
        if (!container) return;

        container.innerHTML = products.map((p, i) => {
            const rankClass = i === 0 ? 'gold' : i === 1 ? 'silver' : i === 2 ? 'bronze' : '';
            return `
                <div class="top-item">
                    <div class="top-item-rank ${rankClass}">${i + 1}</div>
                    <div class="top-item-info">
                        <div class="top-item-name">${p.name}</div>
                        <div class="top-item-category">${p.category}</div>
                    </div>
                    <div class="top-item-value">${formatCurrency(p.revenue)} ₫</div>
                </div>
            `;
        }).join('');
    },
};
