"""
Custom Vector Store — tự xây, không dùng ChromaDB.
Lưu embeddings dạng numpy .npy files, tìm kiếm bằng cosine similarity.

Cấu trúc:
  ai/vector_store/data/
    {category_id}.npy        # embeddings matrix (N, 256)
    {category_id}_meta.json  # metadata per chunk
"""
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from ai.models.config import VECTOR_STORE_CONFIG, VECTOR_STORE_DIR


class CategoryVectorStore:
    """
    Vector store cho một category — tất cả embeddings trong RAM.
    Tìm kiếm: cosine similarity (= dot product vì đã L2-normalize).
    """

    def __init__(self, category_id: str, embedding_dim: int = None):
        self.category_id = category_id
        self.dim = embedding_dim or VECTOR_STORE_CONFIG["embedding_dim"]
        self.data_dir = Path(VECTOR_STORE_DIR)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # In-memory storage
        self.embeddings: Optional[np.ndarray] = None  # (N, dim) float32
        self.metadata: List[Dict] = []
        self.texts: List[str] = []

        # Paths
        self._emb_path  = self.data_dir / f"{category_id}.npy"
        self._meta_path = self.data_dir / f"{category_id}_meta.json"

    def add(self, embeddings: np.ndarray, texts: List[str], metadata: List[Dict]) -> None:
        """
        Thêm embeddings vào store.
        embeddings: (N, dim) numpy array — đã L2-normalize
        """
        assert embeddings.shape[1] == self.dim, \
            f"Embedding dim mismatch: got {embeddings.shape[1]}, expected {self.dim}"
        assert len(embeddings) == len(texts) == len(metadata)

        if self.embeddings is None:
            self.embeddings = embeddings.astype(np.float32)
        else:
            self.embeddings = np.vstack([self.embeddings, embeddings.astype(np.float32)])

        self.texts.extend(texts)
        self.metadata.extend(metadata)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = None,
        threshold: float = None,
    ) -> List[Dict]:
        """
        Tìm top-k chunks gần nhất với query_embedding.
        query_embedding: (dim,) — L2 normalized
        Returns: list of {text, metadata, score} sorted by score desc
        """
        if self.embeddings is None or len(self.embeddings) == 0:
            return []

        top_k = top_k or VECTOR_STORE_CONFIG["search_top_k"]
        threshold = threshold or VECTOR_STORE_CONFIG["similarity_threshold"]

        # Cosine similarity = dot product (vì đã normalize)
        # query: (dim,)  embeddings: (N, dim)
        scores = self.embeddings @ query_embedding  # (N,)

        # Top-k indices
        top_k = min(top_k, len(scores))
        top_indices = np.argpartition(scores, -top_k)[-top_k:]
        top_indices = top_indices[np.argsort(scores[top_indices])[::-1]]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            if score < threshold:
                continue
            results.append({
                "text": self.texts[idx],
                "metadata": self.metadata[idx],
                "score": round(score, 4),
                "index": int(idx),
            })

        return results

    def save(self) -> None:
        """Lưu embeddings + metadata ra disk."""
        if self.embeddings is not None:
            np.save(str(self._emb_path), self.embeddings)

        meta = {"texts": self.texts, "metadata": self.metadata}
        with open(str(self._meta_path), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        n = len(self.texts)
        size_mb = self.embeddings.nbytes / 1e6 if self.embeddings is not None else 0
        print(f"  💾 [{self.category_id}] Saved {n} chunks ({size_mb:.2f} MB)")

    def load(self) -> bool:
        """Load từ disk. Returns True nếu thành công."""
        if not self._emb_path.exists() or not self._meta_path.exists():
            return False

        self.embeddings = np.load(str(self._emb_path))
        with open(str(self._meta_path), "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.texts = meta["texts"]
        self.metadata = meta["metadata"]
        return True

    def clear(self) -> None:
        """Xóa toàn bộ data."""
        self.embeddings = None
        self.texts = []
        self.metadata = []
        if self._emb_path.exists():
            self._emb_path.unlink()
        if self._meta_path.exists():
            self._meta_path.unlink()

    def __len__(self) -> int:
        return len(self.texts)

    @property
    def is_built(self) -> bool:
        return self._emb_path.exists() and self._meta_path.exists()


class MultiCategoryVectorStore:
    """
    Quản lý 10 CategoryVectorStore — một per category.
    Đảm bảo query chỉ search trong đúng category (anti-hallucination).
    """

    VALID_CATEGORIES = [
        "y_te", "dien_tu", "thoi_trang", "do_choi", "nha_cua",
        "the_thao", "sach", "lam_dep", "thuc_pham", "o_to"
    ]

    def __init__(self, embedding_dim: int = None):
        self.dim = embedding_dim or VECTOR_STORE_CONFIG["embedding_dim"]
        self._stores: Dict[str, CategoryVectorStore] = {}

    def get_store(self, category_id: str) -> CategoryVectorStore:
        """Get (or lazy-load) store for a category."""
        if category_id not in self.VALID_CATEGORIES:
            raise ValueError(f"Unknown category: {category_id}")

        if category_id not in self._stores:
            store = CategoryVectorStore(category_id, self.dim)
            store.load()  # Load from disk if exists
            self._stores[category_id] = store

        return self._stores[category_id]

    def search(
        self,
        query_embedding: np.ndarray,
        category_id: str,
        top_k: int = None,
    ) -> List[Dict]:
        """Search ONLY in the specified category's vector store."""
        store = self.get_store(category_id)
        if len(store) == 0:
            return []
        return store.search(query_embedding, top_k)

    def is_built(self, category_id: str) -> bool:
        store = CategoryVectorStore(category_id, self.dim)
        return store.is_built

    def get_stats(self) -> Dict:
        stats = {}
        for cat_id in self.VALID_CATEGORIES:
            store = self.get_store(cat_id)
            stats[cat_id] = {
                "chunks": len(store),
                "built": store.is_built,
                "embedding_dim": self.dim,
            }
        return stats


# ── Singleton ─────────────────────────────────────────────────────────────────

_multi_store: Optional[MultiCategoryVectorStore] = None


def get_vector_store() -> MultiCategoryVectorStore:
    global _multi_store
    if _multi_store is None:
        _multi_store = MultiCategoryVectorStore()
    return _multi_store
