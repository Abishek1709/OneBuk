"""
Project Genesis — Adaptive Activity Engine
────────────────────────────────────────────
Generates 8 types of diverse, interactive learning activities driven by
LLM + RAG context. Activities are themed around the student's Intent Profile.
"""

import json
import random
from engine.llm_engine import llm_engine
from engine.rag_engine import rag_engine


# ─── ACTIVITY TYPE DEFINITIONS ───
ACTIVITY_TYPES = {
    "CIRCUIT_LAB": {
        "name": "Circuit Laboratory",
        "icon": "⚡",
        "description": "Build circuits to achieve a target current/voltage",
        "suits": ["analytical", "hands_on"],
        "topics": ["circuit", "resistance", "voltage", "current", "ohm", "electric"],
        "difficulty_min": 2
    },
    "MYSTERY": {
        "name": "Detective Mystery",
        "icon": "🔍",
        "description": "Investigate clues to solve a scientific mystery",
        "suits": ["visual", "hands_on", "mixed"],
        "topics": [],  # Universal — works for any topic
        "difficulty_min": 1
    },
    "PUZZLE": {
        "name": "Concept Puzzle",
        "icon": "🧩",
        "description": "Arrange concept pieces to build a complete understanding",
        "suits": ["visual", "mixed"],
        "topics": [],
        "difficulty_min": 1
    },
    "PATTERN_MATCH": {
        "name": "Pattern Recognition",
        "icon": "🔗",
        "description": "Identify the pattern in a sequence and predict the next element",
        "suits": ["analytical"],
        "topics": [],
        "difficulty_min": 2
    },
    "CAUSE_EFFECT": {
        "name": "Cause & Effect Chain",
        "icon": "⛓️",
        "description": "Link causes to their correct effects",
        "suits": ["analytical", "visual"],
        "topics": [],
        "difficulty_min": 1
    },
    "TIMELINE_SORT": {
        "name": "Process Sequencer",
        "icon": "📋",
        "description": "Put steps or events in the correct order",
        "suits": ["visual", "analytical"],
        "topics": [],
        "difficulty_min": 1
    },
    "ELIMINATION_GRID": {
        "name": "Elimination Challenge",
        "icon": "🎯",
        "description": "Use clues to eliminate wrong answers through logic",
        "suits": ["analytical"],
        "topics": [],
        "difficulty_min": 3
    },
    "EXPERIMENT": {
        "name": "Virtual Experiment",
        "icon": "🧪",
        "description": "Manipulate parameters and observe outcomes",
        "suits": ["hands_on", "analytical"],
        "topics": [],
        "difficulty_min": 2
    }
}


class ActivityEngine:
    """
    Generates diverse interactive learning activities based on:
    - Topic content (from RAG)
    - Student's Intent Profile
    - Current mastery level
    """

    def select_activity_type(self, intent_profile, topic_names, node_data=None):
        """
        Intelligently select the best activity type for this context.
        """
        preferred_style = intent_profile.get("preferred_style", "mixed")
        topic_text = " ".join(topic_names).lower()
        current_level = intent_profile.get("current_level", "unknown")

        # Score each activity type
        scores = {}
        for act_id, act_info in ACTIVITY_TYPES.items():
            score = 0.0

            # Style match
            if preferred_style in act_info["suits"] or preferred_style == "mixed":
                score += 3.0
            
            # Topic keyword match (for specialized activities)
            if act_info["topics"]:
                if any(kw in topic_text for kw in act_info["topics"]):
                    score += 5.0
                else:
                    score -= 2.0  # Penalize specialized activities for non-matching topics

            # Difficulty appropriateness
            if current_level == "beginner" and act_info["difficulty_min"] > 2:
                score -= 2.0
            elif current_level == "advanced" and act_info["difficulty_min"] < 2:
                score -= 1.0

            # Add randomness for variety
            score += random.uniform(0, 2.0)

            scores[act_id] = score

        # Sort and pick top choice
        sorted_activities = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        chosen = sorted_activities[0][0]

        return chosen

    def generate_activity(self, activity_type, node_ids, intent_profile):
        """
        Generate a complete activity of the specified type.
        Returns a JSON-serializable activity object.
        """
        topic_context = self._get_rag_context(node_ids)
        topic_names = self._get_topic_names(node_ids)

        generator = {
            "CIRCUIT_LAB": self._gen_circuit,
            "MYSTERY": self._gen_mystery,
            "PUZZLE": self._gen_puzzle,
            "PATTERN_MATCH": self._gen_pattern,
            "CAUSE_EFFECT": self._gen_cause_effect,
            "TIMELINE_SORT": self._gen_timeline,
            "ELIMINATION_GRID": self._gen_elimination,
            "EXPERIMENT": self._gen_experiment
        }.get(activity_type, self._gen_mystery)

        activity = generator(topic_names, topic_context, intent_profile)

        if activity:
            activity["activity_type"] = activity_type
            activity["type_info"] = ACTIVITY_TYPES[activity_type]
            return activity

        # Fallback
        return self._fallback_activity(activity_type, topic_names, intent_profile)

    def validate_submission(self, activity_type, submission, expected):
        """
        Validate a student's activity submission.
        Returns (is_correct, score_0_100, feedback, error_details).
        """
        validator = {
            "CIRCUIT_LAB": self._validate_circuit,
            "MYSTERY": self._validate_selection,
            "PUZZLE": self._validate_ordering,
            "PATTERN_MATCH": self._validate_selection,
            "CAUSE_EFFECT": self._validate_matching,
            "TIMELINE_SORT": self._validate_ordering,
            "ELIMINATION_GRID": self._validate_selection,
            "EXPERIMENT": self._validate_range
        }.get(activity_type, self._validate_selection)

        return validator(submission, expected)

    # ═════════════════════════════════════
    # GENERATORS
    # ═════════════════════════════════════

    def _gen_circuit(self, topic_names, context, profile):
        """Generate a circuit-building activity."""
        prompt = f"""Design a DC circuit challenge for a student studying: {', '.join(topic_names)}
Student's goal: {profile.get('learning_goal', 'learning')}
Context: {context[:300]}

Create a circuit puzzle. Format EXACTLY as this JSON structure (DO NOT invent new component types. ONLY use Battery and Resistor types, and ONLY output the JSON structure):
{{
  "title": "Creative title",
  "story": "1-2 sentence scenario (why build this circuit?)",
  "target_value": 2.0,
  "target_label": "Target Current (A)",
  "target_unit": "A",
  "components": [
    {{"id": "B1", "type": "Battery", "label": "9V Battery", "value": 9.0, "unit": "V", "icon": "🔋"}},
    {{"id": "R1", "type": "Resistor", "label": "3Ω Resistor", "value": 3.0, "unit": "Ω", "icon": "📉"}},
    {{"id": "R2", "type": "Resistor", "label": "6Ω Resistor", "value": 6.0, "unit": "Ω", "icon": "📉"}}
  ],
  "hint": "Helpful hint",
  "solution_logic": "Explanation of correct solution"
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.3, max_tokens=600)
        if result and isinstance(result, dict):
            result["validation_type"] = "circuit"
            return result
        return None

    def _gen_mystery(self, topic_names, context, profile):
        """Generate a detective-style mystery activity."""
        prompt = f"""Design a detective mystery puzzle about: {', '.join(topic_names)}
Student's goal: {profile.get('learning_goal', 'learning')}
Context: {context[:300]}

Create a mystery where the student must find clues. Format as JSON:
{{
  "title": "The Case of...",
  "story": "A mystery scenario (3 sentences). Something went wrong and needs investigation.",
  "clues": [
    {{"id": "C1", "text": "Clue description", "is_relevant": true, "icon": "🔎"}},
    {{"id": "C2", "text": "Red herring clue", "is_relevant": false, "icon": "❌"}},
    {{"id": "C3", "text": "Another relevant clue", "is_relevant": true, "icon": "🔎"}},
    {{"id": "C4", "text": "Another red herring", "is_relevant": false, "icon": "❌"}}
  ],
  "solution": "The correct explanation using the relevant clues",
  "correct_clue_ids": ["C1", "C3"],
  "hint": "Think about what connects the relevant evidence."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.6, max_tokens=600)
        if result and isinstance(result, dict):
            result["validation_type"] = "selection"
            result["expected"] = result.get("correct_clue_ids", [])
            return result
        return None

    def _gen_puzzle(self, topic_names, context, profile):
        """Generate a concept puzzle (arrange pieces correctly)."""
        prompt = f"""Design a concept puzzle about: {', '.join(topic_names)}
Context: {context[:300]}

Create a puzzle where the student arranges concept pieces in the right order. Format as JSON:
{{
  "title": "Concept Assembly: ...",
  "story": "Arrange these concept pieces to build a complete understanding.",
  "pieces": [
    {{"id": "P1", "text": "First concept piece", "correct_position": 0}},
    {{"id": "P2", "text": "Second concept piece", "correct_position": 1}},
    {{"id": "P3", "text": "Third concept piece", "correct_position": 2}},
    {{"id": "P4", "text": "Fourth concept piece", "correct_position": 3}}
  ],
  "correct_order": ["P1", "P2", "P3", "P4"],
  "hint": "Think about what comes first logically."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "ordering"
            result["expected"] = result.get("correct_order", [])
            # Shuffle pieces for presentation
            if "pieces" in result:
                random.shuffle(result["pieces"])
            return result
        return None

    def _gen_pattern(self, topic_names, context, profile):
        """Generate a pattern recognition activity."""
        prompt = f"""Design a pattern recognition challenge about: {', '.join(topic_names)}
Context: {context[:300]}

Create a sequence pattern the student must complete. Format as JSON:
{{
  "title": "Pattern Analysis: ...",
  "story": "Find the pattern and select the correct next element.",
  "sequence": ["Element 1", "Element 2", "Element 3", "?"],
  "options": [
    {{"id": "A", "text": "Correct next element", "is_correct": true}},
    {{"id": "B", "text": "Wrong option 1", "is_correct": false}},
    {{"id": "C", "text": "Wrong option 2", "is_correct": false}},
    {{"id": "D", "text": "Wrong option 3", "is_correct": false}}
  ],
  "correct_id": "A",
  "explanation": "The pattern is...",
  "hint": "Look at how each element relates to the next."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "selection"
            result["expected"] = [result.get("correct_id", "A")]
            return result
        return None

    def _gen_cause_effect(self, topic_names, context, profile):
        """Generate a cause-effect matching activity."""
        prompt = f"""Design a cause-and-effect matching challenge about: {', '.join(topic_names)}
Context: {context[:300]}

Create pairs of causes and effects the student must match. Format as JSON:
{{
  "title": "Cause & Effect: ...",
  "story": "Match each cause to its correct effect.",
  "pairs": [
    {{"cause_id": "C1", "cause": "Cause description 1", "effect_id": "E1", "effect": "Effect 1"}},
    {{"cause_id": "C2", "cause": "Cause description 2", "effect_id": "E2", "effect": "Effect 2"}},
    {{"cause_id": "C3", "cause": "Cause description 3", "effect_id": "E3", "effect": "Effect 3"}}
  ],
  "correct_mapping": {{"C1": "E1", "C2": "E2", "C3": "E3"}},
  "hint": "Think about the scientific principles connecting each pair."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "matching"
            result["expected"] = result.get("correct_mapping", {})
            return result
        return None

    def _gen_timeline(self, topic_names, context, profile):
        """Generate a timeline/process sorting activity."""
        prompt = f"""Design a process sequencing challenge about: {', '.join(topic_names)}
Context: {context[:300]}

Create steps of a process that must be put in order. Format as JSON:
{{
  "title": "Process Sequencer: ...",
  "story": "Put these steps in the correct order.",
  "steps": [
    {{"id": "S1", "text": "Step description", "correct_position": 0}},
    {{"id": "S2", "text": "Step description", "correct_position": 1}},
    {{"id": "S3", "text": "Step description", "correct_position": 2}},
    {{"id": "S4", "text": "Step description", "correct_position": 3}}
  ],
  "correct_order": ["S1", "S2", "S3", "S4"],
  "hint": "Think about what must happen first."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "ordering"
            result["expected"] = result.get("correct_order", [])
            if "steps" in result:
                random.shuffle(result["steps"])
            return result
        return None

    def _gen_elimination(self, topic_names, context, profile):
        """Generate an elimination grid logic puzzle."""
        prompt = f"""Design an elimination logic puzzle about: {', '.join(topic_names)}
Context: {context[:300]}

Create a puzzle where the student eliminates wrong options using clues. Format as JSON:
{{
  "title": "Elimination Challenge: ...",
  "story": "Use the clues to eliminate wrong answers and find the correct one.",
  "suspects": [
    {{"id": "S1", "label": "Option A", "description": "Description"}},
    {{"id": "S2", "label": "Option B", "description": "Description"}},
    {{"id": "S3", "label": "Option C", "description": "Description"}},
    {{"id": "S4", "label": "Option D", "description": "Description"}}
  ],
  "clues": [
    "Clue 1 that eliminates some options",
    "Clue 2 that eliminates more",
    "Clue 3 that narrows to the answer"
  ],
  "correct_id": "S2",
  "explanation": "Why this is correct based on the clues",
  "hint": "Start by eliminating what clearly doesn't fit."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "selection"
            result["expected"] = [result.get("correct_id", "S1")]
            return result
        return None

    def _gen_experiment(self, topic_names, context, profile):
        """Generate a virtual experiment with parameter manipulation."""
        prompt = f"""Design a virtual experiment about: {', '.join(topic_names)}
Student's goal: {profile.get('learning_goal', 'learning')}
Context: {context[:300]}

Create an experiment where the student adjusts parameters. Format as JSON:
{{
  "title": "Lab Experiment: ...",
  "story": "What the student is trying to discover/prove (2 sentences).",
  "parameters": [
    {{"id": "P1", "label": "Parameter Name", "min": 0, "max": 100, "step": 5, "default": 50, "unit": "units"}},
    {{"id": "P2", "label": "Parameter Name", "min": 0, "max": 100, "step": 5, "default": 50, "unit": "units"}}
  ],
  "target_result": 42.0,
  "tolerance": 5.0,
  "result_formula": "P1 * P2 / 100",
  "result_label": "Output Value",
  "result_unit": "units",
  "hint": "Think about the relationship between the parameters.",
  "explanation": "The scientific principle at work."
}}"""
        result = llm_engine.generate_json(prompt, temperature=0.5, max_tokens=500)
        if result and isinstance(result, dict):
            result["validation_type"] = "range"
            result["expected"] = {
                "target": result.get("target_result", 1.0),
                "tolerance": result.get("tolerance", 0.5)
            }
            return result
        return None

    # ═════════════════════════════════════
    # VALIDATORS
    # ═════════════════════════════════════

    def _validate_circuit(self, submission, expected):
        """Validate circuit by computing I = V/R."""
        components = submission.get("components", [])
        voltage = sum(c.get("value", 0) for c in components if c.get("type") == "Battery")
        resistance = sum(c.get("value", 0) for c in components if c.get("type") == "Resistor")

        if resistance <= 0:
            return False, 0, "No resistance — short circuit!", {"error": "short_circuit"}

        actual = voltage / resistance
        target = expected.get("target", 1.0) if isinstance(expected, dict) else float(expected)
        tolerance = expected.get("tolerance", 0.05) if isinstance(expected, dict) else 0.05
        correct = abs(actual - target) < tolerance
        score = 100 if correct else max(0, int(100 - abs(actual - target) * 50))

        feedback = f"Current: {actual:.2f}A (Target: {target:.2f}A)"
        if correct:
            feedback = f"✅ Perfect! {feedback}"
        else:
            feedback = f"❌ Not quite. {feedback}. Adjust your components."

        return correct, score, feedback, {"actual": actual, "target": target}

    def _validate_selection(self, submission, expected):
        """Validate selection-based activities (mystery, pattern, elimination)."""
        selected = submission.get("selected", [])
        if isinstance(selected, str):
            selected = [selected]
        expected_list = expected if isinstance(expected, list) else [expected]

        correct_count = len(set(selected) & set(expected_list))
        total_expected = len(expected_list)
        total_selected = len(selected)

        if set(selected) == set(expected_list):
            return True, 100, "🎉 Perfect! You identified all the right elements!", {}
        elif correct_count > 0:
            score = int((correct_count / max(total_expected, 1)) * 80)
            return False, score, f"Partially correct — {correct_count}/{total_expected} right.", {"correct_count": correct_count}
        else:
            return False, 10, "Not quite — review the clues and try again.", {"correct_count": 0}

    def _validate_ordering(self, submission, expected):
        """Validate ordering activities (puzzle, timeline)."""
        submitted_order = submission.get("order", [])
        expected_order = expected if isinstance(expected, list) else []

        if submitted_order == expected_order:
            return True, 100, "🎉 Perfect order! You understand the sequence!", {}

        # Count how many are in the right position
        correct_positions = sum(1 for s, e in zip(submitted_order, expected_order) if s == e)
        total = len(expected_order)
        score = int((correct_positions / max(total, 1)) * 100)

        if correct_positions > total // 2:
            feedback = f"Almost! {correct_positions}/{total} in the right position."
        else:
            feedback = f"Keep trying — {correct_positions}/{total} correct. Think about the logical flow."

        return False, score, feedback, {"correct_positions": correct_positions}

    def _validate_matching(self, submission, expected):
        """Validate matching activities (cause-effect)."""
        submitted_mapping = submission.get("mapping", {})
        expected_mapping = expected if isinstance(expected, dict) else {}

        correct_matches = sum(1 for k, v in submitted_mapping.items() if expected_mapping.get(k) == v)
        total = len(expected_mapping)
        all_correct = correct_matches == total

        score = int((correct_matches / max(total, 1)) * 100)
        if all_correct:
            feedback = "🎉 All pairs matched correctly!"
        else:
            feedback = f"You matched {correct_matches}/{total} pairs correctly."

        return all_correct, score, feedback, {"correct_matches": correct_matches}

    def _validate_range(self, submission, expected):
        """Validate experiment results (within tolerance)."""
        result_value = submission.get("result", 0)
        target = expected.get("target", 1.0) if isinstance(expected, dict) else float(expected)
        tolerance = expected.get("tolerance", 0.5) if isinstance(expected, dict) else 0.5

        diff = abs(result_value - target)
        correct = diff <= tolerance
        score = max(0, int(100 - (diff / max(tolerance, 0.01)) * 50)) if not correct else 100

        if correct:
            feedback = f"🧪 Excellent! Result: {result_value} (Target: {target} ± {tolerance})"
        else:
            feedback = f"Not quite. Result: {result_value}, Target: {target}. Adjust parameters."

        return correct, score, feedback, {"actual": result_value, "target": target}

    # ═════════════════════════════════════
    # HELPERS
    # ═════════════════════════════════════

    def _get_rag_context(self, node_ids):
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
                chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=1)
                return " ".join([c['chunk_text'][:200] for c in chunks[:3]])
        except Exception as e:
            print(f"ActivityEngine RAG error: {e}")
        return ""

    def _get_topic_names(self, node_ids):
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

    def _fallback_activity(self, activity_type, topic_names, profile):
        """Generate a fallback activity when LLM fails."""
        topic = topic_names[0] if topic_names else "this topic"
        info = ACTIVITY_TYPES.get(activity_type, ACTIVITY_TYPES["MYSTERY"])

        return {
            "activity_type": activity_type,
            "type_info": info,
            "title": f"{info['icon']} {info['name']}: {topic}",
            "story": f"Explore {topic} through this {info['name'].lower()} challenge.",
            "validation_type": "selection",
            "clues": [
                {"id": "C1", "text": f"Key concept of {topic}", "is_relevant": True, "icon": "🔎"},
                {"id": "C2", "text": f"Common misconception about {topic}", "is_relevant": False, "icon": "❌"},
                {"id": "C3", "text": f"Important application of {topic}", "is_relevant": True, "icon": "🔎"},
                {"id": "C4", "text": f"Unrelated concept", "is_relevant": False, "icon": "❌"}
            ],
            "expected": ["C1", "C3"],
            "correct_clue_ids": ["C1", "C3"],
            "hint": f"Think about what's most fundamental to {topic}.",
            "solution": f"The key concepts directly relate to understanding {topic}."
        }


# Singleton
activity_engine = ActivityEngine()
