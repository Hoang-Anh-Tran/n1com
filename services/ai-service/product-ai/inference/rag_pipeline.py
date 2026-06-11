"""
RAG Pipeline — End-to-end inference service.
Kết hợp Tokenizer, Encoder, VectorStore, và Generator (Custom PyTorch).
"""
import sys
import re
import torch
import numpy as np
from typing import List, Dict, Tuple
from pathlib import Path

SERVICE_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(SERVICE_DIR))

from ai.models.config import (
    ENCODER_CKPT, GENERATOR_CKPT, TOKENIZER_VOCAB,
    RAG_CONFIG, INFERENCE_CONFIG
)
from ai.models.tokenizer import BPETokenizer
from ai.models.encoder import load_encoder
from ai.models.generator import load_generator
from ai.vector_store.store import get_vector_store


class CustomRAGPipeline:
    """End-to-End RAG từ các model PyTorch tự xây."""
    
    def __init__(self, device: str = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        print(f"[RAG Pipeline] Initializing on {self.device.upper()}...")
        
        # 1. Load Tokenizer
        if not TOKENIZER_VOCAB.exists():
            raise FileNotFoundError(f"Missing tokenizer at {TOKENIZER_VOCAB}")
        self.tokenizer = BPETokenizer.load(str(TOKENIZER_VOCAB))
        
        # 2. Load Encoder (Embedding model)
        if not ENCODER_CKPT.exists():
            raise FileNotFoundError(f"Missing encoder at {ENCODER_CKPT}")
        self.encoder = load_encoder(str(ENCODER_CKPT), self.device)
        self.encoder.eval()
        
        # 3. Load Vector Store
        self.vector_store = get_vector_store()
        
        # 4. Load Generator (LLM) - Optional. 
        # Cứ cho phép None nếu Generator chưa train xong, để test retrieval trước.
        if GENERATOR_CKPT.exists():
            self.generator = load_generator(str(GENERATOR_CKPT), self.device)
            self.generator.eval()
            self._has_generator = True
        else:
            print("⚠️ Generator checkpoint not found. Operating in RETRIEVAL-ONLY mode.")
            self.generator = None
            self._has_generator = False

    @torch.no_grad()
    def embed_query(self, query: str) -> np.ndarray:
        """Dùng BiTransformer Encoder để embed câu hỏi."""
        ids = self.tokenizer.encode(query, max_length=128, truncation=True)
        input_ids = torch.tensor([ids], dtype=torch.long).to(self.device)
        attn_mask = torch.ones_like(input_ids, dtype=torch.float).to(self.device)
        
        embedding = self.encoder(input_ids, attn_mask)
        embedding = embedding.squeeze(0).cpu().numpy()
        return embedding
        
    def retrieve(self, query: str, category_id: str, top_k: int = None) -> List[Dict]:
        """TÌm kiếm ngữ cảnh trong Vector Store (anti-hallucination per category)."""
        if not self.vector_store.is_built(category_id):
            return []
            
        top_k = top_k or RAG_CONFIG["top_k"]
        query_emb = self.embed_query(query)
        results = self.vector_store.search(query_emb, category_id, top_k=top_k)
        
        # --- [SAFEGUARD: KEYWORD FILTER] ---
        # Kiểm tra xem tài liệu retrieved có chứa từ khóa quan trọng không.
        # Giúp loại bỏ trường hợp 'high similarity' nhưng lạc đề hoàn toàn.
        query_keywords = set(re.findall(r'\w+', query.lower()))
        # Loại bỏ stopwords cơ bản (tôi, là, gì, sao, thế, nào...)
        stopwords = {"tôi", "là", "gì", "sao", "thế", "nào", "có", "không", "bạn", "cho", "của", "và"}
        important_keywords = query_keywords - stopwords
        
        filtered_results = []
        for doc in results:
            doc_text_lower = doc["text"].lower()
            match_count = sum(1 for kw in important_keywords if kw in doc_text_lower)
            
            # Penalize nếu không có từ khóa quan trọng nào khớp
            score = doc["score"]
            if len(important_keywords) > 0:
                if match_count == 0:
                    score *= 0.1 # Phạt nặng 90% nếu không trùng từ khóa nào
                else:
                    # Thưởng thêm cho độ phủ từ khóa (Keyword Boost)
                    score *= (1.0 + 0.2 * (match_count / len(important_keywords)))
            
            doc["score"] = score
            filtered_results.append(doc)
            
        # Re-sort
        filtered_results.sort(key=lambda x: x["score"], reverse=True)
        
        # --- [SAFEGUARD: SIMILARITY GAP FILTER] ---
        if not filtered_results:
            return []
            
        # --- [SAFEGUARD 2: BRAND/KEYWORD ENFORCEMENT] ---
        # Chỉ áp dụng nếu trong query có từ khóa VIẾT HOA thực sự (Thương hiệu/Tên riêng)
        # Bỏ qua từ viết hoa ở ĐẦU câu.
        potential_brands = []
        words = query.split()
        for w in words[1:]: # Bỏ qua từ đầu tiên
            clean_w = re.sub(r'[^\w]', '', w)
            if clean_w and clean_w[0].isupper() and len(clean_w) >= 3:
                potential_brands.append(clean_w.lower())
        
        best_score = filtered_results[0]["score"]
        final_results = []
        for r in filtered_results:
            # Lọc theo gap - nới lỏng từ 0.7 lên 0.6
            if r["score"] < best_score * 0.6:
                continue
                
            # Lọc theo brand (nếu có brand thực sự trong query)
            if potential_brands:
                doc_text_low = r["text"].lower()
                # Kiểm tra xem có chứa BẤT KỲ brand nào không
                match_brand = any(b in doc_text_low for b in potential_brands)
                if not match_brand:
                    # Nếu trượt brand mà score không cực cao (>0.85) -> Loại bỏ
                    if r["score"] < 0.85:
                        continue
            
            final_results.append(r)
            
        return final_results[:3]

    def _build_prompt(self, query: str, context: str, category_name: str) -> str:
        """Tạo prompt cho Custom GPT Generator."""
        # Giống format lúc fine-tune phase 2
        return (
            f"Bạn là chuyên gia tư vấn {category_name}. "
            f"Dựa trên thông tin sau:\n\n{context}\n\n"
            f"Câu hỏi: {query}\n"
            f"Câu trả lời:"
        )

    @torch.no_grad()
    def generate_answer(self, query: str, category_id: str, history: List[Dict] = None) -> Tuple[str, List[Dict]]:
        """
        Luồng chính RAG:
        1. Embed Query
        2. Vector Search (Retrieve chunks) + Strict Expertise Check
        3. Build Context & Structured Answer
        4. Optional Generator Refinement
        """
        # 1. & 2. Retrieve
        retrieved_docs = self.retrieve(query, category_id)
        
        from ai.training.dataset import CATEGORY_NAMES
        cat_name = CATEGORY_NAMES.get(category_id, category_id)

        # --- [STRICT EXPERTISE CHECK] ---
        # Nếu không có tài liệu nào đủ độ tin cậy (> similarity_threshold)
        if not retrieved_docs:
            refusal = (
                f"### 🛡️ Thông báo Chuyên môn\n\n"
                f"Xin lỗi, tôi là chuyên gia tư vấn về **{cat_name}**. "
                f"Câu hỏi của bạn có vẻ nằm ngoài phạm vi kiến thức hiện tại của tôi hoặc không thuộc lĩnh vực tôi am hiểu. "
                f"Vì tính chính xác, tôi xin phép **từ chối** trả lời câu hỏi này để tránh tư vấn sai lệch."
            )
            return refusal, []

        highest_score = retrieved_docs[0]["score"]
        # Thêm một lớp kiểm tra cứng ở đây (similarity_threshold đã được set lên 0.45 trong config)
        from ai.models.config import VECTOR_STORE_CONFIG
        if highest_score < VECTOR_STORE_CONFIG["similarity_threshold"]:
            refusal = (
                f"### ⚠️ Độ tin cậy thấp\n\n"
                f"Thông tin tìm thấy về '{query}' có độ tin cậy thấp ({highest_score:.2f}). "
                f"Để đảm bảo an toàn và chuyên nghiệp, tôi không thể tư vấn dựa trên dữ liệu không chắc chắn này. "
                f"Vui lòng đặt câu hỏi cụ thể hơn về **{cat_name}**."
            )
            return refusal, retrieved_docs

        # 3. --- [STRUCTURED ANSWER BUILDER] ---
        answer_parts = [f"### 🏥 Tư vấn {cat_name}"]
        answer_parts.append(f"Dựa vào kiến thức chuyên môn, tôi xin gửi đến bạn thông tin sau:")

        # Ưu tiên lấy những thông tin quan trọng nhất
        for i, doc in enumerate(retrieved_docs[:3]):
            content = doc["text"].strip()
            # Thực hiện một số định dạng cơ bản
            lines = content.split("\n")
            formatted_content = "\n".join([f"  {line.strip()}" for line in lines if line.strip()])
            answer_parts.append(f"**Thông tin {i+1}**:\n{formatted_content}")

        structured_answer = "\n\n".join(answer_parts)
        
        # 4. --- [GENERATOR REFINEMENT - DISABLED BY USER REQUEST] ---
        # Ta tạm thời bỏ tóm tắt để ưu tiên độ chính xác 100% từ Knowledge Base.
        
        return structured_answer, retrieved_docs


# ── Testing directly ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    """Test script để chạy thử RAG pipeline độc lập."""
    print("Testing Custom RAG Pipeline...")
    pipeline = CustomRAGPipeline()
    
    cat = "dien_tu"
    q = "Điện thoại nào tốt nhất dưới 10 triệu?"
    
    print(f"\n[Category: {cat}]")
    print(f"Query: '{q}'\n")
    
    if pipeline.vector_store.is_built(cat):
        answer, sources = pipeline.generate_answer(q, cat)
        print("===" * 20)
        print(f"ANSWER:\n{answer}")
        print("===" * 20)
        print("SOURCES:")
        for i, s in enumerate(sources):
            print(f"[{i+1}] Score: {s['score']:.4f} | Source: {s['metadata']}")
            print(f"    Excerpt: {s['text'][:150]}...")
    else:
        print(f"Vector store for {cat} is not built yet.")
        print("Run: python -m ai.vector_store.indexer")
