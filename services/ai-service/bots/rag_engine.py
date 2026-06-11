"""
RAG Engine for Product Service.
Bây giờ sử dụng Custom PyTorch AI (không còn phụ thuộc LangChain/Ollama).
"""
import asyncio
from typing import List, Dict

import config
from ai.inference.rag_pipeline import CustomRAGPipeline


class ProductRAGEngine:
    """RAG engine sử dụng Custom PyTorch Pipeline."""

    def __init__(self):
        try:
            self.pipeline = CustomRAGPipeline()
            print("[ProductRAG] Custom PyTorch RAG Pipeline initialized successfully.")
        except Exception as e:
            print(f"[ProductRAG] WARNING: Failed to init Custom RAG Pipeline: {e}")
            print(f"[ProductRAG] Did you run the training & indexing scripts?")
            self.pipeline = None

    async def generate(
        self,
        query: str,
        category_id: str,
        chat_history: List[Dict] = None,
    ) -> Dict:
        """
        Xử lý query.
        Vì PyTorch Pipeline hiện là đồng bộ (chạy trên CPU/GPU cùa main thread), 
        ta cho nó chạy trong executor để không block event loop.
        """
        if not self.pipeline:
            # Nếu chưa train file model
            return {
                "answer": "⚠️ Hệ thống AI đang được nâng cấp hoặc chưa được train. Vui lòng thử lại sau.",
                "sources": [],
                "search_results": [],
                "category": category_id,
            }

        # Kiểm tra Vector Store đã build chưa
        if not self.pipeline.vector_store.is_built(category_id):
            return {
                "answer": f"⚠️ Dữ liệu cho danh mục {config.CATEGORIES.get(category_id, {}).get('name', category_id)} chưa được index.",
                "sources": [],
                "search_results": [],
                "category": category_id,
            }

        try:
            # Chạy inference trong background thread
            loop = asyncio.get_event_loop()
            answer, retrieved_docs = await loop.run_in_executor(
                None, lambda: self.pipeline.generate_answer(query, category_id, chat_history)
            )

            # Extract sources
            sources = list(set(
                doc["metadata"].get("document", "Unknown")
                for doc in retrieved_docs
            ))

            search_results_formatted = [
                {
                    "text": doc["text"][:200] + "...",
                    "source": doc["metadata"].get("document", ""),
                    "score": doc["score"],
                }
                for doc in retrieved_docs
            ]

            return {
                "answer": answer,
                "sources": sources,
                "search_results": search_results_formatted,
                "category": category_id,
            }

        except Exception as e:
            error_msg = str(e)
            print(f"[ProductRAG] Error during generation: {error_msg}")
            return {
                "answer": f"⚠️ Lỗi xử lý mô hình AI: {error_msg[:200]}",
                "sources": [],
                "search_results": [],
                "category": category_id,
            }


# Singleton
_engine = None


def get_rag_engine() -> ProductRAGEngine:
    global _engine
    if _engine is None:
        _engine = ProductRAGEngine()
    return _engine
