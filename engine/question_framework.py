"""
Project Genesis — RAG-Powered Question Framework
─────────────────────────────────────────────────
Structured question generation and evaluation engine using Bloom's Taxonomy.
Generates questions from actual textbook content via RAG, evaluates free-text
answers, and maps results to mastery dimensions.
"""

import json
from engine.llm_engine import llm_engine
from engine.rag_engine import rag_engine


# ─── BLOOM'S TAXONOMY LEVELS ───
BLOOM_LEVELS = {
    "RECALL": {
        "order": 1,
        "mastery_dim": "theory",
        "description": "Remember facts and basic concepts",
        "starters": ["What is", "Define", "List", "Name", "State"],
        "weight": 0.15
    },
    "UNDERSTAND": {
        "order": 2,
        "mastery_dim": "theory",
        "description": "Explain ideas or concepts",
        "starters": ["Explain why", "Describe", "Summarize", "What does this mean"],
        "weight": 0.20
    },
    "APPLY": {
        "order": 3,
        "mastery_dim": "applied",
        "description": "Use information in new situations",
        "starters": ["Calculate", "Predict", "Given this scenario", "How would you use"],
        "weight": 0.25
    },
    "ANALYZE": {
        "order": 4,
        "mastery_dim": "applied",
        "description": "Draw connections among ideas",
        "starters": ["Compare", "What went wrong", "Why does", "Differentiate"],
        "weight": 0.20
    },
    "EVALUATE": {
        "order": 5,
        "mastery_dim": "synthesis",
        "description": "Justify a decision or position",
        "starters": ["Is this correct", "Justify", "Which approach is better", "Critique"],
        "weight": 0.10
    },
    "CREATE": {
        "order": 6,
        "mastery_dim": "synthesis",
        "description": "Produce new or original work",
        "starters": ["Design", "Propose", "What if you combined", "Invent"],
        "weight": 0.10
    }
}


class QuestionFramework:
    """
    Generates and evaluates questions at multiple cognitive levels.
    Uses RAG to ground questions in actual textbook content.
    """

    def generate_probe_questions(self, node_ids, intent_profile, count=4):
        """
        Generate knowledge probe questions (Phase 2) using RAG + Bloom's.
        Returns a mix of MCQ and free-text questions.
        """
        topic_context = self._get_rag_context(node_ids)
        topic_names = self._get_topic_names(node_ids)
        
        # Determine which Bloom levels to target based on student's level
        level = intent_profile.get("current_level", "unknown")
        target_levels = self._select_bloom_levels(level, count)

        questions = []
        for bloom_level in target_levels:
            q = self._generate_single_question(
                bloom_level, topic_names, topic_context, intent_profile
            )
            if q:
                questions.append(q)

        # Ensure we have at least some questions
        if len(questions) < 2:
            questions = self._fallback_probe_questions(topic_names, intent_profile)

        return questions

    def generate_evaluation_questions(self, node_ids, intent_profile, activity_results=None, count=3):
        """
        Generate post-activity evaluation questions (Phase 5).
        Targets higher Bloom levels (ANALYZE, EVALUATE, CREATE).
        """
        topic_context = self._get_rag_context(node_ids)
        topic_names = self._get_topic_names(node_ids)

        # For evaluation, focus on higher-order thinking
        target_levels = ["ANALYZE", "EVALUATE", "CREATE"][:count]

        # Add context from activity results if available
        activity_context = ""
        if activity_results:
            activity_context = f"\nThe student just completed an activity: {json.dumps(activity_results)[:300]}"

        questions = []
        for bloom_level in target_levels:
            q = self._generate_single_question(
                bloom_level, topic_names, topic_context,
                intent_profile, extra_context=activity_context
            )
            if q:
                questions.append(q)

        if len(questions) < 2:
            questions = self._fallback_eval_questions(topic_names)

        return questions

    def evaluate_free_text(self, question, student_answer, topic_context=""):
        """
        Use LLM to evaluate a free-text answer on a 0-100 rubric.
        Returns score + detailed feedback.
        """
        bloom_level = question.get("bloom_level", "UNDERSTAND")
        expected = question.get("expected_answer", "")

        prompt = f"""You are evaluating a student's answer to a {bloom_level}-level question.

Question: {question.get('text', '')}
Expected answer (key points): {expected}
Student's answer: "{student_answer}"
Topic context: {topic_context[:200]}

Evaluate on this rubric:
- 0-20: No understanding, completely wrong or irrelevant
- 21-40: Minimal understanding, some relevant keywords but major gaps
- 41-60: Partial understanding, correct direction but incomplete
- 61-80: Good understanding, mostly correct with minor gaps  
- 81-100: Excellent understanding, comprehensive and accurate

Respond as JSON:
{{
  "score": 65,
  "feedback": "Brief 1-2 sentence feedback",
  "mastery_signal": "weak/developing/solid/strong",
  "key_gaps": ["specific gap 1"]
}}
"""
        result = llm_engine.generate_json(prompt, temperature=0.2, max_tokens=200)

        if result and isinstance(result, dict):
            return {
                "score": min(100, max(0, result.get("score", 50))),
                "feedback": result.get("feedback", "Answer evaluated."),
                "mastery_signal": result.get("mastery_signal", "developing"),
                "key_gaps": result.get("key_gaps", []),
                "bloom_level": bloom_level,
                "mastery_dimension": BLOOM_LEVELS.get(bloom_level, {}).get("mastery_dim", "theory")
            }

        # Fallback: keyword-based scoring
        return self._fallback_evaluation(student_answer, expected, bloom_level)

    def _generate_single_question(self, bloom_level, topic_names, topic_context, 
                                   intent_profile, extra_context=""):
        """Generate a single question at a specific Bloom's level."""
        level_info = BLOOM_LEVELS.get(bloom_level, BLOOM_LEVELS["UNDERSTAND"])
        goal = intent_profile.get("learning_goal", "general learning")
        context_str = intent_profile.get("real_world_context", "")

        # Decide format: MCQ for RECALL/UNDERSTAND, free-text for higher levels
        is_mcq = bloom_level in ["RECALL", "APPLY"]
        format_instruction = ""

        if is_mcq:
            format_instruction = """Format as JSON:
{
  "text": "question text",
  "type": "MCQ",
  "bloom_level": \"""" + bloom_level + """\",
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "correct": "A",
  "expected_answer": "explanation of correct answer",
  "mistake_tags": {"A": "Correct", "B": "tag", "C": "tag", "D": "tag"}
}"""
        else:
            format_instruction = """Format as JSON:
{
  "text": "question text",
  "type": "FREE_TEXT",
  "bloom_level": \"""" + bloom_level + """\",
  "expected_answer": "key points a good answer should include",
  "scoring_criteria": "what makes a strong answer"
}"""

        prompt = f"""Generate ONE {bloom_level}-level question about: {', '.join(topic_names)}

Bloom's level: {level_info['description']}
Question should start with words like: {', '.join(level_info['starters'][:3])}
Student's goal: {goal}
{f'Real-world context: {context_str}' if context_str else ''}
Textbook content: {topic_context[:400]}
{extra_context}

Make the question specific to the textbook content, not generic.
{format_instruction}
"""
        result = llm_engine.generate_json(prompt, temperature=0.3, max_tokens=400)

        if result and isinstance(result, dict) and result.get("text"):
            result["bloom_level"] = bloom_level
            result["mastery_dimension"] = level_info["mastery_dim"]
            return result

        return None

    def _select_bloom_levels(self, student_level, count):
        """Select appropriate Bloom's levels based on estimated student level."""
        if student_level == "beginner":
            pool = ["RECALL", "RECALL", "UNDERSTAND", "APPLY"]
        elif student_level == "advanced":
            pool = ["APPLY", "ANALYZE", "EVALUATE", "CREATE"]
        else:  # intermediate or unknown
            pool = ["RECALL", "UNDERSTAND", "APPLY", "ANALYZE"]

        return pool[:count]

    def _get_rag_context(self, node_ids):
        """Fetch textbook chunks for the selected topics."""
        if not node_ids:
            return ""
        try:
            cache_id = node_ids[0].split('_chap_')[0]
            from engine.db import get_connection
            conn = get_connection()
            rows = conn.execute(
                "SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?",
                (cache_id,)
            ).fetchall()
            chapter_names = [r[0] for r in rows]
            conn.close()

            if chapter_names:
                chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=2)
                return " ".join([c['chunk_text'][:300] for c in chunks[:4]])
        except Exception as e:
            print(f"QuestionFramework RAG error: {e}")
        return ""

    def _get_topic_names(self, node_ids):
        """Extract topic names from node IDs."""
        if not node_ids:
            return ["General Topics"]
        try:
            cache_id = node_ids[0].split('_chap_')[0]
            from engine.db import get_connection
            conn = get_connection()
            rows = conn.execute(
                "SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?",
                (cache_id,)
            ).fetchall()
            conn.close()
            if rows:
                return [r[0] for r in rows]
        except Exception:
            pass
        return [nid.split('_chap_')[1] if '_chap_' in nid else nid for nid in node_ids[:5]]

    def _fallback_probe_questions(self, topic_names, intent_profile):
        """Generate fallback questions when LLM fails."""
        topic = topic_names[0] if topic_names else "this topic"
        return [
            {
                "text": f"In your own words, what do you think {topic} is about?",
                "type": "FREE_TEXT",
                "bloom_level": "UNDERSTAND",
                "mastery_dimension": "theory",
                "expected_answer": f"A basic explanation of {topic}",
                "scoring_criteria": "Shows fundamental understanding"
            },
            {
                "text": f"Can you think of a real-world example where {topic} applies?",
                "type": "FREE_TEXT",
                "bloom_level": "APPLY",
                "mastery_dimension": "applied",
                "expected_answer": f"Any relevant real-world application of {topic}",
                "scoring_criteria": "Connects theory to practice"
            },
            {
                "text": f"What do you find most confusing about {topic}?",
                "type": "FREE_TEXT",
                "bloom_level": "ANALYZE",
                "mastery_dimension": "applied",
                "expected_answer": "Identification of a specific confusion point",
                "scoring_criteria": "Self-awareness of knowledge gaps"
            }
        ]

    def _fallback_eval_questions(self, topic_names):
        """Fallback evaluation questions."""
        topic = topic_names[0] if topic_names else "this topic"
        return [
            {
                "text": f"After today's activities, explain the most important concept about {topic} and why it matters.",
                "type": "FREE_TEXT",
                "bloom_level": "EVALUATE",
                "mastery_dimension": "synthesis",
                "expected_answer": f"Clear articulation of key concept from {topic} with reasoning",
                "scoring_criteria": "Demonstrates synthesis of learned material"
            },
            {
                "text": f"If you had to teach {topic} to a friend, what would be your first 3 points?",
                "type": "FREE_TEXT",
                "bloom_level": "CREATE",
                "mastery_dimension": "synthesis",
                "expected_answer": "Organized teaching plan showing deep understanding",
                "scoring_criteria": "Ability to restructure knowledge for teaching"
            }
        ]

    def _fallback_evaluation(self, student_answer, expected, bloom_level):
        """Simple keyword-based evaluation when LLM fails."""
        if not student_answer or len(student_answer.strip()) < 5:
            return {
                "score": 10,
                "feedback": "Your answer seems too brief. Try to elaborate more.",
                "mastery_signal": "weak",
                "key_gaps": ["insufficient detail"],
                "bloom_level": bloom_level,
                "mastery_dimension": BLOOM_LEVELS.get(bloom_level, {}).get("mastery_dim", "theory")
            }

        # Simple length + keyword heuristic
        answer_words = set(student_answer.lower().split())
        expected_words = set(expected.lower().split()) if expected else set()
        overlap = len(answer_words & expected_words)

        if len(student_answer) > 50 and overlap >= 2:
            score = 65
            signal = "solid"
            feedback = "Good effort! You've covered some key points."
        elif len(student_answer) > 20:
            score = 45
            signal = "developing"
            feedback = "Decent start, but try to include more specific details."
        else:
            score = 30
            signal = "weak"
            feedback = "Keep going — try to explain in more detail."

        return {
            "score": score,
            "feedback": feedback,
            "mastery_signal": signal,
            "key_gaps": ["needs more detail"],
            "bloom_level": bloom_level,
            "mastery_dimension": BLOOM_LEVELS.get(bloom_level, {}).get("mastery_dim", "theory")
        }


# Singleton
question_framework = QuestionFramework()
