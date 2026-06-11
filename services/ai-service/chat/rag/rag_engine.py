from typing import List, Dict, Optional

import config
from knowledge_base.kb_builder import get_kb_builder
from neo4j import GraphDatabase

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "admin123"


class RAGEngine:
    def __init__(self):
        self.kb = get_kb_builder()
        
        try:
            self.neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))
            print("[RAG] Neo4j Graph connection established.")
        except Exception as e:
            print(f"[RAG] WARNING: Neo4j connection failed: {e}")
            self.neo4j_driver = None

    def _query_graph(self, query: str) -> List[str]:
        """Query Neo4j Graph for relevant entities."""
        if not self.neo4j_driver:
            return []
            
        graph_context = []
        try:
            with self.neo4j_driver.session() as session:
                # Basic Keyword Matching in Cypher
                q_words = [w.lower() for w in query.split() if len(w) > 3]
                if not q_words:
                    return []
                
                # Search for products matching keywords
                match_query = """
                MATCH (p:Product)-[:BELONGS_TO]->(c:Category)
                WHERE toLower(p.name) CONTAINS $kw OR toLower(c.name) CONTAINS $kw
                RETURN p.name AS name, p.price AS price, c.name AS category
                LIMIT 5
                """
                for kw in q_words:
                    result = session.run(match_query, kw=kw)
                    for record in result:
                        graph_context.append(f"- Sản phẩm '{record['name']}' (Thuộc tính: {record['category']}, Giá: {record['price']} VND)")
                        
                # Optionally, search for trending products (most purchased)
                if any(w in query.lower() for w in ["phổ biến", "bán chạy", "hot", "trend"]):
                    trend_query = """
                    MATCH (u:User)-[r:PURCHASE]->(p:Product)
                    RETURN p.name AS name, count(r) AS total_purchases
                    ORDER BY total_purchases DESC LIMIT 3
                    """
                    result = session.run(trend_query)
                    for record in result:
                        graph_context.append(f"- Bán chạy: '{record['name']}' ({record['total_purchases']} lượt mua)")
                        
                return list(set(graph_context))
        except Exception as e:
            print(f"[RAG] Neo4j Query Error: {e}")
            return []

    def retrieve(
        self,
        query: str,
        top_k: int = None,
        filter_source: Optional[str] = None,
    ) -> List[Dict]:
        """Retrieve relevant context from vector DB & Knowledge Graph."""
        if top_k is None:
            top_k = config.RAG_CONFIG["top_k"]

        # Vector DB search
        results = self.kb.search(query, top_k, filter_source)
        
        # Graph DB search
        graph_results = self._query_graph(query)
        if graph_results:
            results.insert(0, {
                "metadata": {"document_name": "Knowledge Graph (Neo4j)", "section": "Thực thể & Quan hệ"},
                "relevance_score": 1.0,
                "text": "Trích xuất từ đồ thị tri thức (Neo4j):\n" + "\n".join(graph_results)
            })
            
        return results

    def _build_context(self, search_results: List[Dict]) -> str:
        """Build context string from search results."""
        if not search_results:
            return "Không tìm thấy thông tin liên quan trong Knowledge Base."

        context_parts = []
        for i, result in enumerate(search_results, 1):
            source = result["metadata"].get("document_name", "Unknown")
            section = result["metadata"].get("section", "")
            score = result.get("relevance_score", 0)

            header = f"[Nguồn {i}: {source}"
            if section:
                header += f" > {section}"
            header += f" | Độ phù hợp: {score:.2f}]"

            context_parts.append(f"{header}\n{result['text']}")

        return "\n\n---\n\n".join(context_parts)

    def _format_chat_history(self, history: List[Dict]) -> str:
        """Format chat history for context."""
        if not history:
            return "Đây là tin nhắn đầu tiên."

        formatted = []
        # Only keep last 5 turns
        recent = history[-10:]  # 5 turns = 10 messages (user + bot)
        for msg in recent:
            role = "Khách hàng" if msg["role"] == "user" else "Trợ lý"
            formatted.append(f"{role}: {msg['content']}")

        return "\n".join(formatted)

    async def generate(
        self,
        query: str,
        behavior_context: str = None,
        chat_history: List[Dict] = None,
        filter_source: Optional[str] = None,
    ) -> Dict:
        """
        Retrieval pipeline: Retrieve and return consolidated context.

        Returns:
            Dict with 'answer', 'sources', 'search_results'
        """
        # 1. Retrieve relevant context
        search_results = self.retrieve(query, filter_source=filter_source)
        context = self._build_context(search_results)

        # 2. Extract sources
        sources = list(set(
            r["metadata"].get("document_name", "Unknown")
            for r in search_results
        ))

        return {
            "answer": context,
            "sources": sources,
            "search_results": [
                {
                    "text": r["text"][:200] + "...",
                    "source": r["metadata"].get("document_name", ""),
                    "score": r.get("relevance_score", 0),
                }
                for r in search_results
            ],
        }


# Singleton
_rag_engine = None


def get_rag_engine() -> RAGEngine:
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine()
    return _rag_engine
