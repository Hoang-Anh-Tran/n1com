"""
Chat API endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from rag.chat_service import get_chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    customer_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: List[str]
    suggestions: List[str]
    customer_id: Optional[str] = None
    timestamp: str


@router.post("", response_model=ChatResponse)
async def send_message(req: ChatRequest):
    """Send a message to the AI consultation chatbot."""
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    service = get_chat_service()
    result = await service.chat(
        message=req.message,
        session_id=req.session_id,
        customer_id=req.customer_id,
    )
    return ChatResponse(**result)


@router.get("/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session."""
    service = get_chat_service()
    history = await service.get_history(session_id)
    if not history:
        return {"session_id": session_id, "messages": []}
    return history


@router.delete("/history/{session_id}")
async def delete_chat_history(session_id: str):
    """Delete chat history for a session."""
    service = get_chat_service()
    return await service.delete_history(session_id)


@router.get("/suggestions")
async def get_suggestions():
    """Get initial suggested questions."""
    service = get_chat_service()
    return {"suggestions": service.get_suggested_questions()}
