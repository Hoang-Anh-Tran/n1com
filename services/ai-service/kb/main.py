"""
KB Service - FastAPI entry point.
Knowledge Base management & vector search.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import config


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=" * 50)
    print("📚 Starting KB Service...")
    print("=" * 50)

    from knowledge_base.kb_builder import get_kb_builder
    kb = get_kb_builder()
    stats = kb.get_stats()
    print(f"  ✓ KB ready: {stats['total_chunks']} chunks, {stats['total_documents']} docs")

    print(f"\n✅ KB Service ready at :{config.APP_PORT}\n")
    yield


app = FastAPI(
    title="KB Service",
    description="Quản lý Knowledge Base & vector search",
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

from api.routes_kb import router as kb_router
app.include_router(kb_router)


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "kb-service", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.APP_HOST, port=config.APP_PORT, reload=config.DEBUG)
