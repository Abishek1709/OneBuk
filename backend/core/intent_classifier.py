"""
OneBuk / IAECLS — Conversational Intent Classifier (Phase 6.3)
=============================================================
Fast, deterministic intent classifier analyzing student conversational utterances.
Executes in < 0.5ms without external model inference or network calls.
Classifies utterances into pedagogical intents:
- CONCEPTUAL_EXPLANATION: Student articulating physical models or theories.
- SIMULATION_ACTION: Student asking about or manipulating circuit components.
- STEP_VERIFICATION: Student checking numerical results or intermediate steps.
- HINT_REQUEST: Student seeking guided scaffolding or feeling blocked.
- CONFUSION_SIGNAL: Student reporting cognitive conflict or difficulty.
- OFF_TOPIC: Conversational greetings, chit-chat, or out-of-domain queries.
"""

import re
from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, List, Optional


class IntentType(str, Enum):
    CONCEPTUAL_EXPLANATION = "CONCEPTUAL_EXPLANATION"
    SIMULATION_ACTION = "SIMULATION_ACTION"
    STEP_VERIFICATION = "STEP_VERIFICATION"
    HINT_REQUEST = "HINT_REQUEST"
    CONFUSION_SIGNAL = "CONFUSION_SIGNAL"
    OFF_TOPIC = "OFF_TOPIC"
    QUESTION_INQUIRY = "QUESTION_INQUIRY"
    SELF_ASSESSMENT_CLAIM = "SELF_ASSESSMENT_CLAIM"



@dataclass
class IntentResult:
    intent: IntentType
    confidence: float
    detected_concept_id: Optional[str]
    detected_formulas: List[str]
    detected_keywords: List[str]
    raw_text: str


class ConversationalIntentClassifier:
    """
    Deterministic rule-and-pattern intent classifier with concept linking.
    """

    CONCEPT_KEYWORDS = {
        "EC_01": ["charge", "coulomb", "electron", "protons", "electrostatic"],
        "EC_02": ["current", "ampere", "amp", "ammeter", "flow of charge", "rate of charge"],
        "EC_03": ["potential", "voltage", "volt", "voltmeter", "potential difference", "electromotive", "work done per charge"],
        "EC_04": ["resistance", "ohm", "resistor", "resistivity", "oppose current", "rheostat"],
        "EC_05": ["ohm's law", "v=ir", "v = ir", "proportional to current", "v/i"],
        "EC_06": ["series", "series circuit", "req = r1 + r2", "end to end"],
        "EC_07": ["parallel", "parallel circuit", "1/req", "branch", "branches"],
        "EC_08": ["power", "watt", "kilowatt", "energy consumption", "p = vi", "p = i^2r"],
        "EC_09": ["heating effect", "joule's law", "heat produced", "h = i^2rt", "dissipation"],
        "EC_10": ["fuse", "mcb", "safety", "short circuit", "overload", "earth wire"]
    }

    FORMULA_PATTERNS = [
        (r'v\s*=\s*i\s*[*·x]?\s*r', "MATH_EQ_V_IR"),
        (r'i\s*=\s*v\s*/\s*r', "MATH_EQ_I_V_R"),
        (r'p\s*=\s*v\s*[*·x]?\s*i', "MATH_EQ_P_VI"),
        (r'p\s*=\s*i\^?2\s*[*·x]?\s*r', "MATH_EQ_P_I2R"),
        (r'p\s*=\s*v\^?2\s*/\s*r', "MATH_EQ_P_V2R"),
        (r'h\s*=\s*i\^?2\s*[*·x]?\s*r\s*[*·x]?\s*t', "MATH_EQ_JOULE_HEATING"),
        (r'r\s*=\s*(?:rho|ρ)\s*[*·x]?\s*l\s*/\s*a', "MATH_EQ_RESISTIVITY"),
        (r'r_?(?:eq|total|s)\s*=\s*r_?1\s*\+\s*r_?2', "MATH_EQ_REQ_SERIES"),
        (r'1\s*/\s*r_?(?:eq|total|p)', "MATH_EQ_REQ_PARALLEL"),
        (r'v\s*=\s*w\s*/\s*q', "MATH_EQ_V_W_Q"),
        (r'i\s*=\s*q\s*/\s*t', "MATH_EQ_I_Q_T"),
    ]

    FORMULA_CONCEPT_MAP = {
        "MATH_EQ_V_IR": "EC_05",
        "MATH_EQ_I_V_R": "EC_05",
        "MATH_EQ_REQ_SERIES": "EC_06",
        "MATH_EQ_REQ_PARALLEL": "EC_07",
        "MATH_EQ_P_VI": "EC_08",
        "MATH_EQ_P_I2R": "EC_08",
        "MATH_EQ_P_V2R": "EC_08",
        "MATH_EQ_JOULE_HEATING": "EC_09",
        "MATH_EQ_RESISTIVITY": "EC_04",
        "MATH_EQ_V_W_Q": "EC_03",
        "MATH_EQ_I_Q_T": "EC_02"
    }

    HINT_PATTERNS = [
        r'\b(hint|help|stuck|lost|clue|guide me|don\'t know what to do|what should i do)\b',
        r'\b(give me a hint|can you help|i need help|what next)\b'
    ]

    CONFUSION_PATTERNS = [
        r'\b(confused|confusing|don\'t understand|do not understand|doesn\'t make sense|why does it|how is that possible)\b',
        r'\b(i don\'t get it|what does that mean|unclear|makes no sense)\b'
    ]

    SELF_ASSESSMENT_PATTERNS = [
        r'\b(i understand|i know this|i am good at|i\'m (?:really|very)?\s*good at|easy for me|super easy|already have 100%|i already know|already mastered)\b'
    ]

    CLOSURE_PATTERNS = [
        r'\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b'
    ]

    VERIFICATION_PATTERNS = [
        r'\b(did i calculate|did i get|did i do this right|check this|is it|is the answer|correct\?|right\?|is my calculation)\b',
        r'\b(=|\b(?:is|equals)\b)\s*\d+\.?\d*\s*(?:v|a|w|ohm|volts|amps|amperes|watts)?\??'
    ]

    INQUIRY_PATTERNS = [
        r'^(what|why|how|where|when|who|is|can|could|do|does|tell me about|explain)\b',
        r'\?'
    ]

    SIMULATION_PATTERNS = [
        r'\b(if i change|what if i increase|add a resistor|disconnect|turn switch|short circuit|simulate|simulation|connect(?:ed)?\s+a\s+(?:wire|battery|resistor|bulb)|toggle|reading on (?:ammeter|voltmeter)|measure)\b'
    ]

    EXPLANATION_PATTERNS = [
        r'\b(because|therefore|since|meaning|as a result|causes|electrons move|potential pushes|current flows because)\b',
        r'\b(in series|in parallel|proportional to|inversely proportional|when resistance increases)\b'
    ]

    OFF_TOPIC_PATTERNS = [
        r'^(hi|hello|hey|greetings|good\s*(?:morning|afternoon|evening)|how are you|who are you|what is your name)\b',
        r'\b(weather|joke|football|cricket|movie|music|sing|dance)\b'
    ]

    def classify(self, text: str, fallback_concept_id: Optional[str] = None) -> IntentResult:
        clean = text.lower().strip()
        matched_keywords = []

        # 1. Detect concepts via keywords
        detected_concept = fallback_concept_id
        for cid, kws in self.CONCEPT_KEYWORDS.items():
            for kw in kws:
                if kw in clean:
                    matched_keywords.append(kw)
                    if not detected_concept or detected_concept == fallback_concept_id:
                        detected_concept = cid

        # 2. Detect formulas
        detected_formulas = []
        for pat, token in self.FORMULA_PATTERNS:
            if re.search(pat, clean):
                detected_formulas.append(token)

        # High-specificity override: if a formula was matched, map to that formula's concept
        if detected_formulas and detected_formulas[0] in self.FORMULA_CONCEPT_MAP:
            detected_concept = self.FORMULA_CONCEPT_MAP[detected_formulas[0]]

        # 3. Pattern evaluation
        # Priority 1: Explicit hint requests
        for pat in self.HINT_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.HINT_REQUEST,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 2: Confusion signals
        for pat in self.CONFUSION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.CONFUSION_SIGNAL,
                    confidence=0.88,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 3: Conversational closure / gratitude
        for pat in self.CLOSURE_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.OFF_TOPIC,
                    confidence=0.95,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 4: Off-topic / greetings (e.g. "Hello! How are you today?")
        for pat in self.OFF_TOPIC_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.OFF_TOPIC,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 5: Simulation actions (e.g. "What if I change the battery to 12V and connect a switch?")
        for pat in self.SIMULATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.SIMULATION_ACTION,
                    confidence=0.82,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 6: Unearned self-assessment claims (without causal explanation or formulas)
        is_causal_explanation = any(re.search(p, clean) for p in self.EXPLANATION_PATTERNS)
        for pat in self.SELF_ASSESSMENT_PATTERNS:
            if re.search(pat, clean) and not is_causal_explanation and len(detected_formulas) == 0:
                return IntentResult(
                    intent=IntentType.SELF_ASSESSMENT_CLAIM,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 7: Numerical / step verification
        for pat in self.VERIFICATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.STEP_VERIFICATION,
                    confidence=0.85,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 8: Conceptual explanations (causal reasoning or formulas)
        for pat in self.EXPLANATION_PATTERNS:
            if re.search(pat, clean) or ("=" in clean and len(detected_formulas) > 0):
                return IntentResult(
                    intent=IntentType.CONCEPTUAL_EXPLANATION,
                    confidence=0.86,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Priority 9: Conceptual inquiries / questions
        for pat in self.INQUIRY_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.QUESTION_INQUIRY,
                    confidence=0.88,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Default fallback: if any physics concept was detected, differentiate question vs statement
        if detected_concept or matched_keywords or detected_formulas:
            if clean.startswith(("what", "why", "how", "where", "when", "can", "is", "does", "do", "could")) or "?" in clean:
                return IntentResult(
                    intent=IntentType.QUESTION_INQUIRY,
                    confidence=0.82,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )
            return IntentResult(
                intent=IntentType.CONCEPTUAL_EXPLANATION,
                confidence=0.70,
                detected_concept_id=detected_concept,
                detected_formulas=detected_formulas,
                detected_keywords=matched_keywords,
                raw_text=text
            )

        return IntentResult(
            intent=IntentType.OFF_TOPIC,
            confidence=0.60,
            detected_concept_id=detected_concept,
            detected_formulas=detected_formulas,
            detected_keywords=matched_keywords,
            raw_text=text
        )
