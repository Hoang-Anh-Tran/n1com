"""
Knowledge Base Manager - CRUD operations for KB documents.
"""
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

import config
from knowledge_base.kb_builder import get_kb_builder


class KBManager:
    """Manages knowledge base documents and index."""

    def __init__(self):
        self.docs_dir = config.KB_DOCS_DIR
        self.builder = get_kb_builder()

    def list_documents(self) -> List[Dict]:
        """List all KB documents."""
        documents = []
        for fp in sorted(self.docs_dir.glob("*.md")):
            stat = fp.stat()
            content = fp.read_text(encoding="utf-8")
            # Count sections (## headers)
            sections = [l for l in content.split("\n") if l.startswith("## ")]

            documents.append({
                "filename": fp.name,
                "name": fp.stem.replace("_", " ").title(),
                "size_bytes": stat.st_size,
                "size_chars": len(content),
                "sections": len(sections),
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            })
        return documents

    def get_document(self, filename: str) -> Optional[Dict]:
        """Get a single document content."""
        fp = self.docs_dir / filename
        if not fp.exists():
            return None

        content = fp.read_text(encoding="utf-8")
        stat = fp.stat()

        return {
            "filename": fp.name,
            "name": fp.stem.replace("_", " ").title(),
            "content": content,
            "size_bytes": stat.st_size,
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }

    def create_document(self, filename: str, content: str) -> Dict:
        """Create a new KB document."""
        if not filename.endswith(".md"):
            filename += ".md"

        fp = self.docs_dir / filename
        if fp.exists():
            return {"status": "error", "message": f"Document {filename} already exists"}

        fp.write_text(content, encoding="utf-8")

        return {
            "status": "success",
            "message": f"Document {filename} created",
            "filename": filename,
        }

    def update_document(self, filename: str, content: str) -> Dict:
        """Update an existing KB document."""
        fp = self.docs_dir / filename
        if not fp.exists():
            return {"status": "error", "message": f"Document {filename} not found"}

        fp.write_text(content, encoding="utf-8")

        return {
            "status": "success",
            "message": f"Document {filename} updated",
            "filename": filename,
        }

    def delete_document(self, filename: str) -> Dict:
        """Delete a KB document."""
        fp = self.docs_dir / filename
        if not fp.exists():
            return {"status": "error", "message": f"Document {filename} not found"}

        fp.unlink()
        return {
            "status": "success",
            "message": f"Document {filename} deleted",
        }

    def rebuild_index(self) -> Dict:
        """Rebuild the vector index from all documents."""
        return self.builder.build_index(force_rebuild=True)

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search the knowledge base."""
        return self.builder.search(query, top_k)

    def get_stats(self) -> Dict:
        """Get KB statistics."""
        return self.builder.get_stats()


# Singleton
_kb_manager = None


def get_kb_manager() -> KBManager:
    global _kb_manager
    if _kb_manager is None:
        _kb_manager = KBManager()
    return _kb_manager
