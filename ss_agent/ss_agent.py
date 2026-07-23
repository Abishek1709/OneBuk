import re
import json
from datetime import datetime
from dataclasses import dataclass, field
from ss_agent.concept_dictionary import get_concept_and_subject
from ss_agent.session_manager import SessionManager
from ss_agent.llm_client import LLMClient

@dataclass  
class DocumentContext:
    document_name: str = ""
    subject: str = "Unknown"
    chapter: str = ""
    class_level: int = 0
    key_topics: list = field(default_factory=list)

# Constants for schema values
INTENTS = ["question", "answer", "confusion", "acknowledgement", "meta", "unknown"]
INPUT_TYPES = ["ask", "provide_answer", "clarify", "meta", "unknown"]
CONFIDENCE_LEVELS = ["LOW", "MEDIUM", "HIGH"]

class SSAgent:
    def __init__(self, session_id: str, class_level: int = 0, current_topics: list = None, context: DocumentContext = None):
        self.session_id = session_id
        self.class_level = class_level
        self.current_topics = current_topics or [] # List of topics from the selected book chapters
        self.context = context or DocumentContext()
        if self.context.key_topics and not self.current_topics:
            self.current_topics = self.context.key_topics
        
        self.session_manager = SessionManager()
        self.llm_client = LLMClient()
        
        # Ensure session exists in DB
        self.session_manager.create_session(session_id, "Student", class_level or self.context.class_level)

    def classify(self, raw_input: str, force_llm: bool = False) -> dict:
        """Main processing pipeline."""
        # 1. Normalize
        normalized = self._normalize_input(raw_input)
        turn_id = self.session_manager.get_turn_count(self.session_id) + 1
        
        # FIX 2: Frustration Counter
        history = self.session_manager.get_history(self.session_id, limit=1)
        last_turn = history[0] if history else None
        
        repeat_count = 0
        last_input = last_turn.get("raw_input", "") if last_turn else ""
        last_clarification = ""
        if last_turn:
            last_pkg = json.loads(last_turn.get("intent_package", "{}"))
            last_clarification = last_pkg.get("clarification_question", "")
            repeat_count = last_turn.get("consecutive_repeat_count", 0)

        if raw_input.strip().lower() == last_input.strip().lower():
            repeat_count += 1
        else:
            repeat_count = 0

        # 2. Tier 1 (Rules)
        t1_result = self._tier1_classify(normalized)
        
        # Force frustration if repeats occur
        if repeat_count >= 2:
            t1_result["intent"] = "confusion"
            t1_result["student_state"] = "FRUSTRATION_SIGNAL"
            t1_result["frustration_flag"] = True
            t1_result["needs_clarification"] = False
            t1_result["clarification_question"] = ""
            t1_result["recommended_mode"] = "EXPLAIN"
            t1_result["forced_explain_mode"] = True

        # 3. Confidence Evaluation & Tier 2 Escalation
        final_package = t1_result
        
        if force_llm or self._should_escalate(t1_result):
            # FIX 3: Conversation History for LLM
            full_history = self.session_manager.get_history(self.session_id, limit=5)
            formatted_history = ""
            for h in reversed(full_history):
                formatted_history += f"Student: {h['raw_input']}\nAgent: {json.loads(h['intent_package']).get('intent', 'unknown')}\n"

            llm_res = self.llm_client.classify_with_llm({
                "context_block": f"DOC_CONTEXT: {self.context.subject} | {self.context.chapter}",
                "history_block": f"RECENT CONVERSATION:\n{formatted_history}",
                "normalized_input": normalized,
                "class_level": self.class_level or self.context.class_level,
                "turn_id": turn_id,
                "current_subject": self.context.subject if self.context.subject != "Unknown" else t1_result.get("subject", "Unknown"),
                "available_concepts": self.current_topics
            })
            if llm_res:
                final_package.update(llm_res)
                final_package["classification_tier"] = 2
                final_package["classification_confidence"] = 0.9
            else:
                if final_package["intent"] == "unknown":
                    final_package = self._get_safe_fallback(raw_input)
        
        # FIX 4: Same Clarification Question Block
        if final_package.get("clarification_question") == last_clarification and last_clarification != "":
            final_package["needs_clarification"] = False
            final_package["clarification_question"] = ""
            final_package["recommended_mode"] = "EXPLAIN"
            final_package["forced_explain_mode"] = True

        # Add metadata
        final_package.update({
            "session_id": self.session_id,
            "turn_id": turn_id,
            "timestamp": datetime.utcnow().isoformat(),
            "raw_input": raw_input,
            "normalized_input": normalized,
            "frustration_flag": final_package.get("frustration_flag", False)
        })
        
        # 4. Final Validation (Schema Guard)
        final_package = self._ensure_schema(final_package)
        
        # 5. Persist to SQLite
        self.session_manager.log_turn(
            turn_id, self.session_id, raw_input, final_package, 
            repeat_count=repeat_count, 
            last_clarification=final_package.get("clarification_question", "")
        )
        
        return final_package

    def _normalize_input(self, raw: str) -> str:
        """Minimal normalization: lowercase, strip, basic punctuation."""
        if not raw: return ""
        text = raw.lower().strip()
        # Basic contraction expansion
        text = re.sub(r"i['m]*", "i am", text)
        text = re.sub(r"don['t]*", "do not", text)
        text = re.sub(r"can['t]*", "cannot", text)
        text = re.sub(r"it['s]*", "it is", text)
        text = re.sub(r"i dont", "i do not", text)
        text = re.sub(r"i am", "i am", text) # Ensure consistent am
        # Remove excessive punctuation
        text = re.sub(r"[!?.]{2,}", lambda m: m.group(0)[0], text)
        return text

    def _tier1_classify(self, text: str) -> dict:
        """Deterministic rule-based classification."""
        concept, subject = get_concept_and_subject(text)
        
        # FIX 1: Inject Document Context into Tier 1
        if self.context.subject != "Unknown":
            subject = self.context.subject
            
        # Override concept if any of the "current_topics" from the book match
        for topic in self.current_topics:
            if topic.lower() in text:
                concept = topic
                break
        
        # Intent Detection
        intent = "unknown"
        
        # Check Confusion first (highest priority)
        confusion_keywords = [
            "confused", "not clear", "help", "do not know", "idk", "wait", 
            "too hard", "not understand", "stuck", "difficulty", "dont get", 
            "do not get", "feel low", "no idea", "confusing", "hard to follow",
            "remember", "forget", "dates", "names", "memorize"
        ]
        for w in confusion_keywords:
            if re.search(rf"\b{re.escape(w)}\b", text):
                intent = "confusion"
                if not concept:
                    concept = w
                break
        
        # Check for Meta-comments / Frustration
        if intent == "unknown":
            if any(re.search(rf"\b{re.escape(w)}\b", text) for w in ["understanding", "understand me", "real person", "are you", "u there", "help me", "stop"]):
                intent = "meta"
            # Then Questions
            elif any(re.search(rf"\b{re.escape(w)}\b", text) for w in ["what", "how", "why", "can you", "explain", "tell", "define", "what is", "how does"]):
                intent = "question"
            # Then Acknowledgements
            elif any(re.search(rf"\b{re.escape(w)}\b", text) for w in ["yes", "no", "ok", "got it", "i see", "understood", "right", "correct"]):
                intent = "acknowledgement"
        
        # Input Type
        input_type = "unknown"
        if intent == "question":
            input_type = "ask"
        elif intent == "acknowledgement":
            input_type = "clarify"
        
        # Clarity Score (simple heuristic)
        clarity = min(len(text.split()) / 5.0, 1.0) if text else 0.0
        
        return {
            "intent": intent,
            "input_type": input_type,
            "is_answer": False, # Tier 1 cannot reliably detect an answer without context
            "needs_clarification": len(text) < 5 or intent == "unknown",
            "clarity_score": round(clarity, 2),
            "confidence_level": "HIGH" if intent != "unknown" and concept else "MEDIUM",
            "target_concept": concept or "",
            "subject": subject,
            "classification_tier": 1,
            "classification_confidence": 0.8 if intent != "unknown" else 0.4
        }

    def _should_escalate(self, t1: dict) -> bool:
        """Conditions to trigger Tier 2 LLM."""
        # Escalate if we don't know the intent OR if we have an intent but no concept
        if t1["intent"] == "unknown":
            return True
        if t1["intent"] == "question" and not t1["target_concept"]:
            return True
        return False

    def _get_safe_fallback(self, raw: str) -> dict:
        """Guaranteed default response for failed/ambiguous states."""
        return {
            "intent": "unknown",
            "input_type": "unknown",
            "is_answer": False,
            "needs_clarification": True,
            "clarity_score": 0.1,
            "confidence_level": "LOW",
            "target_concept": "",
            "subject": "Unknown",
            "classification_tier": 1,
            "classification_confidence": 0.3,
            "clarification_question": f"I'm not sure I understood '{raw}'. Could you rephrase that?"
        }

    def _ensure_schema(self, p: dict) -> dict:
        """Enforce field presence and value constraints."""
        defaults = {
            "intent": "unknown",
            "input_type": "unknown",
            "is_answer": False,
            "needs_clarification": True,
            "clarity_score": 0.0,
            "confidence_level": "LOW",
            "target_concept": "",
            "subject": "Unknown",
            "classification_tier": 1,
            "classification_confidence": 0.0
        }
        for k, v in defaults.items():
            if k not in p:
                p[k] = v
        
        # Value constraints
        if p["intent"] not in INTENTS: p["intent"] = "unknown"
        if p["input_type"] not in INPUT_TYPES: p["input_type"] = "unknown"
        if p["confidence_level"] not in CONFIDENCE_LEVELS: p["confidence_level"] = "LOW"
        
        return p

    def get_session_history(self, limit=10):
        return self.session_manager.get_history(self.session_id, limit)
