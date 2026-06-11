"""
Chat Service - FastAPI entry point.
RAG Chatbot with Ollama local LLM.
"""
import sys
import os
from pathlib import Path

# Ensure chat service dir is first in sys.path
_chat_dir = str(Path(__file__).resolve().parent)
if _chat_dir not in sys.path:
    sys.path.insert(0, _chat_dir)

# Add analytics service to path (at end) for models.predictor import
_analytics_dir = str(Path(__file__).resolve().parent.parent / 'analytics')
if _analytics_dir not in sys.path:
    sys.path.append(_analytics_dir)

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import config
from data.database import MongoDB


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 50)
    print("🤖 Starting Chat Service...")
    print("=" * 50)

    db = await MongoDB.get_instance()
    print("  ✓ MongoDB connected")

    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    stats = kb.get_stats()
    if stats["total_chunks"] == 0:
        print("  ⚠️  KB empty, building index...")
        kb.build_index(force_rebuild=True)
    else:
        print(f"  ✓ KB loaded: {stats['total_chunks']} chunks")

    from rag.rag_engine import get_rag_engine
    get_rag_engine()
    print(f"  ✓ RAG Engine ready (Ollama: {config.OLLAMA_MODEL} @ {config.OLLAMA_BASE_URL})")

    print(f"\n✅ Chat Service ready at :{config.APP_PORT}\n")
    yield

    db_instance = await MongoDB.get_instance()
    await db_instance.close()


app = FastAPI(
    title="Chat Service",
    description="RAG Chatbot với Ollama local LLM",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from api.routes_chat import router as chat_router
from api.routes_compat import router as compat_router
app.include_router(chat_router)
app.include_router(compat_router)


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "chat-service", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.APP_HOST, port=config.APP_PORT, reload=config.DEBUG)
