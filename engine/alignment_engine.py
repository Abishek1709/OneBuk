"""
IAECLS — Alignment Engine
──────────────────────────
Generates probing questions to understand the student's "real problem" 
and creates a personalized learning context.
"""

from engine.llm_engine import llm_engine

class AlignmentEngine:
    def __init__(self):
        pass

    def generate_next_question(self, turn, context, node_ids):
        """
        Generates the next question in the alignment dialogue.
        """
        from engine.rag_engine import rag_engine
        
        # ─── Extract Context ───
        context_text = "General textbook concepts"
        if node_ids:
             try:
                 cache_id = node_ids[0].split('_chap_')[0]
                 from engine.db import get_connection
                 conn = get_connection()
                 rows = conn.execute("SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?", (cache_id,)).fetchall()
                 chapter_names = [r[0] for r in rows]
                 conn.close()
                 chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=1)
                 if chunks:
                     context_text = chunks[0]['chunk_text'][:200]
             except:
                 pass

        prompt = f"""You are the AI ARCHITECT of Project Genesis. Topics: {context_text}
Round: {turn}/2. Previous Dialogue: {context}

If Round is 0: Introduce yourself (e.g. '🔬 Architectural mode active...') and ask ONE sharp probing question to find their REAL-WORLD goal.
If Round > 0: Follow up on their goal to refine the path.
Be clinical, analytical, and under 15 words. Start with '🔬'.
"""
        question = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=64)
        return question or "What specifically are you hoping to achieve with these topics today?"

alignment_engine = AlignmentEngine()
