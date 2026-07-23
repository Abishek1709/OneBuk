"""
Project Genesis — Mastery Evaluation Engine
─────────────────────────────────────────────
Post-activity assessment engine that evaluates understanding across
4 mastery dimensions using Bloom's Taxonomy-aligned questions.
Feeds results back into the BKT + mastery scoring pipeline.
"""

import json
from engine.llm_engine import llm_engine
from engine.question_framework import question_framework, BLOOM_LEVELS


class EvaluationEngine:
    """
    Orchestrates the post-activity mastery evaluation:
    1. Generates evaluation questions (targeting higher Bloom levels)
    2. Evaluates student responses (MCQ + free-text)
    3. Computes multi-dimensional mastery updates
    4. Returns a comprehensive evaluation report
    """

    def generate_evaluation(self, node_ids, intent_profile, activity_results=None):
        """
        Generate evaluation questions after an activity or session.
        Returns 3-4 questions mixing MCQ and free-text.
        """
        questions = question_framework.generate_evaluation_questions(
            node_ids, intent_profile, activity_results, count=3
        )
        return {
            "questions": questions,
            "phase": "evaluation",
            "total": len(questions)
        }

    def evaluate_answer(self, question, student_answer, node_ids):
        """
        Evaluate a single answer (MCQ or free-text).
        Returns score, feedback, and mastery dimension updates.
        """
        q_type = question.get("type", "FREE_TEXT")
        bloom_level = question.get("bloom_level", "UNDERSTAND")
        mastery_dim = question.get("mastery_dimension", 
                                    BLOOM_LEVELS.get(bloom_level, {}).get("mastery_dim", "theory"))

        if q_type == "MCQ":
            return self._evaluate_mcq(question, student_answer, mastery_dim)
        else:
            # Get topic context for better evaluation
            topic_context = self._get_context(node_ids)
            result = question_framework.evaluate_free_text(
                question, student_answer, topic_context
            )
            return result

    def compute_session_mastery(self, evaluation_results):
        """
        Compute aggregate mastery updates from all evaluation results.
        
        Returns a dict of mastery dimension → score delta:
        {
            "theory": +12.5,
            "applied": +8.0,
            "experimental": +5.0,
            "synthesis": +3.0,
            "overall": +7.1
        }
        """
        dimensions = {
            "theory": [],
            "applied": [],
            "experimental": [],
            "synthesis": []
        }

        for result in evaluation_results:
            dim = result.get("mastery_dimension", "theory")
            score = result.get("score", 50)
            if dim in dimensions:
                dimensions[dim].append(score)

        # Also count activity scores as "experimental" mastery
        for result in evaluation_results:
            if result.get("source") == "activity":
                dimensions["experimental"].append(result.get("score", 50))

        # Compute weighted averages
        mastery_deltas = {}
        for dim, scores in dimensions.items():
            if scores:
                avg = sum(scores) / len(scores)
                # Convert 0-100 score to mastery delta (-10 to +15)
                if avg >= 80:
                    delta = 12.0 + (avg - 80) * 0.15
                elif avg >= 60:
                    delta = 5.0 + (avg - 60) * 0.35
                elif avg >= 40:
                    delta = 0.0 + (avg - 40) * 0.25
                else:
                    delta = -5.0 + avg * 0.125
                mastery_deltas[dim] = round(delta, 1)
            else:
                mastery_deltas[dim] = 0.0

        # Overall is weighted average
        weights = {"theory": 0.25, "applied": 0.30, "experimental": 0.25, "synthesis": 0.20}
        overall = sum(mastery_deltas.get(d, 0) * w for d, w in weights.items())
        mastery_deltas["overall"] = round(overall, 1)

        return mastery_deltas

    def generate_report(self, evaluation_results, mastery_deltas, intent_profile):
        """
        Generate a human-readable evaluation report.
        Uses LLM for personalized feedback.
        """
        topic_names = intent_profile.get("topics", ["these topics"])
        goal = intent_profile.get("learning_goal", "general learning")

        # Gather key gaps from all evaluations
        all_gaps = []
        for r in evaluation_results:
            all_gaps.extend(r.get("key_gaps", []))
        unique_gaps = list(set(all_gaps))[:5]

        # Determine overall performance level
        overall = mastery_deltas.get("overall", 0)
        if overall > 10:
            performance = "excellent"
        elif overall > 5:
            performance = "good"
        elif overall > 0:
            performance = "fair"
        else:
            performance = "needs_work"

        prompt = f"""You are the AI ARCHITECT giving a brief evaluation report.

Student's goal: {goal}
Topics: {', '.join(topic_names)}
Performance: {performance}
Mastery gains: Theory {mastery_deltas.get('theory', 0):+.1f}, Applied {mastery_deltas.get('applied', 0):+.1f}, Experimental {mastery_deltas.get('experimental', 0):+.1f}, Synthesis {mastery_deltas.get('synthesis', 0):+.1f}
Key gaps: {', '.join(unique_gaps) if unique_gaps else 'None identified'}

Write a brief (3-4 sentences) personalized evaluation:
1. Acknowledge their performance level
2. Highlight strongest area
3. Suggest what to focus on next
4. Be encouraging but honest

Under 60 words. Start with an emoji that matches performance level.
"""
        report_text = llm_engine.generate_text(prompt, temperature=0.5, max_tokens=120)

        if not report_text:
            if performance == "excellent":
                report_text = "🌟 Outstanding work! You've shown strong understanding across all dimensions. Your analytical skills are particularly sharp. Keep pushing into synthesis-level challenges!"
            elif performance == "good":
                report_text = "💪 Solid performance! You're building a good foundation. Focus on connecting concepts to real-world applications to strengthen your applied mastery."
            elif performance == "fair":
                report_text = "📈 Good effort! You're making progress. Review the core concepts once more and try to explain them in your own words to deepen understanding."
            else:
                report_text = "🔄 Don't worry — learning takes time. Let's revisit the fundamentals together. Try the activities again with a fresh perspective."

        return {
            "text": report_text,
            "performance": performance,
            "mastery_deltas": mastery_deltas,
            "key_gaps": unique_gaps,
            "recommendations": self._get_recommendations(performance, unique_gaps, topic_names)
        }

    def _evaluate_mcq(self, question, selected_option, mastery_dim):
        """Evaluate an MCQ answer."""
        correct_option = question.get("correct", "A")
        is_correct = selected_option == correct_option

        mistake_tags = question.get("mistake_tags", {})
        mistake = mistake_tags.get(selected_option, "concept_confusion") if not is_correct else "Correct"

        score = 100 if is_correct else 15
        feedback = question.get("expected_answer", "") if is_correct else f"The correct answer was {correct_option}."

        return {
            "score": score,
            "feedback": feedback,
            "mastery_signal": "solid" if is_correct else "weak",
            "key_gaps": [mistake] if not is_correct else [],
            "bloom_level": question.get("bloom_level", "RECALL"),
            "mastery_dimension": mastery_dim,
            "correct": is_correct
        }

    def _get_context(self, node_ids):
        """Get RAG context for evaluation."""
        if not node_ids:
            return ""
        try:
            cache_id = node_ids[0].split('_chap_')[0]
            from engine.db import get_connection
            from engine.rag_engine import rag_engine
            conn = get_connection()
            rows = conn.execute(
                "SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?",
                (cache_id,)
            ).fetchall()
            chapter_names = [r[0] for r in rows]
            conn.close()
            if chapter_names:
                chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=1)
                return " ".join([c['chunk_text'][:200] for c in chunks[:2]])
        except Exception:
            pass
        return ""

    def _get_recommendations(self, performance, gaps, topic_names):
        """Generate specific next-step recommendations."""
        recs = []
        if performance in ["needs_work", "fair"]:
            recs.append(f"Review core concepts of {topic_names[0] if topic_names else 'the topic'}")
            recs.append("Try the concept puzzle activity to visualize relationships")
        if "formula_confusion" in gaps or "equation_application" in gaps:
            recs.append("Practice applying formulas with the experiment lab")
        if "concept_confusion" in gaps:
            recs.append("Use the cause-effect activity to clarify connections")
        if performance == "good":
            recs.append("Challenge yourself with the elimination grid puzzle")
        if performance == "excellent":
            recs.append("Try teaching this concept — use the synthesis evaluation")

        return recs[:3] if recs else ["Continue exploring related topics"]


# Singleton
evaluation_engine = EvaluationEngine()
