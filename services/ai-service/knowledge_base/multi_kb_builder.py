"""
Multi-Category Knowledge Base Builder.
Each category gets its OWN isolated ChromaDB collection.
This prevents cross-category contamination (anti-hallucination).
"""
import hashlib
from pathlib import Path
from typing import List, Dict, Optional

import chromadb
from chromadb.config import Settings
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config


class MultiKBBuilder:
    """Manages 10 isolated knowledge base collections — one per product category."""

    def __init__(self):
        self.chroma_client = chromadb.PersistentClient(
            path=str(config.CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collections: Dict[str, any] = {}
        self._embedding_fn = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.RAG_CONFIG["chunk_size"],
            chunk_overlap=config.RAG_CONFIG["chunk_overlap"],
            separators=["\n## ", "\n### ", "\n#### ", "\n\n", "\n", ". ", " "],
            length_function=len,
        )

    def _get_embedding_function(self):
        """Lazy-load embedding function (shared for efficiency)."""
        if self._embedding_fn is None:
            from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
            self._embedding_fn = SentenceTransformerEmbeddingFunction(
                model_name=config.EMBEDDING_MODEL
            )
        return self._embedding_fn

    def get_collection(self, category_id: str):
        """Get (or create) the isolated ChromaDB collection for a category."""
        if category_id not in config.VALID_CATEGORY_IDS:
            raise ValueError(f"Unknown category: {category_id}. Valid: {config.VALID_CATEGORY_IDS}")

        if category_id not in self._collections:
            collection_name = f"kb_{category_id}"
            self._collections[category_id] = self.chroma_client.get_or_create_collection(
                name=collection_name,
                embedding_function=self._get_embedding_function(),
                metadata={"hnsw:space": "cosine", "category": category_id},
            )
        return self._collections[category_id]

    def load_category_documents(self, category_id: str) -> List[Dict]:
        """Load all .md documents from a category's subdirectory."""
        docs_dir = config.KB_DOCS_DIR / category_id
        if not docs_dir.exists():
            print(f"  ⚠️  No documents directory for category: {category_id}")
            return []

        documents = []
        for filepath in sorted(docs_dir.glob("*.md")):
            content = filepath.read_text(encoding="utf-8")
            doc_name = filepath.stem.replace("_", " ").title()
            documents.append({
                "filename": filepath.name,
                "name": doc_name,
                "content": content,
                "category": category_id,
                "source": str(filepath),
                "size": len(content),
            })
        return documents

    def chunk_documents(self, documents: List[Dict]) -> List[Dict]:
        """Split documents into chunks with metadata."""
        chunks = []
        for doc in documents:
            text_chunks = self.text_splitter.split_text(doc["content"])
            for i, chunk_text in enumerate(text_chunks):
                chunk_id = hashlib.md5(
                    f"{doc['category']}:{doc['filename']}:{i}:{chunk_text[:50]}".encode()
                ).hexdigest()

                section = ""
                for line in chunk_text.split("\n"):
                    if line.startswith("#"):
                        section = line.strip("# ").strip()
                        break

                chunks.append({
                    "id": chunk_id,
                    "text": chunk_text,
                    "metadata": {
                        "source": doc["filename"],
                        "document_name": doc["name"],
                        "category": doc["category"],
                        "section": section,
                        "chunk_index": i,
                    },
                })
        return chunks

    def build_category_index(self, category_id: str, force_rebuild: bool = False) -> Dict:
        """Build vector index for a specific category."""
        collection = self.get_collection(category_id)

        if force_rebuild:
            existing = collection.count()
            if existing > 0:
                all_ids = collection.get()["ids"]
                if all_ids:
                    collection.delete(ids=all_ids)
                print(f"  🗑️  Deleted {existing} chunks for [{category_id}]")

        documents = self.load_category_documents(category_id)
        print(f"  📄 [{category_id}] Loaded {len(documents)} documents")

        if not documents:
            return {"status": "empty", "category": category_id, "documents": 0, "chunks": 0}

        chunks = self.chunk_documents(documents)
        print(f"  ✂️  [{category_id}] Created {len(chunks)} chunks")

        # Add in batches
        batch_size = 50
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i: i + batch_size]
            collection.add(
                ids=[c["id"] for c in batch],
                documents=[c["text"] for c in batch],
                metadatas=[c["metadata"] for c in batch],
            )

        total = collection.count()
        return {
            "status": "success",
            "category": category_id,
            "documents": len(documents),
            "chunks": len(chunks),
            "total_in_index": total,
        }

    def build_all_indexes(self, force_rebuild: bool = False) -> Dict:
        """Build indexes for ALL 10 categories."""
        results = {}
        for category_id in config.VALID_CATEGORY_IDS:
            print(f"\n📚 Building index for [{category_id}]...")
            results[category_id] = self.build_category_index(category_id, force_rebuild)
        return results

    def search_category(
        self, query: str, category_id: str, top_k: int = None
    ) -> List[Dict]:
        """
        Search ONLY within the isolated collection for this category.
        This is the core anti-hallucination mechanism.
        """
        if top_k is None:
            top_k = config.RAG_CONFIG["top_k"]

        collection = self.get_collection(category_id)

        # Check if collection has any data
        if collection.count() == 0:
            return []

        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        search_results = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                search_results.append({
                    "text": doc,
                    "metadata": meta,
                    "relevance_score": round(1 - dist, 4),
                })

        return search_results

    def get_category_stats(self, category_id: str) -> Dict:
        """Get stats for a specific category."""
        collection = self.get_collection(category_id)
        documents = self.load_category_documents(category_id)
        return {
            "category_id": category_id,
            "category_name": config.CATEGORIES[category_id]["name"],
            "total_chunks": collection.count(),
            "total_documents": len(documents),
            "documents": [
                {"name": d["name"], "filename": d["filename"], "size_chars": d["size"]}
                for d in documents
            ],
        }

    def get_all_stats(self) -> Dict:
        """Get stats for all 10 categories."""
        return {
            cat_id: self.get_category_stats(cat_id)
            for cat_id in config.VALID_CATEGORY_IDS
        }

    def upsert_document(self, category_id: str, filename: str, content: str) -> Dict:
        """Add or update a document in a category's KB."""
        collection = self.get_collection(category_id)

        # Remove old chunks for this file
        try:
            existing = collection.get(where={"source": filename})
            if existing["ids"]:
                collection.delete(ids=existing["ids"])
        except Exception:
            pass

        # Create and add new chunks
        doc = {
            "filename": filename,
            "name": filename.replace("_", " ").replace(".md", "").title(),
            "content": content,
            "category": category_id,
            "source": filename,
            "size": len(content),
        }
        chunks = self.chunk_documents([doc])

        if chunks:
            collection.add(
                ids=[c["id"] for c in chunks],
                documents=[c["text"] for c in chunks],
                metadatas=[c["metadata"] for c in chunks],
            )

        return {"status": "success", "category": category_id, "filename": filename, "chunks": len(chunks)}

    def delete_document(self, category_id: str, filename: str) -> Dict:
        """Delete all chunks of a document from a category's KB."""
        collection = self.get_collection(category_id)
        existing = collection.get(where={"source": filename})
        if existing["ids"]:
            collection.delete(ids=existing["ids"])
            return {"status": "success", "deleted_chunks": len(existing["ids"])}
        return {"status": "not_found"}


# Singleton
_multi_kb_builder = None


def get_multi_kb_builder() -> MultiKBBuilder:
    global _multi_kb_builder
    if _multi_kb_builder is None:
        _multi_kb_builder = MultiKBBuilder()
    return _multi_kb_builder
