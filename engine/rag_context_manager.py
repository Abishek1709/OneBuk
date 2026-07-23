from engine.rag_engine import rag_engine
import sqlite3
import os

class RAGContextManager:
    def get_concept_context(self, concept_name, cache_id=None):
        try:
            chunks = rag_engine.retrieve(concept_name, cache_id=cache_id, limit=3)
            return self.format_for_prompt(chunks)
        except Exception as e:
            print(f"[RAGContext] Error fetching concept: {e}")
            return ""

    def get_chapter_overview(self, node_ids):
        if not node_ids:
            return "General concepts."
        try:
            cache_id = node_ids[0].split('_chap_')[0]
            db_path = "ai_learning_engine/data/knowledge.db"
            
            if not os.path.exists(db_path):
                # Fallback to older DB path if needed
                db_path = "DATA/knowledge.db"
                if not os.path.exists(db_path):
                     return "General concepts."

            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT breadcrumb FROM textbook_memory WHERE cache_id = ?", (cache_id,))
            rows = cursor.fetchall()
            chapter_names = [r[0] for r in rows if r[0]]
            conn.close()

            if chapter_names:
                chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=1)
                return self.format_for_prompt(chunks, max_tokens=200)
        except Exception as e:
            print(f"[RAGContext] Overview Error: {e}")
        return "General concepts."

    def format_for_prompt(self, chunks, max_tokens=300):
        # A rough approximation: 1 token ~ 4 characters
        max_chars = max_tokens * 4
        text = ""
        for c in chunks:
            # handle both retrieve() which returns dict with 'content' and get_topic_summary which returns 'chunk_text'
            content = c.get("content", c.get("chunk_text", ""))
            if len(text) + len(content) > max_chars:
                text += content[:max_chars - len(text)]
                break
            text += content + "\n"
        return text.strip()

rag_context_manager = RAGContextManager()
