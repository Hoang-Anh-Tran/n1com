"""
Chat Service - Orchestrates the full consultation experience.
Integrates RAG engine with behavior predictions and session management.
"""
import sys
import os
import uuid
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path

# Ensure the analytics service directory is on sys.path so that
# `models.predictor` resolves to ai-service/analytics/models/predictor.py.
# This guard is needed because chat_service.py may be imported before
# main.py has a chance to mutate sys.path.
_analytics_dir = str(Path(__file__).resolve().parent.parent.parent / "analytics")
if _analytics_dir not in sys.path:
    sys.path.insert(0, _analytics_dir)

from rag.rag_engine import get_rag_engine
from rag.prompts import BEHAVIOR_CONTEXT_TEMPLATE, SUGGESTED_QUESTIONS
# pyrefly: ignore [missing-import]
from models.predictor import BehaviorPredictor
from data.database import MongoDB


class ChatService:
    """Orchestrates the consultation chatbot experience."""

    def __init__(self):
        self.rag = get_rag_engine()
        self.predictor = BehaviorPredictor.get_instance()
        # In-memory session cache (for fast access; persisted to MongoDB)
        self._sessions: Dict[str, List[Dict]] = {}

    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        customer_id: Optional[str] = None,
    ) -> Dict:
        """
        Process a chat message and return AI response.

        Args:
            message: User's message
            session_id: Chat session ID (created if None)
            customer_id: Optional customer ID for personalization

        Returns:
            Dict with response, session_id, sources, suggestions
        """
        if not session_id:
            session_id = f"chat-{uuid.uuid4().hex[:12]}"

        # Get chat history
        history = self._sessions.get(session_id, [])

        # Build behavior context if customer is identified
        behavior_context = None
        if customer_id:
            behavior_context = await self._get_behavior_context(customer_id)

        # Generate response via RAG
        result = await self.rag.generate(
            query=message,
            # pyrefly: ignore [bad-argument-type]
            behavior_context=behavior_context,
            chat_history=history,
        )

        # Save to session
        history.append({"role": "user", "content": message, "timestamp": datetime.utcnow().isoformat()})
        history.append({"role": "assistant", "content": result["answer"], "timestamp": datetime.utcnow().isoformat()})
        self._sessions[session_id] = history

        # Persist to MongoDB
        try:
            db = await MongoDB.get_instance()
            await db.save_chat_message(session_id, "user", message, customer_id)
            await db.save_chat_message(session_id, "assistant", result["answer"], customer_id)
        except Exception as e:
            print(f"[Chat] Warning: Failed to persist chat message: {e}")

        # Generate contextual suggestions
        suggestions = self._get_suggestions(message, result["answer"])

        return {
            "session_id": session_id,
            "answer": result["answer"],
            "sources": result["sources"],
            "suggestions": suggestions,
            "customer_id": customer_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

    async def _get_behavior_context(self, customer_id: str) -> Optional[str]:
        """Get behavior-based context for a customer."""
        try:
            db = await MongoDB.get_instance()
            customer = await db.get_customer(customer_id)
            interactions = await db.get_interaction_sequences(customer_id, limit=50)

            if not customer:
                return None

            prediction = self.predictor.predict(interactions, customer)

            # Format behavior context
            recommended = ", ".join(
                [item["product_id"] for item in prediction.get("next_items", [])[:3]]
            ) or "Chưa xác định"

            top_cats = ", ".join(
                prediction.get("top_categories", {}).keys()
            ) or "Đa dạng"

            context = BEHAVIOR_CONTEXT_TEMPLATE.format(
                customer_info=f"{customer.get('name', 'N/A')} (ID: {customer_id})",
                purchase_prob=f"{prediction['purchase_probability'] * 100:.1f}",
                segment=prediction["predicted_segment"],
                churn_risk=f"{prediction['churn_risk'] * 100:.1f}",
                recommended_items=recommended,
                top_categories=top_cats,
            )
            return context

        except Exception as e:
            print(f"[Chat] Warning: Failed to get behavior context: {e}")
            return None

    def _get_suggestions(self, query: str, answer: str) -> List[str]:
        """Generate contextual follow-up suggestions."""
        # Simple keyword-based suggestions
        query_lower = query.lower()

        if any(w in query_lower for w in ["điện thoại", "iphone", "samsung", "phone"]):
            return [
                "So sánh với model khác?",
                "Có phụ kiện nào đi kèm không?",
                "Chương trình trả góp như thế nào?",
            ]
        elif any(w in query_lower for w in ["laptop", "macbook", "dell", "lenovo"]):
            return [
                "Cấu hình chi tiết hơn?",
                "Có bảo hành mở rộng không?",
                "Phụ kiện nên mua kèm?",
            ]
        elif any(w in query_lower for w in ["đổi trả", "trả hàng", "hoàn tiền"]):
            return [
                "Thời gian hoàn tiền bao lâu?",
                "Có cần giữ hộp không?",
                "Sản phẩm lỗi thì xử lý thế nào?",
            ]
        elif any(w in query_lower for w in ["khuyến mãi", "giảm giá", "sale", "voucher"]):
            return [
                "Mã giảm giá áp dụng cho sản phẩm nào?",
                "Khi nào có Flash Sale tiếp?",
                "Combo tiết kiệm đang có?",
            ]
        elif any(w in query_lower for w in ["giao hàng", "ship", "vận chuyển"]):
            return [
                "Giao hỏa tốc có không?",
                "Phí ship bao nhiêu?",
                "Theo dõi đơn hàng ở đâu?",
            ]
        else:
            # Return global suggestions
            import random
            return random.sample(SUGGESTED_QUESTIONS, min(3, len(SUGGESTED_QUESTIONS)))

    async def get_history(self, session_id: str) -> Optional[Dict]:
        """Get chat history for a session."""
        # Check cache first
        if session_id in self._sessions:
            return {
                "session_id": session_id,
                "messages": self._sessions[session_id],
            }

        # Fall back to MongoDB
        try:
            db = await MongoDB.get_instance()
            history = await db.get_chat_history(session_id)
            if history:
                self._sessions[session_id] = history.get("messages", [])
            return history
        except Exception:
            return None

    async def delete_history(self, session_id: str) -> Dict:
        """Delete chat history for a session."""
        if session_id in self._sessions:
            del self._sessions[session_id]

        try:
            db = await MongoDB.get_instance()
            await db.delete_chat_history(session_id)
        except Exception:
            pass

        return {"status": "success", "message": f"Session {session_id} deleted"}

    def get_suggested_questions(self) -> List[str]:
        """Get initial suggested questions."""
        return SUGGESTED_QUESTIONS


# Singleton
_chat_service = None


def get_chat_service() -> ChatService:
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service
