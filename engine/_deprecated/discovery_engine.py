"""
Project Genesis — Conversational Discovery Engine
───────────────────────────────────────────────────
Replaces the rigid alignment + diagnostic flow with a truly conversational,
multi-turn AI dialogue that deeply understands the student's real need.

The engine maintains conversation state, adapts questions based on answers,
and builds an "Intent Profile" that drives all downstream learning phases.
"""

import json
from engine.llm_engine import llm_engine
from engine.rag_engine import rag_engine


class IntentProfile:
    """Structured representation of what the AI learned about the student."""
    def __init__(self):
        self.learning_goal = ""
        self.current_level = "unknown"   # beginner / intermediate / advanced
        self.pain_points = []
        self.preferred_style = "mixed"   # analytical / visual / hands_on / mixed
        self.real_world_context = ""
        self.confidence_level = "medium"  # low / medium / high
        self.topics = []
        self.readiness_score = 0.0       # 0-1, how ready the AI is to proceed

    def to_dict(self):
        return {
            "learning_goal": self.learning_goal,
            "current_level": self.current_level,
            "pain_points": self.pain_points,
            "preferred_style": self.preferred_style,
            "real_world_context": self.real_world_context,
            "confidence_level": self.confidence_level,
            "topics": self.topics,
            "readiness_score": self.readiness_score
        }

    def to_context_string(self):
        """Compact string for LLM prompt injection."""
        parts = [f"Goal: {self.learning_goal}"]
        if self.current_level != "unknown":
            parts.append(f"Level: {self.current_level}")
        if self.pain_points:
            parts.append(f"Struggles: {', '.join(self.pain_points)}")
        if self.real_world_context:
            parts.append(f"Context: {self.real_world_context}")
        parts.append(f"Style: {self.preferred_style}")
        return " | ".join(parts)


# ─── QUESTION STRATEGIES ───
# Each turn has a strategy that determines what the AI asks next.
# The engine picks the best strategy based on what's still unknown.

QUESTION_STRATEGIES = [
    {
        "id": "goal_discovery",
        "target_field": "learning_goal",
        "priority": 10,
        "description": "Understand what the student actually wants to achieve",
        "example_angle": "real-world application, exam prep, project, curiosity"
    },
    {
        "id": "level_probe",
        "target_field": "current_level",
        "priority": 8,
        "description": "Gauge current understanding level naturally",
        "example_angle": "ask them to explain a concept in their own words"
    },
    {
        "id": "pain_point_dig",
        "target_field": "pain_points",
        "priority": 7,
        "description": "Find specific areas of confusion or frustration",
        "example_angle": "what trips them up, what feels counterintuitive"
    },
    {
        "id": "style_sense",
        "target_field": "preferred_style",
        "priority": 5,
        "description": "Understand how they learn best",
        "example_angle": "do they prefer formulas, diagrams, experiments, stories"
    },
    {
        "id": "context_anchor",
        "target_field": "real_world_context",
        "priority": 6,
        "description": "Connect to their real world",
        "example_angle": "what problems in their life relate to these topics"
    }
]


class DiscoveryEngine:
    """
    Stateful conversational engine that replaces alignment + diagnostic.
    
    Flow:
    1. AI introduces itself and asks first probing question (using RAG context)
    2. Student responds
    3. AI classifies the response → updates IntentProfile
    4. AI checks readiness → if enough info, recommend proceeding
    5. Otherwise, ask next adaptive question
    """

    def __init__(self):
        self.min_turns = 2
        self.max_turns = 5

    def start_dialogue(self, node_ids):
        """
        Begins the discovery dialogue. Returns the first AI message.
        """
        # Get RAG context for the selected topics
        topic_context = self._get_topic_context(node_ids)
        topic_names = self._get_topic_names(node_ids)

        prompt = f"""You are the AI ARCHITECT of Project Genesis, a deeply intelligent learning companion.
A student has just selected these topics to study: {topic_names}

Textbook context: {topic_context[:500]}

Your task: Start a warm but probing conversation. Do NOT list pre-made questions.
Instead, introduce yourself naturally and ask ONE deeply thoughtful question that:
- Connects to their real life
- Is specific to the topics they selected
- Makes them THINK about WHY they want to learn this
- Feels like talking to a brilliant friend, not a quiz

Start with a brief 1-sentence greeting, then ask your question.
Keep it under 40 words total. Use emoji sparingly (max 1).
"""
        response = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=100)

        if not response:
            response = f"🔬 I see you've picked {', '.join(topic_names[:3])}. Before we dive in — what sparked your interest? Is there a specific problem you're trying to solve, or are you exploring?"

        return {
            "message": response,
            "phase": "discovery",
            "turn": 0,
            "profile": IntentProfile().to_dict()
        }

    def process_response(self, student_answer, conversation_history, node_ids, current_profile_dict):
        """
        Processes a student's response:
        1. Classifies the answer to update the intent profile
        2. Checks if we have enough information
        3. Either generates the next question or signals readiness
        """
        profile = self._dict_to_profile(current_profile_dict)
        topic_names = self._get_topic_names(node_ids)
        topic_context = self._get_topic_context(node_ids)
        turn = len(conversation_history) // 2  # Each turn = 1 AI msg + 1 student msg

        # ─── Step 1: Classify the student's response ───
        profile = self._classify_response(student_answer, conversation_history, profile, topic_names)

        # ─── Step 2: Check readiness ───
        profile.readiness_score = self._calculate_readiness(profile, turn)

        if turn >= self.min_turns and profile.readiness_score >= 0.7:
            # We have enough info — signal completion
            summary = self._generate_synthesis(profile, topic_names)
            return {
                "message": summary,
                "phase": "discovery_complete",
                "turn": turn + 1,
                "profile": profile.to_dict(),
                "ready": True
            }

        if turn >= self.max_turns:
            # Max turns reached — wrap up regardless
            summary = self._generate_synthesis(profile, topic_names)
            return {
                "message": summary,
                "phase": "discovery_complete",
                "turn": turn + 1,
                "profile": profile.to_dict(),
                "ready": True
            }

        # ─── Step 3: Generate next adaptive question ───
        next_strategy = self._pick_next_strategy(profile)
        next_question = self._generate_adaptive_question(
            next_strategy, student_answer, conversation_history,
            profile, topic_names, topic_context
        )

        return {
            "message": next_question,
            "phase": "discovery",
            "turn": turn + 1,
            "profile": profile.to_dict(),
            "ready": False
        }

    def _classify_response(self, answer, history, profile, topic_names):
        """Use LLM to extract intent signals from the student's answer."""
        history_text = "\n".join([f"{'AI' if i%2==0 else 'Student'}: {msg}" 
                                  for i, msg in enumerate(history[-6:])])

        prompt = f"""Analyze this student's response in a learning conversation.
Topics: {topic_names}
Recent dialogue:
{history_text}
Student just said: "{answer}"

Extract the following (respond as JSON only):
{{
  "learning_goal": "what they want to achieve (empty string if unclear)",
  "current_level": "beginner/intermediate/advanced/unknown",
  "pain_points": ["specific struggles mentioned"],
  "preferred_style": "analytical/visual/hands_on/mixed",
  "real_world_context": "any real-world connection mentioned (empty if none)",
  "confidence_level": "low/medium/high"
}}
"""
        result = llm_engine.generate_json(prompt, temperature=0.2, max_tokens=300)

        if result and isinstance(result, dict):
            if result.get("learning_goal"):
                profile.learning_goal = result["learning_goal"]
            if result.get("current_level", "unknown") != "unknown":
                profile.current_level = result["current_level"]
            if result.get("pain_points"):
                profile.pain_points = list(set(profile.pain_points + result["pain_points"]))
            if result.get("preferred_style", "mixed") != "mixed":
                profile.preferred_style = result["preferred_style"]
            if result.get("real_world_context"):
                profile.real_world_context = result["real_world_context"]
            if result.get("confidence_level"):
                profile.confidence_level = result["confidence_level"]
        else:
            # Fallback: simple keyword extraction
            answer_lower = answer.lower()
            if not profile.learning_goal:
                if any(w in answer_lower for w in ["exam", "test", "marks", "score"]):
                    profile.learning_goal = "exam preparation"
                elif any(w in answer_lower for w in ["project", "build", "make", "create"]):
                    profile.learning_goal = "practical project"
                elif any(w in answer_lower for w in ["understand", "learn", "know", "curious", "exploring", "explore"]):
                    profile.learning_goal = "deep understanding"
                elif len(answer.strip()) > 3:
                    profile.learning_goal = str(answer.strip())[:40]
            if any(w in answer_lower for w in ["confused", "hard", "difficult", "stuck", "don't understand"]):
                profile.confidence_level = "low"
                if not profile.pain_points:
                    profile.pain_points.append("general difficulty with concepts")

        profile.topics = topic_names
        return profile

    def _calculate_readiness(self, profile, turn):
        """Calculate how ready the AI is to proceed (0-1)."""
        score = 0.0
        if profile.learning_goal:
            score += 0.35
        if profile.current_level != "unknown":
            score += 0.20
        if profile.pain_points:
            score += 0.15
        if profile.real_world_context:
            score += 0.15
        if profile.preferred_style != "mixed":
            score += 0.15
        # Bonus for more turns
        score += min(turn * 0.05, 0.15)
        return min(1.0, score)

    def _pick_next_strategy(self, profile):
        """Pick the most valuable question to ask next."""
        candidates = []
        for strategy in QUESTION_STRATEGIES:
            field = strategy["target_field"]
            value = getattr(profile, field, None)
            # Check if this field is still empty/default
            if field == "learning_goal" and not value:
                candidates.append(strategy)
            elif field == "current_level" and value == "unknown":
                candidates.append(strategy)
            elif field == "pain_points" and not value:
                candidates.append(strategy)
            elif field == "preferred_style" and value == "mixed":
                candidates.append(strategy)
            elif field == "real_world_context" and not value:
                candidates.append(strategy)

        if not candidates:
            # All fields filled — ask a deepening question
            return {
                "id": "deepening",
                "target_field": "pain_points",
                "priority": 3,
                "description": "Go deeper on what they've shared",
                "example_angle": "elaborate on their goal or struggle"
            }

        candidates.sort(key=lambda x: x["priority"], reverse=True)
        return candidates[0]

    def _generate_adaptive_question(self, strategy, last_answer, history, profile, topic_names, topic_context):
        """Generate the next conversational question based on strategy."""
        history_text = "\n".join([f"{'AI' if i%2==0 else 'Student'}: {msg}" 
                                  for i, msg in enumerate(history[-4:])])

        prompt = f"""You are the AI ARCHITECT having a natural conversation with a student.
Topics: {topic_names}
Textbook context: {topic_context[:300]}

Conversation so far:
{history_text}
Student just said: "{last_answer}"

Your goal now: {strategy['description']}
Angle to explore: {strategy['example_angle']}

What I already know about them: {profile.to_context_string()}

Respond naturally — acknowledge what they said (briefly), then ask ONE follow-up question.
- Be conversational, not clinical
- Connect to their specific topics
- Make them reflect deeply
- Under 35 words. Use emoji sparingly (max 1).
"""
        question = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=80)
        
        if not question:
            # Fallback questions based on strategy
            fallbacks = {
                "goal_discovery": f"That's interesting! What's the one thing about {topic_names[0] if topic_names else 'this'} that would make you feel confident?",
                "level_probe": f"Quick check — if someone asked you to explain {topic_names[0] if topic_names else 'this topic'} to a friend, how would you start?",
                "pain_point_dig": "What part of this feels most confusing or unintuitive to you?",
                "style_sense": "When you study, do you prefer working through problems, watching experiments, or reading explanations?",
                "context_anchor": "Is there a situation in your daily life where this topic actually shows up?",
                "deepening": "Tell me more — what specifically about that feels challenging?"
            }
            question = fallbacks.get(strategy["id"], "What else would help me understand what you need?")

        return question

    def _generate_synthesis(self, profile, topic_names):
        """Generate a synthesis message showing the student their profile."""
        prompt = f"""You are the AI ARCHITECT. You've completed your discovery dialogue.

Student profile:
- Goal: {profile.learning_goal or 'general learning'}
- Level: {profile.current_level}
- Struggles: {', '.join(profile.pain_points) if profile.pain_points else 'none identified'}
- Prefers: {profile.preferred_style}
- Context: {profile.real_world_context or 'general study'}
- Topics: {', '.join(topic_names)}

Write a brief (2-3 sentences) synthesis:
1. Acknowledge their goal
2. Tell them what you'll do for them (customize activities, focus on their weak spots)
3. Sound confident and exciting

Under 50 words. Start with "✨ Perfect."
"""
        synthesis = llm_engine.generate_text(prompt, temperature=0.5, max_tokens=100)
        if not synthesis:
            goal = profile.learning_goal or "mastering these topics"
            synthesis = f"✨ Perfect. I understand your goal: {goal}. I'm building a personalized lab with activities designed around your needs — from hands-on experiments to analytical challenges. Let's begin!"

        return synthesis

    def _get_topic_context(self, node_ids):
        """Get RAG textbook context for the selected topics."""
        if not node_ids:
            return "General science concepts"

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
                if chunks:
                    return " ".join([c['chunk_text'][:200] for c in chunks[:3]])
        except Exception as e:
            print(f"Discovery RAG error: {e}")

        return "General science concepts"

    def _get_topic_names(self, node_ids):
        """Extract human-readable topic names from node IDs."""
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

        # Fallback: parse from node IDs
        return [nid.split('_chap_')[1] if '_chap_' in nid else nid for nid in node_ids[:5]]

    def _dict_to_profile(self, d):
        """Convert a dict back to IntentProfile."""
        p = IntentProfile()
        p.learning_goal = d.get("learning_goal", "")
        p.current_level = d.get("current_level", "unknown")
        p.pain_points = d.get("pain_points", [])
        p.preferred_style = d.get("preferred_style", "mixed")
        p.real_world_context = d.get("real_world_context", "")
        p.confidence_level = d.get("confidence_level", "medium")
        p.topics = d.get("topics", [])
        p.readiness_score = d.get("readiness_score", 0.0)
        return p


# Singleton
discovery_engine = DiscoveryEngine()
