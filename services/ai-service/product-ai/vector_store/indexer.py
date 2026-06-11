"""
Indexer — đọc KB documents, encode bằng custom encoder, lưu vào custom vector store.

Chạy sau khi train encoder:
    python -m ai.vector_store.indexer
    python -m ai.vector_store.indexer --category dien_tu  # rebuild 1 category
    python -m ai.vector_store.indexer --force             # rebuild all
"""
import sys
import re
import json
from pathlib import Path
from typing import List, Dict

SERVICE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(SERVICE_DIR))

import numpy as np
import torch

from ai.models.config import (
    ENCODER_CKPT, TOKENIZER_VOCAB, VECTOR_STORE_CONFIG,
)
from ai.models.tokenizer import BPETokenizer
from ai.models.encoder import load_encoder
from ai.vector_store.store import CategoryVectorStore, MultiCategoryVectorStore

KB_DIR = SERVICE_DIR / "knowledge_base" / "documents"

CATEGORY_NAMES = {
    "y_te":       "Y tế & Dược phẩm",
    "dien_tu":    "Điện tử & Công nghệ",
    "thoi_trang": "Thời trang & Trang sức",
    "do_choi":    "Đồ chơi & Trẻ em",
    "nha_cua":    "Nhà cửa & Nội thất",
    "the_thao":   "Thể thao & Outdoor",
    "sach":       "Sách & Văn phòng phẩm",
    "lam_dep":    "Làm đẹp & Skincare",
    "thuc_pham":  "Thực phẩm & Đồ uống",
    "o_to":       "Ô tô & Xe máy",
}


# ── Text Chunker ──────────────────────────────────────────────────────────────

def chunk_document(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """Chunk document thành passages."""
    chunk_size = chunk_size or VECTOR_STORE_CONFIG["chunk_size"]
    overlap    = overlap    or VECTOR_STORE_CONFIG["chunk_overlap"]

    # Tách tại heading, paragraph, hay sentence
    splits = re.split(r"(?<=[.!?])\s+|\n{2,}|(?=##\s)", text)
    chunks = []
    current = []
    current_len = 0

    for seg in splits:
        seg = seg.strip()
        if not seg:
            continue
        if current_len + len(seg) > chunk_size and current:
            chunks.append(" ".join(current))
            # Overlap
            overlap_segs = []
            ol = 0
            for s in reversed(current):
                if ol + len(s) > overlap:
                    break
                overlap_segs.insert(0, s)
                ol += len(s)
            current = overlap_segs
            current_len = sum(len(s) for s in current)
        current.append(seg)
        current_len += len(seg)

    if current:
        chunks.append(" ".join(current))

    return [c for c in chunks if len(c) > 20]


# ── Encoder Wrapper ───────────────────────────────────────────────────────────

class EmbeddingEncoder:
    """Wrapper quanh encoder model để encode text → numpy vectors."""

    def __init__(self, tokenizer: BPETokenizer, encoder, device: str = "cpu"):
        self.tokenizer = tokenizer
        self.encoder = encoder
        self.device = device
        self.encoder.eval()

    @torch.no_grad()
    def encode_batch(self, texts: List[str], max_length: int = 128) -> np.ndarray:
        """
        Encode list of texts → numpy array (N, dim).
        Tự động batch để tránh OOM.
        """
        all_embeddings = []
        batch_size = 32

        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i: i + batch_size]
            ids, masks = self.tokenizer.encode_batch(
                batch_texts, max_length=max_length, padding=True, truncation=True
            )
            input_ids = torch.tensor(ids, dtype=torch.long).to(self.device)
            attn_mask = torch.tensor(masks, dtype=torch.float).to(self.device)

            embeddings = self.encoder(input_ids, attn_mask)  # (B, dim)
            all_embeddings.append(embeddings.cpu().numpy())

        return np.vstack(all_embeddings)  # (N, dim)


# ── Build Index ───────────────────────────────────────────────────────────────

def build_category_index(
    category_id: str,
    embedding_encoder: EmbeddingEncoder,
    force: bool = False,
) -> Dict:
    """Build vector store index cho một category."""
    store = CategoryVectorStore(category_id)

    if store.is_built and not force:
        store.load()
        print(f"  [skip] [{category_id}] Already indexed ({len(store)} chunks). Use --force to rebuild.")
        return {"category": category_id, "status": "skipped", "chunks": len(store)}

    # Load documents
    cat_dir = KB_DIR / category_id
    if not cat_dir.exists():
        print(f"  ⚠️  [{category_id}] No documents dir: {cat_dir}")
        return {"category": category_id, "status": "no_docs", "chunks": 0}

    documents = list(cat_dir.glob("*.md"))
    if not documents:
        print(f"  ⚠️  [{category_id}] No .md files found")
        return {"category": category_id, "status": "empty", "chunks": 0}

    all_texts, all_meta = [], []
    for doc_path in documents:
        content = doc_path.read_text(encoding="utf-8")
        chunks = chunk_document(content)
        doc_name = doc_path.stem.replace("_", " ").title()

        for i, chunk in enumerate(chunks):
            all_texts.append(chunk)
            all_meta.append({
                "source": doc_path.name,
                "document": doc_name,
                "category": category_id,
                "category_name": CATEGORY_NAMES.get(category_id, category_id),
                "chunk_index": i,
            })

    if not all_texts:
        return {"category": category_id, "status": "empty", "chunks": 0}

    print(f"  📄 [{category_id}] {len(documents)} files → {len(all_texts)} chunks")
    print(f"     Encoding...", end=" ", flush=True)

    # Encode
    embeddings = embedding_encoder.encode_batch(all_texts, max_length=128)

    print(f"done! Shape: {embeddings.shape}")

    # Store
    store.clear()
    store.add(embeddings, all_texts, all_meta)
    store.save()

    return {
        "category": category_id,
        "status": "built",
        "documents": len(documents),
        "chunks": len(all_texts),
        "embedding_shape": list(embeddings.shape),
    }


def build_all_indexes(force: bool = False) -> Dict:
    """Build vector indexes cho tất cả 10 categories."""
    print("\n" + "="*60)
    print("Building Vector Store Indexes (Custom Encoder)")
    print("="*60)

    # Load tokenizer + encoder
    if not TOKENIZER_VOCAB.exists():
        raise FileNotFoundError(f"Tokenizer not found: {TOKENIZER_VOCAB}. Run train_encoder.py first.")
    if not ENCODER_CKPT.exists():
        raise FileNotFoundError(f"Encoder checkpoint not found: {ENCODER_CKPT}. Run train_encoder.py first.")

    device = "cuda" if torch.cuda.is_available() else "cpu"

    tokenizer = BPETokenizer.load(str(TOKENIZER_VOCAB))
    encoder   = load_encoder(str(ENCODER_CKPT), device=device)

    emb_encoder = EmbeddingEncoder(tokenizer, encoder, device)

    results = {}
    for cat_id in CATEGORY_NAMES:
        results[cat_id] = build_category_index(cat_id, emb_encoder, force=force)

    # Summary
    print("\n" + "="*60)
    print("Indexing Summary:")
    total_chunks = 0
    for cat_id, r in results.items():
        status = r["status"]
        chunks = r.get("chunks", 0)
        total_chunks += chunks
        print(f"  {CATEGORY_NAMES.get(cat_id, cat_id):30s} → {status:8s} ({chunks} chunks)")

    print(f"\n  Total chunks indexed: {total_chunks}")
    print("="*60)

    return results


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build vector store indexes from KB documents")
    parser.add_argument("--force",    action="store_true", help="Rebuild tất cả dù đã có index")
    parser.add_argument("--category", type=str, default=None, help="Chỉ build một category cụ thể")
    args = parser.parse_args()

    if args.category:
        # Build một category
        if not TOKENIZER_VOCAB.exists() or not ENCODER_CKPT.exists():
            print("❌ Cần train encoder trước: python -m ai.training.train_encoder")
            sys.exit(1)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        tokenizer = BPETokenizer.load(str(TOKENIZER_VOCAB))
        encoder   = load_encoder(str(ENCODER_CKPT), device)
        emb_enc   = EmbeddingEncoder(tokenizer, encoder, device)
        r = build_category_index(args.category, emb_enc, force=args.force)
        print(f"\nResult: {r}")
    else:
        results = build_all_indexes(force=args.force)
        print("\n✅ Done! Bước tiếp theo:")
        print("   python -m ai.inference.rag_pipeline  # Test RAG end-to-end")
