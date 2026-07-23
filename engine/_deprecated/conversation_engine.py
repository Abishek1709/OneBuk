"""
IAECLS -- Conversational Intelligence Engine
---------------------------------------------
A stateful, adaptive conversational system that behaves like a human tutor.
It diagnoses user intent, knowledge level, and confusion through natural
dialogue before triggering any structured learning.

Key Design Principles:
- NO fixed question sets -- every question is dynamically generated
- Conversation evolves based on user responses
- Delays content delivery until it truly understands the user
- Works across ALL subjects (STEM + non-STEM)
"""

import sys
import time
import json
from engine.llm_engine import llm_engine
from engine.session_memory import SessionMemory

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


# ─── CONVERSATION STATE ───

class ConversationState:
    """Full state of the ongoing conversation."""
    def __init__(self):
        self.intent = ""                # learning / problem_solving / revision / curiosity / confusion
        self.user_level = "unknown"     # beginner / intermediate / advanced
        self.concept_focus = []         # concepts the user is interested in
        self.confusion_points = []      # specific points of confusion
        self.misconceptions = []        # early-detected misconceptions
        self.conversation_depth = 0     # how many meaningful exchanges
        self.confidence = 0.0           # 0-1, how confident we are about the user
        self.subject_type = ""          # quantitative / conceptual / narrative
        self.preferred_style = "mixed"  # analytical / visual / hands_on / mixed
        self.real_world_context = ""
        self.learning_goal = ""
        self.history = []               # list of {"role": "ai"|"user", "text": "..."}
        self.strategy_history = []      # strategies already used (avoid repeating)

    def to_dict(self):
        return {
            "intent": self.intent,
            "user_level": self.user_level,
            "concept_focus": self.concept_focus,
            "confusion_points": self.confusion_points,
            "misconceptions": self.misconceptions,
            "conversation_depth": self.conversation_depth,
            "confidence": self.confidence,
            "subject_type": self.subject_type,
            "preferred_style": self.preferred_style,
            "real_world_context": self.real_world_context,
            "learning_goal": self.learning_goal,
            "history": self.history,
            "strategy_history": self.strategy_history
        }

    @staticmethod
    def from_dict(d):
        s = ConversationState()
        s.intent = d.get("intent", "")
        s.user_level = d.get("user_level", "unknown")
        s.concept_focus = d.get("concept_focus", [])
        s.confusion_points = d.get("confusion_points", [])
        s.misconceptions = d.get("misconceptions", [])
        s.conversation_depth = d.get("conversation_depth", 0)
        s.confidence = d.get("confidence", 0.0)
        s.subject_type = d.get("subject_type", "")
        s.preferred_style = d.get("preferred_style", "mixed")
        s.real_world_context = d.get("real_world_context", "")
        s.learning_goal = d.get("learning_goal", "")
        s.history = d.get("history", [])
        s.strategy_history = d.get("strategy_history", [])
        return s

    def profile_summary(self):
        parts = []
        if self.learning_goal:
            parts.append(f"Goal: {self.learning_goal}")
        if self.user_level != "unknown":
            parts.append(f"Level: {self.user_level}")
        if self.intent:
            parts.append(f"Intent: {self.intent}")
        if self.confusion_points:
            parts.append(f"Confused about: {', '.join(self.confusion_points[:3])}")
        if self.concept_focus:
            parts.append(f"Focus: {', '.join(self.concept_focus[:3])}")
        if self.preferred_style != "mixed":
            parts.append(f"Style: {self.preferred_style}")
        return " | ".join(parts) if parts else "No profile yet"


# ─── INTENT DETECTION ───

class IntentDetector:
    """Detects user intent from input using deterministic heuristics first, LLM second."""

    INTENT_KEYWORDS = {
        "learning":        ["learn", "study", "understand", "teach", "explain", "what is", "how does"],
        "problem_solving": ["solve", "calculate", "find", "compute", "answer", "work out", "how to"],
        "revision":        ["revise", "review", "refresh", "forgot", "remind", "recap", "again"],
        "curiosity":       ["why", "wonder", "curious", "interesting", "what if", "how come"],
        "confusion":       ["confused", "don't get", "unclear", "stuck", "lost", "help", "makes no sense"]
    }

    @staticmethod
    def detect_intent(user_input):
        """Detect intent using keyword matching first, LLM fallback."""
        text = user_input.lower()

        # Deterministic first pass
        scores = {}
        for intent, keywords in IntentDetector.INTENT_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[intent] = score

        if scores:
            return max(scores, key=scores.get)

        # LLM fallback for ambiguous cases
        prompt = f"""Classify this student message into ONE category.
Categories: learning, problem_solving, revision, curiosity, confusion

Student said: "{user_input[:200]}"

Respond with ONLY the category name, nothing else."""

        result = llm_engine.generate_text(prompt, temperature=0.1, max_tokens=20)
        if result:
            result = result.strip().lower()
            if result in IntentDetector.INTENT_KEYWORDS:
                return result

        return "learning"  # safe default


# ─── KNOWLEDGE STATE ESTIMATOR ───

class KnowledgeEstimator:
    """Estimates user knowledge level from conversation context."""

    LEVEL_SIGNALS = {
        "advanced": ["derive", "proof", "theorem", "optimize", "eigenvalue", "integral",
                      "mechanism", "synthesis", "analyze critically", "compare and contrast"],
        "intermediate": ["formula", "equation", "example", "apply", "calculate",
                         "relationship", "depends on", "because"],
        "beginner": ["what is", "basic", "simple", "start", "beginning",
                     "don't know", "never learned", "first time"]
    }

    @staticmethod
    def estimate_knowledge_state(user_input, history=None):
        """Estimate knowledge level from current input + history."""
        text = user_input.lower()
        if history:
            text += " " + " ".join([h["text"].lower() for h in history[-4:] if h["role"] == "user"])

        scores = {"advanced": 0, "intermediate": 0, "beginner": 0}
        for level, signals in KnowledgeEstimator.LEVEL_SIGNALS.items():
            for signal in signals:
                if signal in text:
                    scores[level] += 1

        # Vocabulary complexity as a secondary signal
        words = text.split()
        avg_word_len = sum(len(w) for w in words) / max(1, len(words))
        if avg_word_len > 7:
            scores["advanced"] += 1
        elif avg_word_len < 4.5:
            scores["beginner"] += 1

        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return "unknown"
        return best

    @staticmethod
    def detect_early_misconceptions(user_input):
        """Detect potential misconceptions from user phrasing."""
        misconceptions = []
        text = user_input.lower()

        # Common physics misconceptions
        if "current gets used up" in text or "electricity is used" in text:
            misconceptions.append("Current conservation misconception")
        if "heavier objects fall faster" in text:
            misconceptions.append("Galileo gravity misconception")
        if "cold flows" in text or "cold moves" in text:
            misconceptions.append("Heat transfer direction misconception")

        # Common biology misconceptions
        if "plants breathe co2" in text and "only" in text:
            misconceptions.append("Plant respiration misconception")

        # Common math misconceptions
        if "multiply makes bigger" in text:
            misconceptions.append("Multiplication scaling misconception")

        return misconceptions


# ─── CONVERSATION STRATEGY ENGINE ───

class StrategyEngine:
    """Selects the best conversational strategy based on current state."""

    STRATEGIES = {
        "narrowing": {
            "description": "User is vague -- narrow down their need",
            "trigger": lambda s: not s.intent or not s.concept_focus,
            "prompt_hint": "Ask a specific narrowing question. Example: 'Are you looking to understand the concept or solve a specific problem?'"
        },
        "probing": {
            "description": "User seems confused -- probe deeper",
            "trigger": lambda s: s.intent == "confusion" or s.confusion_points,
            "prompt_hint": "Gently probe what exactly feels unclear. Example: 'What part feels most confusing -- the concept itself or applying it?'"
        },
        "bridging": {
            "description": "User has partial understanding -- bridge the gap",
            "trigger": lambda s: s.user_level == "intermediate" or (s.user_level != "unknown" and s.intent == "learning"),
            "prompt_hint": "Connect what they know to what they need. Example: 'You mentioned X -- how do you think that connects to Y?'"
        },
        "challenging": {
            "description": "User is advanced -- challenge them",
            "trigger": lambda s: s.user_level == "advanced",
            "prompt_hint": "Ask a thought-provoking question that tests depth. Example: 'What would happen if we changed this variable?'"
        },
        "anchoring": {
            "description": "Connect to real world",
            "trigger": lambda s: not s.real_world_context and s.conversation_depth >= 1,
            "prompt_hint": "Find a real-world connection. Example: 'Where have you seen this concept in everyday life?'"
        },
        "style_discovery": {
            "description": "Learn how they prefer to learn",
            "trigger": lambda s: s.preferred_style == "mixed" and s.conversation_depth >= 2,
            "prompt_hint": "Discover learning preference. Example: 'Do you prefer working through formulas, seeing diagrams, or hands-on experiments?'"
        }
    }

    @staticmethod
    def select_strategy(state):
        """Pick the best strategy that hasn't been used recently."""
        candidates = []
        for name, strategy in StrategyEngine.STRATEGIES.items():
            if name in state.strategy_history[-2:]:
                continue  # avoid repeating last 2 strategies
            if strategy["trigger"](state):
                candidates.append(name)

        if not candidates:
            # Fallback: pick first unused strategy
            for name in StrategyEngine.STRATEGIES:
                if name not in state.strategy_history[-3:]:
                    return name
            return "probing"  # ultimate fallback

        # Prioritize based on what info we're missing most
        priority_order = ["narrowing", "probing", "bridging", "anchoring", "style_discovery", "challenging"]
        for p in priority_order:
            if p in candidates:
                return p

        return candidates[0]

    # --- BUG 3 FIX: SOCRATIC PIPELINE ---

    @staticmethod
    def interpret_answer(answer: str, concept_graph: dict) -> dict:
        """
        Extracts meaning from student answer.
        Uses keyword matching and LLM to map answer to concept_graph nodes.
        """
        prompt = f"""Interpret this student answer in the context of learning.
Answer: "{answer}"
Available Concepts: {list(concept_graph.keys())[:20]}

Respond in JSON format:
{{
  "type": "real_world_anchor" | "definition_attempt" | "misconception" | "confusion_signal",
  "keywords": ["word1", "word2"],
  "mapped_concept": "ConceptName" | null,
  "confidence": 0.0-1.0
}}"""
        
        try:
            result = llm_engine.generate_text(prompt, temperature=0.1, max_tokens=150)
            # Try to find JSON in the response
            start = result.find('{')
            end = result.rfind('}') + 1
            if start != -1 and end != 0:
                return json.loads(result[start:end])
        except:
            pass
            
        return {
            "type": "definition_attempt",
            "keywords": [],
            "mapped_concept": None,
            "confidence": 0.5
        }

    @staticmethod
    def get_next_concept(current_anchor: str, concept_graph: dict) -> str:
        """
        Traverses the concept dependency graph to find what to teach next.
        Returns the immediate prerequisite of current_anchor that the student has not yet demonstrated.
        """
        # Search for current_anchor in the graph
        found_node = None
        for subject in concept_graph:
            for chapter in concept_graph[subject]:
                for node in concept_graph[subject][chapter]:
                    if node["name"].lower() == current_anchor.lower() or node["id"] == current_anchor:
                        found_node = node
                        break
                if found_node: break
            if found_node: break
            
        if not found_node:
            # Fallback: just pick the first node in the graph
            for subject in concept_graph:
                for chapter in concept_graph[subject]:
                    if concept_graph[subject][chapter]:
                        return concept_graph[subject][chapter][0]["name"]
            return "General Concept"

        # Check dependencies
        deps = found_node.get("dependencies", [])
        if deps:
            # Return first dependency as a 'prerequisite'
            # In a real system, we'd check student mastery here
            return deps[0]
            
        return found_node["name"]

    @staticmethod
    def generate_question(
        interpreted_answer: dict,
        next_concept: str,
        session_memory: SessionMemory,
        student_level: str
    ) -> str:
        """
        Generates a Socratic question built from student answers.
        """
        history_context = session_memory.to_context_string()
        
        prompt = f"""You are a Socratic tutor. 
Context: {history_context}
Student just said (interpreted): {interpreted_answer}
Goal: Guide them toward "{next_concept}"
Level: {student_level}

Rules:
1. Reference their exact keywords: {interpreted_answer.get('keywords', [])}
2. Do NOT be generic. 
3. Ask ONE thoughtful question.
4. Do NOT repeat these questions: {list(session_memory.questions_asked)}
5. Under 40 words.

Response:"""

        for attempt in range(3):
            question = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=100).strip()
            if not session_memory.has_asked(question):
                return question
            prompt += "\n\nIMPORTANT: You already asked that. Rephrase completely."
            
        return f"That's interesting! How do you think that relates to {next_concept}?"


# ─── SUBJECT TYPE DETECTOR ───

class SubjectTypeDetector:
    """Detects whether the subject is quantitative, conceptual, or narrative."""

    QUANTITATIVE_SIGNALS = ["formula", "equation", "calculate", "solve", "math", "physics",
                            "chemistry", "number", "graph", "function", "derivative", "integral"]
    NARRATIVE_SIGNALS = ["history", "event", "war", "king", "queen", "revolution", "timeline",
                         "civilization", "empire", "treaty", "literature", "story", "poem"]
    CONCEPTUAL_SIGNALS = ["biology", "cell", "organ", "evolution", "ecosystem", "psychology",
                          "philosophy", "ethics", "society", "behavior", "theory"]

    @staticmethod
    def detect(text, concepts=None):
        text = text.lower()
        if concepts:
            text += " " + " ".join(c.lower() for c in concepts)

        q_score = sum(1 for s in SubjectTypeDetector.QUANTITATIVE_SIGNALS if s in text)
        n_score = sum(1 for s in SubjectTypeDetector.NARRATIVE_SIGNALS if s in text)
        c_score = sum(1 for s in SubjectTypeDetector.CONCEPTUAL_SIGNALS if s in text)

        if q_score >= n_score and q_score >= c_score:
            return "quantitative"
        elif n_score >= c_score:
            return "narrative"
        else:
            return "conceptual"


# ─── FEEDBACK EVALUATOR ───

class FeedbackEvaluator:
    """Evaluates user responses to detect understanding level."""

    @staticmethod
    def evaluate_user_response(reply):
        """Returns: 'understood', 'partial', or 'confused'"""
        text = reply.lower()

        confusion_signals = ["don't understand", "confused", "what do you mean",
                             "huh", "still unclear", "lost", "makes no sense",
                             "i don't get", "can you explain again"]
        partial_signals = ["kind of", "sort of", "i think", "maybe", "not sure",
                           "partially", "somewhat"]
        understanding_signals = ["got it", "makes sense", "i see", "understand",
                                 "oh okay", "right", "yes", "exactly", "clear now"]

        c_score = sum(1 for s in confusion_signals if s in text)
        p_score = sum(1 for s in partial_signals if s in text)
        u_score = sum(1 for s in understanding_signals if s in text)

        if c_score > p_score and c_score > u_score:
            return "confused"
        elif u_score > p_score:
            return "understood"
        elif p_score > 0:
            return "partial"

        # Default: if response is long and uses domain terms, likely understood
        if len(text.split()) > 15:
            return "partial"
        return "partial"


# ─── READINESS GATE ───

class ReadinessGate:
    """Determines if enough information has been gathered to proceed to Phase 2."""

    MIN_DEPTH = 2  # Require at least 2 meaningful exchanges

    @staticmethod
    def is_user_ready(state):
        """Returns True if we have enough info to trigger the graph system."""
        # Hard minimum: never ready before MIN_DEPTH turns
        if state.conversation_depth < ReadinessGate.MIN_DEPTH:
            state.confidence = 0.0
            return False

        score = 0.0

        if state.concept_focus:
            score += 0.25
        if state.intent:
            score += 0.20
        if state.user_level != "unknown":
            score += 0.20
        if state.learning_goal:
            score += 0.15
        if state.confusion_points or state.misconceptions:
            score += 0.10
        if state.subject_type:
            score += 0.05
        if state.preferred_style != "mixed":
            score += 0.05

        # Bonus for deeper conversations
        score += min(state.conversation_depth * 0.03, 0.15)

        state.confidence = min(1.0, score)
        return state.confidence >= 0.7


# ─── MAIN CONVERSATION ENGINE ───

class ConversationEngine:
    """
    The core engine that orchestrates the entire conversational flow.
    Behaves like a human tutor -- never asks fixed questions, adapts dynamically.
    """

    def __init__(self):
        self.intent_detector = IntentDetector()
        self.knowledge_estimator = KnowledgeEstimator()
        self.strategy_engine = StrategyEngine()
        self.feedback_evaluator = FeedbackEvaluator()
        self.readiness_gate = ReadinessGate()
        self.subject_detector = SubjectTypeDetector()

    def start_conversation(self, topic_names=None, rag_context=""):
        """Begin a new conversation. Returns the first AI message and state."""
        state = ConversationState()
        if topic_names:
            state.concept_focus = topic_names[:5]

        # Detect subject type from initial topics
        if topic_names:
            state.subject_type = self.subject_detector.detect(
                " ".join(topic_names), topic_names
            )

        # Generate opening message
        opening = self._generate_opening(state, rag_context)
        state.history.append({"role": "ai", "text": opening})

        return {
            "message": opening,
            "phase": "conversation",
            "state": state.to_dict(),
            "ready": False
        }

    def process_user_input(self, user_input, state_dict, rag_context="", session_memory=None, concept_graph=None):
        """
        Process user input, update state, and decide next action.
        """
        state = ConversationState.from_dict(state_dict)
        
        # Guard: if already marked ready
        if state_dict.get("_ready_fired"):
            state.history.append({"role": "user", "text": user_input})
            state.conversation_depth += 1
            return {
                "message": "We're all set! Let's jump into your personalized learning path.",
                "phase": "ready",
                "state": state.to_dict(),
                "ready": True
            }

        state.history.append({"role": "user", "text": user_input})
        state.conversation_depth += 1

        # ── Step 1: Detect intent ──
        if not state.intent:
            state.intent = self.intent_detector.detect_intent(user_input)

        # ── Step 2: Estimate knowledge level ──
        if state.user_level == "unknown":
            level = self.knowledge_estimator.estimate_knowledge_state(
                user_input, state.history
            )
            if level != "unknown":
                state.user_level = level

        # ── Step 3: Detect misconceptions ──
        new_misconceptions = self.knowledge_estimator.detect_early_misconceptions(user_input)
        for m in new_misconceptions:
            if m not in state.misconceptions:
                state.misconceptions.append(m)

        # ── Step 4: Extract concepts and confusion ──
        self._extract_concepts_from_input(user_input, state)

        # ── Step 5: Detect subject type ──
        if not state.subject_type:
            state.subject_type = self.subject_detector.detect(
                user_input, state.concept_focus
            )

        # ── Step 6: Evaluate understanding ──
        understanding = self.feedback_evaluator.evaluate_user_response(user_input)

        # --- BUG 3 FIX Integration ---
        if session_memory and concept_graph:
            # Step A: Interpret
            interpreted = self.strategy_engine.interpret_answer(user_input, concept_graph)
            
            # Step B: Select Next Concept
            current_anchor = interpreted.get("mapped_concept") or (state.concept_focus[0] if state.concept_focus else "General")
            next_concept = self.strategy_engine.get_next_concept(current_anchor, concept_graph)
            
            # Step C: Generate Question
            next_message = self.strategy_engine.generate_question(
                interpreted, next_concept, session_memory, state.user_level
            )
            
            # Record in memory
            session_memory.record_exchange(next_message, user_input)
            session_memory.update_derived_state(
                knowledge_level=state.user_level,
                current_concept=next_concept
            )
        else:
            # Fallback to old behavior if no memory/graph
            strategy_name = self.strategy_engine.select_strategy(state)
            state.strategy_history.append(strategy_name)
            if understanding == "confused" and "probing" in state.strategy_history[-2:]:
                strategy_name = "bridging"
            next_message = self._generate_adaptive_response(
                user_input, state, strategy_name, rag_context, understanding
            )

        # ── Step 7: Check readiness gate ──
        if self.readiness_gate.is_user_ready(state):
            synthesis = self._generate_synthesis(state, user_input)
            state.history.append({"role": "ai", "text": synthesis})
            out_state = state.to_dict()
            out_state["_ready_fired"] = True
            return {
                "message": synthesis,
                "phase": "ready",
                "state": out_state,
                "ready": True
            }

        state.history.append({"role": "ai", "text": next_message})

        return {
            "message": next_message,
            "phase": "conversation",
            "state": state.to_dict(),
            "ready": False
        }

    def _generate_opening(self, state, rag_context):
        """Generate a natural opening message."""
        topics = ", ".join(state.concept_focus[:3]) if state.concept_focus else "your topics"

        prompt = f"""You are an intelligent tutor starting a conversation with a student.
They want to study: {topics}
Textbook context: {rag_context[:400] if rag_context else 'General study'}

Start naturally:
1. Brief warm greeting (1 sentence)
2. One thoughtful question that connects to their real life or motivation
- Do NOT list multiple questions
- Do NOT be generic -- be specific to THEIR topics
- Sound like a curious friend, not a quiz master
Under 35 words."""

        result = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=80)
        if result:
            return result.strip()

        # Deterministic fallback
        return f"Hey! I see you're diving into {topics}. Before we start -- what got you interested? Is there a specific problem you're trying to crack?"

    def _generate_adaptive_response(self, user_input, state, strategy_name, rag_context, understanding):
        """Generate the next conversational message based on strategy."""
        strategy = StrategyEngine.STRATEGIES.get(strategy_name, {})
        history_text = self._format_history(state.history[-6:])

        # Build behavior modifier based on subject type
        behavior = self._get_subject_behavior(state.subject_type)

        prompt = f"""You are an intelligent tutor in a natural conversation.

Conversation so far:
{history_text}

Student just said: "{user_input[:300]}"
Their understanding level: {understanding}
What I know about them: {state.profile_summary()}
Subject type: {state.subject_type or 'unknown'} ({behavior})

My strategy now: {strategy.get('description', 'continue naturally')}
Hint: {strategy.get('prompt_hint', '')}

Textbook context: {rag_context[:300] if rag_context else ''}

Rules:
- Acknowledge what they said (briefly, 1 clause)
- Then ask ONE adaptive follow-up question
- If they're confused, do NOT repeat -- try a different angle
- Be conversational and warm
- Under 35 words
- No bullet points or lists"""

        result = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=80)
        if result:
            return result.strip()

        # Deterministic fallback based on strategy
        fallbacks = {
            "narrowing": "That's helpful! Are you looking to understand the concept deeply, or do you need to solve specific problems?",
            "probing": "I see -- what specific part feels unclear? Is it the definition, the math, or how it all connects?",
            "bridging": "Interesting -- you already know some of this! What would you say is the gap between what you know and what you need?",
            "challenging": "Good foundation! Here's a thought -- what would happen if we changed one of the key variables?",
            "anchoring": "Nice! Can you think of a real-life situation where this concept shows up?",
            "style_discovery": "Quick question -- do you learn better by working through problems, seeing diagrams, or hands-on experiments?"
        }
        return fallbacks.get(strategy_name, "Tell me more about what you're looking for.")

    def _generate_synthesis(self, state, latest_input=""):
        """Generate a synthesis message when ready to proceed."""
        topics = ", ".join(state.concept_focus[:3]) if state.concept_focus else "your topics"
        prompt = f"""You are an intelligent tutor. You've gathered enough info about the student.

Profile:
- Goal: {state.learning_goal or 'understand the topics'}
- Level: {state.user_level}
- Struggles: {', '.join(state.confusion_points) if state.confusion_points else 'none yet'}
- Misconceptions: {', '.join(state.misconceptions) if state.misconceptions else 'none detected'}
- Style: {state.preferred_style}
- Focus: {topics}
- Latest: {latest_input[:80]}

Write a brief synthesis (2-3 sentences):
1. Show you understand their need
2. Tell them what you'll do for them (personalized learning path)
3. Sound confident and exciting
Under 50 words."""

        result = llm_engine.generate_text(prompt, temperature=0.5, max_tokens=100)
        if result:
            return result.strip()

        # Deterministic fallback that varies with state
        goal = state.learning_goal or "mastering these concepts"
        level_msg = f" at a {state.user_level} level" if state.user_level != "unknown" else ""
        struggle_msg = ""
        if state.confusion_points:
            struggle_msg = f" I'll pay special attention to {state.confusion_points[0]}."
        style_msg = ""
        if state.preferred_style != "mixed":
            style_msg = f" with a {state.preferred_style} approach"

        return (f"Got it -- your goal is {goal}{level_msg}. "
                f"I'm building a personalized path for {topics}{style_msg}.{struggle_msg} Let's go!")

    def _extract_concepts_from_input(self, user_input, state):
        """Extract concept mentions and confusion points from user input."""
        text = user_input.lower()

        # Extract learning goal
        goal_signals = {
            "exam": "exam preparation",
            "test": "exam preparation",
            "project": "practical application",
            "homework": "homework help",
            "understand": "deep understanding",
            "curious": "exploratory learning",
            "career": "career preparation"
        }
        if not state.learning_goal:
            for signal, goal in goal_signals.items():
                if signal in text:
                    state.learning_goal = goal
                    break

        # Detect confusion
        confusion_indicators = ["confused about", "don't understand", "unclear about",
                                "struggle with", "hard to grasp", "can't figure out"]
        for indicator in confusion_indicators:
            if indicator in text:
                # Extract what follows the indicator
                idx = text.find(indicator) + len(indicator)
                fragment = text[idx:idx+50].strip()
                if fragment and fragment not in state.confusion_points:
                    state.confusion_points.append(fragment[:40])

        # Detect style preference
        style_map = {
            "visual": "visual", "diagram": "visual", "picture": "visual",
            "formula": "analytical", "math": "analytical", "derive": "analytical",
            "experiment": "hands_on", "try": "hands_on", "build": "hands_on",
            "hands-on": "hands_on", "practical": "hands_on"
        }
        for keyword, style in style_map.items():
            if keyword in text:
                state.preferred_style = style
                break

    def _format_history(self, history):
        """Format conversation history for prompt injection."""
        lines = []
        for h in history:
            role = "AI" if h["role"] == "ai" else "Student"
            lines.append(f"{role}: {h['text'][:100]}")
        return "\n".join(lines) if lines else "(no history yet)"

    def _get_subject_behavior(self, subject_type):
        """Return behavior instructions based on subject type."""
        behaviors = {
            "quantitative": "Focus on formulas, problem-solving steps, and numerical examples",
            "conceptual": "Focus on explanations, analogies, and concept relationships",
            "narrative": "Focus on timelines, cause-effect chains, and storytelling"
        }
        return behaviors.get(subject_type, "Adapt naturally to the subject")


# ─── SINGLETON ───
conversation_engine = ConversationEngine()
