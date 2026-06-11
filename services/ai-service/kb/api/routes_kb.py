"""
Knowledge Base management API endpoints.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from knowledge_base.kb_manager import get_kb_manager

router = APIRouter(prefix="/api/kb", tags=["knowledge-base"])


class DocumentCreate(BaseModel):
    filename: str
    content: str


class DocumentUpdate(BaseModel):
    content: str


class SearchRequest(BaseModel):
    query: str
    top_k: Optional[int] = 5


@router.get("/documents")
async def list_documents():
    """List all KB documents."""
    manager = get_kb_manager()
    docs = manager.list_documents()
    return {"documents": docs}


@router.get("/documents/{filename}")
async def get_document(filename: str):
    """Get a specific document content."""
    manager = get_kb_manager()
    doc = manager.get_document(filename)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.post("/documents")
async def create_document(req: DocumentCreate):
    """Create a new KB document."""
    manager = get_kb_manager()
    result = manager.create_document(req.filename, req.content)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result


@router.put("/documents/{filename}")
async def update_document(filename: str, req: DocumentUpdate):
    """Update an existing KB document."""
    manager = get_kb_manager()
    result = manager.update_document(filename, req.content)
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.delete("/documents/{filename}")
async def delete_document(filename: str):
    """Delete a KB document."""
    manager = get_kb_manager()
    result = manager.delete_document(filename)
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.post("/rebuild")
async def rebuild_index():
    """Rebuild the vector search index from all documents."""
    manager = get_kb_manager()
    result = manager.rebuild_index()
    return result


@router.post("/search")
async def search_kb(req: SearchRequest):
    """Search the knowledge base."""
    manager = get_kb_manager()
    results = manager.search(req.query, req.top_k or 5)
    return {"query": req.query, "results": results}


@router.get("/stats")
async def get_stats():
    """Get knowledge base statistics."""
    manager = get_kb_manager()
    return manager.get_stats()
