"""
Chat Service — Compatibility routes for frontend.
Maps old FastAPI paths (/api/products/chat) to new chat service paths.
Also includes KB API routes.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(tags=["compat"])


# ─── Compat: /api/products/chat (frontend calls this) ───

class ChatRequest(BaseModel):
    message: str
    category: Optional[str] = None
    session_id: Optional[str] = None
    customer_id: Optional[str] = None


@router.post("/api/products/chat")
async def compat_chat(req: ChatRequest):
    """POST /api/products/chat — Frontend compatibility endpoint."""
    from rag.chat_service import get_chat_service
    service = get_chat_service()
    result = await service.chat(
        message=req.message,
        session_id=req.session_id,
        customer_id=req.customer_id,
    )
    return result


@router.get("/api/products/chat/suggestions/{category_id}")
async def compat_suggestions(category_id: str):
    """GET /api/products/chat/suggestions/<category> — Frontend compatibility."""
    from rag.chat_service import get_chat_service
    service = get_chat_service()
    return {"suggestions": service.get_suggested_questions()}


# ─── KB API Routes ───

@router.get("/api/kb/stats")
async def kb_stats():
    """GET /api/kb/stats — Knowledge Base statistics."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    stats = kb.get_stats()
    return stats


@router.get("/api/kb/documents")
async def kb_list_documents():
    """GET /api/kb/documents — List all KB documents."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    documents = kb.get_documents()
    return {"documents": documents}


@router.get("/api/kb/documents/{filename}")
async def kb_get_document(filename: str):
    """GET /api/kb/documents/<filename> — Get document content."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    doc = kb.get_document(filename)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.post("/api/kb/documents")
async def kb_create_document(data: dict):
    """POST /api/kb/documents — Create a new document."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    result = kb.add_document(data.get("filename", ""), data.get("content", ""))
    return result


@router.put("/api/kb/documents/{filename}")
async def kb_update_document(filename: str, data: dict):
    """PUT /api/kb/documents/<filename> — Update document."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    result = kb.update_document(filename, data.get("content", ""))
    return result


@router.delete("/api/kb/documents/{filename}")
async def kb_delete_document(filename: str):
    """DELETE /api/kb/documents/<filename> — Delete document."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    result = kb.delete_document(filename)
    return result


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@router.post("/api/kb/search")
async def kb_search(req: SearchRequest):
    """POST /api/kb/search — Search knowledge base."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    results = kb.search(req.query, top_k=req.top_k)
    return {"results": results}


@router.post("/api/kb/rebuild")
async def kb_rebuild():
    """POST /api/kb/rebuild — Rebuild KB index."""
    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    result = kb.build_index(force_rebuild=True)
    return result
