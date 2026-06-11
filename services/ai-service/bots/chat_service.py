"""
Multi-bot Chat Service.
Routes each conversation to the correct category-specific bot.
"""
import uuid
from typing import Dict, List, Optional
from datetime import datetime

from bots.rag_engine import get_rag_engine
from bots.category_prompts import CATEGORY_SUGGESTIONS
import config


class ProductChatService:
    """Manages multi-category chat sessions with isolated bots."""

    def __init__(self):
        self.rag = get_rag_engine()
        # Sessions keyed by (session_id, category_id)
        self._sessions: Dict[str, List[Dict]] = {}

    def _session_key(self, session_id: str, category_id: str) -> str:
        return f"{category_id}::{session_id}"

    async def chat(
        self,
        message: str,
        category_id: str,
        session_id: Optional[str] = None,
        customer_id: Optional[str] = None,
    ) -> Dict:
        """Process a message with the category-specific bot."""
        if category_id not in config.VALID_CATEGORY_IDS:
            return {
                "session_id": session_id or "error",
                "answer": f"⚠️ Danh mục '{category_id}' không hợp lệ.",
                "sources": [],
                "suggestions": [],
                "category": category_id,
                "timestamp": datetime.utcnow().isoformat(),
            }

        if not session_id:
            session_id = f"{category_id[:3]}-{uuid.uuid4().hex[:10]}"

        key = self._session_key(session_id, category_id)
        history = self._sessions.get(key, [])

        # Generate response from isolated category bot
        result = await self.rag.generate(
            query=message,
            category_id=category_id,
            chat_history=history,
        )

        # Save to session
        now = datetime.utcnow().isoformat()
        history.append({"role": "user", "content": message, "timestamp": now})
        history.append({"role": "assistant", "content": result["answer"], "timestamp": now})
        self._sessions[key] = history

        # Generate suggestions
        suggestions = self._get_suggestions(category_id)

        return {
            "session_id": session_id,
            "answer": result["answer"],
            "sources": result["sources"],
            "suggestions": suggestions,
            "category": category_id,
            "category_name": config.CATEGORIES[category_id]["name"],
            "customer_id": customer_id,
            "timestamp": now,
        }

    def _get_suggestions(self, category_id: str) -> List[str]:
        """Return contextual suggestions for the category."""
        import random
        suggestions = CATEGORY_SUGGESTIONS.get(category_id, [])
        return random.sample(suggestions, min(3, len(suggestions)))

    def get_suggested_questions(self, category_id: str) -> List[str]:
        return CATEGORY_SUGGESTIONS.get(category_id, [])

    def new_session(self, category_id: str) -> str:
        """Create a new session ID for a category."""
        return f"{category_id[:3]}-{uuid.uuid4().hex[:10]}"


# Singleton
_service = None


def get_chat_service() -> ProductChatService:
    global _service
    if _service is None:
        _service = ProductChatService()
    return _service
