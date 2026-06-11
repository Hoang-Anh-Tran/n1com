"""
Centralized configuration for KB Service.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# === Paths ===
BASE_DIR = Path(__file__).resolve().parent
KB_DIR = BASE_DIR / "knowledge_base"
KB_DOCS_DIR = KB_DIR / "documents"
CHROMA_DIR = KB_DIR / "chroma_db"

# Create directories
for d in [KB_DOCS_DIR, CHROMA_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# === Embedding ===
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")

# === App ===
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", 8007))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# === RAG Config ===
RAG_CONFIG = {
    "chunk_size": 500,
    "chunk_overlap": 50,
    "top_k": 5,
}

# === ChromaDB ===
CHROMA_COLLECTION = "ecommerce_kb"
