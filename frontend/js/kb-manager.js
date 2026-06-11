/**
 * KB Manager - Knowledge Base management page
 */

const KB = {
    loaded: false,
    editingDoc: null,

    async load() {
        if (this.loaded) return;
        await Promise.all([this.loadStats(), this.loadDocuments()]);
        this.loaded = true;
    },

    async loadStats() {
        try {
            const stats = await API.get('/api/kb/stats');
            document.getElementById('kb-total-docs').textContent = stats.total_documents;
            document.getElementById('kb-total-chunks').textContent = stats.total_chunks;
            document.getElementById('kb-embedding-model').textContent = stats.embedding_model;
        } catch (err) {
            console.error('KB stats error:', err);
        }
    },

    async loadDocuments() {
        try {
            const data = await API.get('/api/kb/documents');
            const container = document.getElementById('kb-documents-list');

            if (data.documents && data.documents.length > 0) {
                container.innerHTML = data.documents.map(doc => `
                    <div class="kb-doc-item">
                        <div class="kb-doc-info">
                            <div class="kb-doc-icon"><i data-lucide="file-text"></i></div>
                            <div>
                                <div class="kb-doc-name">${doc.name}</div>
                                <div class="kb-doc-meta">
                                    <span>${doc.filename}</span>
                                    <span>${(doc.size_chars / 1000).toFixed(1)}K ký tự</span>
                                    <span>${doc.sections} sections</span>
                                    <span>Cập nhật: ${formatDate(doc.modified_at)}</span>
                                </div>
                            </div>
                        </div>
                        <div class="kb-doc-actions">
                            <button class="btn btn-sm btn-outline" onclick="KB.editDocument('${doc.filename}')">
                                <i data-lucide="edit-3" style="width:14px;height:14px;margin-right:4px;"></i> Sửa
                            </button>
                            <button class="btn btn-sm btn-danger" onclick="KB.deleteDocument('${doc.filename}')">
                                <i data-lucide="trash-2" style="width:14px;height:14px;margin-right:4px;"></i> Xóa
                            </button>
                        </div>
                    </div>
                `).join('');
                if (typeof lucide !== 'undefined') lucide.createIcons();
            } else {
                container.innerHTML = `
                    <div class="empty-state">
                        <div class="empty-icon"><i data-lucide="library" style="width:48px;height:48px;"></i></div>
                        <h3>Chưa có document nào</h3>
                        <p>Thêm documents để xây dựng Knowledge Base cho chatbot</p>
                    </div>
                `;
                if (typeof lucide !== 'undefined') lucide.createIcons();
            }
        } catch (err) {
            console.error('Load documents error:', err);
        }
    },

    async search() {
        const query = document.getElementById('kb-search-input').value.trim();
        if (!query) return;

        const resultsContainer = document.getElementById('kb-search-results');
        resultsContainer.style.display = 'block';
        resultsContainer.innerHTML = '<div class="spinner"></div>';

        try {
            const data = await API.post('/api/kb/search', { query, top_k: 5 });

            if (data.results && data.results.length > 0) {
                resultsContainer.innerHTML = data.results.map(r => `
                    <div class="kb-result-item">
                        <div class="kb-result-header">
                            <span class="kb-result-source">${r.metadata.document_name} ${r.metadata.section ? '> ' + r.metadata.section : ''}</span>
                            <span class="kb-result-score">Score: ${(r.relevance_score * 100).toFixed(1)}%</span>
                        </div>
                        <div class="kb-result-text">${r.text}</div>
                    </div>
                `).join('');
            } else {
                resultsContainer.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:20px;">Không tìm thấy kết quả</p>';
            }
        } catch (err) {
            resultsContainer.innerHTML = '<p style="color:var(--accent-red);text-align:center;padding:20px;">Lỗi khi tìm kiếm</p>';
            console.error('KB search error:', err);
        }
    },

    showCreateForm() {
        this.editingDoc = null;
        document.getElementById('kb-editor-title').textContent = 'Thêm Document Mới';
        document.getElementById('kb-doc-filename').value = '';
        document.getElementById('kb-doc-filename').disabled = false;
        document.getElementById('kb-doc-content').value = '';
        document.getElementById('kb-editor-modal').style.display = 'flex';
    },

    async editDocument(filename) {
        try {
            const doc = await API.get(`/api/kb/documents/${filename}`);
            this.editingDoc = filename;
            document.getElementById('kb-editor-title').textContent = `Sửa: ${doc.name}`;
            document.getElementById('kb-doc-filename').value = filename;
            document.getElementById('kb-doc-filename').disabled = true;
            document.getElementById('kb-doc-content').value = doc.content;
            document.getElementById('kb-editor-modal').style.display = 'flex';
        } catch (err) {
            showToast('Không thể tải document', 'error');
        }
    },

    closeEditor() {
        document.getElementById('kb-editor-modal').style.display = 'none';
    },

    async saveDocument() {
        const filename = document.getElementById('kb-doc-filename').value.trim();
        const content = document.getElementById('kb-doc-content').value.trim();

        if (!filename || !content) {
            showToast('Vui lòng điền đầy đủ thông tin', 'error');
            return;
        }

        try {
            if (this.editingDoc) {
                await API.put(`/api/kb/documents/${this.editingDoc}`, { content });
                showToast('Document đã được cập nhật', 'success');
            } else {
                await API.post('/api/kb/documents', { filename, content });
                showToast('Document đã được tạo', 'success');
            }

            this.closeEditor();
            this.loaded = false;
            await this.load();
        } catch (err) {
            showToast('Lỗi khi lưu document: ' + err.message, 'error');
        }
    },

    async deleteDocument(filename) {
        if (!confirm(`Bạn có chắc muốn xóa "${filename}"?`)) return;

        try {
            await API.del(`/api/kb/documents/${filename}`);
            showToast('Document đã được xóa', 'success');
            this.loaded = false;
            await this.load();
        } catch (err) {
            showToast('Lỗi khi xóa document', 'error');
        }
    },

    async rebuildIndex() {
        showToast('Đang rebuild index...', 'info');
        try {
            const result = await API.post('/api/kb/rebuild');
            showToast(`Rebuild thành công: ${result.chunks_created} chunks từ ${result.documents_loaded} documents`, 'success');
            await this.loadStats();
        } catch (err) {
            showToast('Lỗi khi rebuild index', 'error');
        }
    },
};
