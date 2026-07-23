"""
IAECLS — Diagnostic Engine
──────────────────────────
Generates "pre-assessment" questions to establishes the student's baseline 
knowledge before starting a personalized lab.
"""

from engine.llm_engine import llm_engine
from engine.rag_engine import rag_engine

class DiagnosticEngine:
    def __init__(self):
        pass

    def generate_diagnostic_questions(self, node_ids, alignment_context):
        """
        Generates 2 conceptual "Diagnostic" questions based on the selected topics.
        """
        if not node_ids:
            return self._fallback_questions()

        # ─── Extract Context ───
        cache_id = node_ids[0].split('_chap_')[0]
        
        # We need the actual chapter titles from the DB or cache
        from engine.db import get_connection
        conn = get_connection()
        chapter_names = []
        for nid in node_ids:
            try:
                # node_ids look like "cacheid_chap_X"
                idx = nid.split('_chap_')[1]
                # In this system, we can't easily map CID/IDX back to Title without joining or reading the cache
                # Let's just fetch all chunks for this cache_id and take unique chapter names
                rows = conn.execute("SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?", (cache_id,)).fetchall()
                chapter_names = [r[0] for r in rows]
            except:
                pass
        conn.close()

        # Use RAG to get some chunks to form content-rich questions
        context_chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=2)
        
        prompt = f"""You are the AI ARCHITECT. Before starting the laboratory, perform a Diagnostic Sync.
Topics: {chapter_names}
Goal: {alignment_context}
Textbook Context: {context_chunks[:2]}

Create 2 conceptual 'What if' questions to evaluate the student's level.
Format as valid JSON array:
[
  {{ "q": "Question 1", "type": "CONCEPTUAL" }},
  {{ "q": "Question 2", "type": "CONCEPTUAL" }}
]
"""
        questions = llm_engine.generate_json(prompt)
        return questions or self._fallback_questions()

    def _fallback_questions(self):
        return [
            {"q": "How would you currently describe the relationship between these topics?", "type": "CONCEPTUAL"},
            {"q": "What is the biggest hurdle you face when solving these types of problems?", "type": "CONCEPTUAL"}
        ]

diagnostic_engine = DiagnosticEngine()
