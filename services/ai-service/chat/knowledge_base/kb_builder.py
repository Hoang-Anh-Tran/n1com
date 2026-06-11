"""
Knowledge Base Builder.
Loads documents, chunks text, generates embeddings,
and stores them in ChromaDB for RAG retrieval.
"""
import os
import hashlib
from pathlib import Path
from typing import List, Dict, Optional
import datetime

import chromadb
from chromadb.config import Settings
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config


class KnowledgeBaseBuilder:
    """Builds and manages the vector knowledge base."""

    def __init__(self):
        self.chroma_client = chromadb.PersistentClient(
            path=str(config.CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.RAG_CONFIG["chunk_size"],
            chunk_overlap=config.RAG_CONFIG["chunk_overlap"],
            separators=["\n## ", "\n### ", "\n#### ", "\n\n", "\n", ". ", " "],
            length_function=len,
        )
        self._embedding_fn = None

    def _get_embedding_function(self):
        """Lazy-load embedding function."""
        if self._embedding_fn is None:
            from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
            self._embedding_fn = SentenceTransformerEmbeddingFunction(
                model_name=config.EMBEDDING_MODEL
            )
        return self._embedding_fn

    def _get_or_create_collection(self):
        """Get or create the ChromaDB collection."""
        if self.collection is None:
            self.collection = self.chroma_client.get_or_create_collection(
                name=config.CHROMA_COLLECTION,
                embedding_function=self._get_embedding_function(),
                metadata={"hnsw:space": "cosine"},
            )
        return self.collection

    def load_documents(self, docs_dir: Optional[Path] = None) -> List[Dict]:
        """Load all markdown documents from the KB directory."""
        if docs_dir is None:
            docs_dir = config.KB_DOCS_DIR

        documents = []
        for filepath in sorted(docs_dir.glob("*.md")):
            content = filepath.read_text(encoding="utf-8")
            doc_name = filepath.stem.replace("_", " ").title()
            
            # Count sections (h1, h2, etc.)
            sections = len([line for line in content.split('\\n') if line.strip().startswith('#')])
            mtime = os.path.getmtime(filepath)

            documents.append({
                "filename": filepath.name,
                "name": doc_name,
                "content": content,
                "source": str(filepath),
                "size_chars": len(content),  # matched to frontend
                "sections": sections,        # matched to frontend
                "modified_at": datetime.datetime.fromtimestamp(mtime).isoformat() + "Z" if 'datetime' in globals() else mtime
            })

        return documents

    def get_documents(self) -> List[Dict]:
        docs = self.load_documents()
        for d in docs:
            d.pop("content", None)
        return docs

    def get_document(self, filename: str) -> Optional[Dict]:
        filepath = config.KB_DOCS_DIR / filename
        if not filepath.exists() or not filepath.is_file():
            return None
        
        content = filepath.read_text(encoding="utf-8")
        sections = len([line for line in content.split('\\n') if line.strip().startswith('#')])
        mtime = os.path.getmtime(filepath)
        
        return {
            "filename": filepath.name,
            "name": filepath.stem.replace("_", " ").title(),
            "content": content,
            "size_chars": len(content),
            "sections": sections,
            "modified_at": datetime.datetime.fromtimestamp(mtime).isoformat() + "Z" if 'datetime' in globals() else mtime
        }

    def add_document(self, filename: str, content: str) -> Dict:
        if not filename.endswith(".md"):
            filename += ".md"
        filepath = config.KB_DOCS_DIR / filename
        filepath.write_text(content, encoding="utf-8")
        # trigger partial rebuild or full rebuild
        # here we'll just return success and let the user rebuild
        return {"status": "success"}

    def update_document(self, filename: str, content: str) -> Dict:
        filepath = config.KB_DOCS_DIR / filename
        if not filepath.exists():
            raise FileNotFoundError("Document not found")
        filepath.write_text(content, encoding="utf-8")
        return {"status": "success"}

    def delete_document(self, filename: str) -> Dict:
        filepath = config.KB_DOCS_DIR / filename
        if filepath.exists():
            filepath.unlink()
        return {"status": "success"}

    def chunk_documents(self, documents: List[Dict]) -> List[Dict]:
        """Split documents into chunks with metadata."""
        chunks = []

        for doc in documents:
            text_chunks = self.text_splitter.split_text(doc["content"])

            for i, chunk_text in enumerate(text_chunks):
                chunk_id = hashlib.md5(
                    f"{doc['filename']}:{i}:{chunk_text[:50]}".encode()
                ).hexdigest()

                # Extract section header from chunk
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
                        "section": section,
                        "chunk_index": i,
                        "total_chunks": len(text_chunks),
                    },
                })

        return chunks

    def build_index(self, force_rebuild: bool = False) -> Dict:
        """Build or rebuild the vector index."""
        collection = self._get_or_create_collection()

        if force_rebuild:
            # Delete all existing entries
            existing = collection.count()
            if existing > 0:
                all_ids = collection.get()["ids"]
                if all_ids:
                    collection.delete(ids=all_ids)
                print(f"  🗑️  Deleted {existing} existing chunks")

        # Load and chunk documents
        documents = self.load_documents()
        print(f"  📄 Loaded {len(documents)} documents")

        chunks = self.chunk_documents(documents)
        print(f"  ✂️  Created {len(chunks)} chunks")

        if not chunks:
            return {"status": "error", "message": "No documents found"}

        # Add to ChromaDB in batches
        batch_size = 50
        added = 0
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            collection.add(
                ids=[c["id"] for c in batch],
                documents=[c["text"] for c in batch],
                metadatas=[c["metadata"] for c in batch],
            )
            added += len(batch)

        total = collection.count()
        print(f"  ✅ Index built: {total} total chunks in collection")

        return {
            "status": "success",
            "documents_loaded": len(documents),
            "chunks_created": len(chunks),
            "total_in_index": total,
            "documents": [
                {
                    "name": d["name"],
                    "filename": d["filename"],
                    "size_chars": d["size_chars"],
                }
                for d in documents
            ],
        }

    def search(
        self, query: str, top_k: int = None, filter_source: Optional[str] = None
    ) -> List[Dict]:
        """Search the knowledge base."""
        collection = self._get_or_create_collection()

        if top_k is None:
            top_k = config.RAG_CONFIG["top_k"]

        where = None
        if filter_source:
            where = {"source": filter_source}

        results = collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where,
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
                    "relevance_score": round(1 - dist, 4),  # cosine: 1 = identical
                })

        return search_results

    def get_stats(self) -> Dict:
        """Get knowledge base statistics."""
        collection = self._get_or_create_collection()
        total_chunks = collection.count()

        documents = self.load_documents()

        return {
            "total_chunks": total_chunks,
            "total_documents": len(documents),
            "documents": [
                {
                    "name": d["name"],
                    "filename": d["filename"],
                    "size_chars": d["size_chars"],
                }
                for d in documents
            ],
            "embedding_model": config.EMBEDDING_MODEL,
            "chunk_size": config.RAG_CONFIG["chunk_size"],
            "chunk_overlap": config.RAG_CONFIG["chunk_overlap"],
        }


# Singleton
_kb_builder = None


def get_kb_builder() -> KnowledgeBaseBuilder:
    global _kb_builder
    if _kb_builder is None:
        _kb_builder = KnowledgeBaseBuilder()
    return _kb_builder


if __name__ == "__main__":
    print("=" * 60)
    print("📚 Building Knowledge Base Index")
    print("=" * 60)
    builder = get_kb_builder()
    result = builder.build_index(force_rebuild=True)
    print(f"\n📊 Result: {result}")

    # Test search
    print("\n🔍 Test search: 'chính sách đổi trả'")
    results = builder.search("chính sách đổi trả hàng")
    for r in results[:3]:
        print(f"  Score: {r['relevance_score']:.4f} | Source: {r['metadata']['source']}")
        print(f"  Text: {r['text'][:150]}...")
        print()
