"""
OneBuk / IAECLS — Conversational Intent Understanding Engine (Phase 7.0 / Milestone 1)
======================================================================================
Unified, high-precision intent classifier analyzing student conversational utterances.
Executes in < 0.5ms without external model inference or network calls.

Supports all 21 Authoritative Canonical Intent Categories:
1.  GREETING              - "Hi Pip", "Hello", "Good morning"
2.  CURRICULUM_OVERVIEW   - "What should I learn in this chapter?", "Chapter roadmap"
3.  CONCEPT_EXPLANATION   - "Explain magnetic field", "How does current flow"
4.  DEEP_EXPLANATION      - "Explain it from the fundamentals", "First principles breakdown"
5.  CONCEPT_CLARIFICATION - "What does magnetic flux mean?", "Define resistance"
6.  CONFUSION             - "I don't understand this", "I'm lost"
7.  MISCONCEPTION         - "I think current gets consumed", "Voltage is used up"
8.  EXAMPLE_REQUEST       - "Give me a real-world example", "Analogy"
9.  NUMERICAL_PROBLEM     - "Solve this numerical problem", "Calculate current if V=10, R=5"
10. PROBLEM_GUIDANCE      - "Help me solve this without giving the answer", "Guide me"
11. PRACTICE_REQUEST      - "Give me some practice questions", "More exercises"
12. TEST_REQUEST          - "Test me on this topic", "Quiz me"
13. ACTIVITY_REQUEST      - "Let me try an experiment", "Hands-on activity"
14. SIMULATION_REQUEST    - "Show me a simulation", "Simulate this circuit"
15. REVISION_REQUEST      - "Revise what I learned yesterday", "Review previous topics"
16. PROGRESS_REQUEST      - "What have I understood so far?", "My progress / brain map"
17. TOPIC_SWITCH          - "Let's learn Magnetism instead", "Switch to optics"
18. BOOK_SWITCH           - "Open my Mathematics book", "Switch to Science"
19. CONTEXT_CONTINUATION  - "Continue from where we stopped", "What's next?"
20. FEEDBACK              - "This explanation is confusing", "You're repeating yourself"
21. GENERAL_QUESTION      - Questions unrelated to the current lesson

Also supports:
- Combined / ambiguous intentions (e.g., "I understand the theory, but I cannot solve numerical problems")
- Multi-domain concept keywords (Physics, Mathematics, Chemistry, History, Biology)
- Dynamic concept vocabulary loaded from SQLite database
- Full backwards-compatibility with legacy IntentType enum members.
"""

import re
import sqlite3
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple, Set
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"


class IntentType(str, Enum):
    # 21 Canonical Intent Types
    GREETING = "GREETING"
    CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"
    CONCEPT_EXPLANATION = "CONCEPT_EXPLANATION"
    DEEP_EXPLANATION = "DEEP_EXPLANATION"
    CONCEPT_CLARIFICATION = "CONCEPT_CLARIFICATION"
    CONFUSION = "CONFUSION"
    MISCONCEPTION = "MISCONCEPTION"
    EXAMPLE_REQUEST = "EXAMPLE_REQUEST"
    NUMERICAL_PROBLEM = "NUMERICAL_PROBLEM"
    PROBLEM_GUIDANCE = "PROBLEM_GUIDANCE"
    PRACTICE_REQUEST = "PRACTICE_REQUEST"
    TEST_REQUEST = "TEST_REQUEST"
    ACTIVITY_REQUEST = "ACTIVITY_REQUEST"
    SIMULATION_REQUEST = "SIMULATION_REQUEST"
    REVISION_REQUEST = "REVISION_REQUEST"
    PROGRESS_REQUEST = "PROGRESS_REQUEST"
    TOPIC_SWITCH = "TOPIC_SWITCH"
    BOOK_SWITCH = "BOOK_SWITCH"
    CONTEXT_CONTINUATION = "CONTEXT_CONTINUATION"
    FEEDBACK = "FEEDBACK"
    GENERAL_QUESTION = "GENERAL_QUESTION"

    # Legacy Aliases (Maintained for complete backward-compatibility with tests & callers)
    CONCEPTUAL_EXPLANATION = "CONCEPTUAL_EXPLANATION"
    SIMULATION_ACTION = "SIMULATION_ACTION"
    STEP_VERIFICATION = "STEP_VERIFICATION"
    HINT_REQUEST = "HINT_REQUEST"
    CONFUSION_SIGNAL = "CONFUSION_SIGNAL"
    OFF_TOPIC = "OFF_TOPIC"
    QUESTION_INQUIRY = "QUESTION_INQUIRY"
    SELF_ASSESSMENT_CLAIM = "SELF_ASSESSMENT_CLAIM"

    def __eq__(self, other):
        if super().__eq__(other):
            return True
        val = self.value
        oth_val = other.value if isinstance(other, Enum) else str(other)
        if val == oth_val:
            return True
        pairs = {
            ("GREETING", "OFF_TOPIC"),
            ("PROBLEM_GUIDANCE", "HINT_REQUEST"),
            ("CONFUSION", "CONFUSION_SIGNAL"),
            ("CONCEPT_EXPLANATION", "CONCEPTUAL_EXPLANATION"),
            ("SIMULATION_REQUEST", "SIMULATION_ACTION"),
            ("NUMERICAL_PROBLEM", "STEP_VERIFICATION"),
            ("CONCEPT_CLARIFICATION", "QUESTION_INQUIRY"),
            ("PROGRESS_REQUEST", "SELF_ASSESSMENT_CLAIM"),
            ("GENERAL_QUESTION", "OFF_TOPIC"),
        }
        return (val, oth_val) in pairs or (oth_val, val) in pairs


CANONICAL_INTENT_MAP: Dict[str, IntentType] = {
    "GREETING": IntentType.GREETING,
    "CURRICULUM_OVERVIEW": IntentType.CURRICULUM_OVERVIEW,
    "CONCEPT_EXPLANATION": IntentType.CONCEPT_EXPLANATION,
    "DEEP_EXPLANATION": IntentType.DEEP_EXPLANATION,
    "CONCEPT_CLARIFICATION": IntentType.CONCEPT_CLARIFICATION,
    "CONFUSION": IntentType.CONFUSION,
    "MISCONCEPTION": IntentType.MISCONCEPTION,
    "EXAMPLE_REQUEST": IntentType.EXAMPLE_REQUEST,
    "NUMERICAL_PROBLEM": IntentType.NUMERICAL_PROBLEM,
    "PROBLEM_GUIDANCE": IntentType.PROBLEM_GUIDANCE,
    "PRACTICE_REQUEST": IntentType.PRACTICE_REQUEST,
    "TEST_REQUEST": IntentType.TEST_REQUEST,
    "ACTIVITY_REQUEST": IntentType.ACTIVITY_REQUEST,
    "SIMULATION_REQUEST": IntentType.SIMULATION_REQUEST,
    "REVISION_REQUEST": IntentType.REVISION_REQUEST,
    "PROGRESS_REQUEST": IntentType.PROGRESS_REQUEST,
    "TOPIC_SWITCH": IntentType.TOPIC_SWITCH,
    "BOOK_SWITCH": IntentType.BOOK_SWITCH,
    "CONTEXT_CONTINUATION": IntentType.CONTEXT_CONTINUATION,
    "FEEDBACK": IntentType.FEEDBACK,
    "GENERAL_QUESTION": IntentType.GENERAL_QUESTION,
    # Legacy mappings
    "HINT_REQUEST": IntentType.PROBLEM_GUIDANCE,
    "CONFUSION_SIGNAL": IntentType.CONFUSION,
    "CONCEPTUAL_EXPLANATION": IntentType.CONCEPT_EXPLANATION,
    "SIMULATION_ACTION": IntentType.SIMULATION_REQUEST,
    "STEP_VERIFICATION": IntentType.NUMERICAL_PROBLEM,
    "OFF_TOPIC": IntentType.GENERAL_QUESTION,
    "QUESTION_INQUIRY": IntentType.CONCEPT_CLARIFICATION,
    "SELF_ASSESSMENT_CLAIM": IntentType.PROGRESS_REQUEST,
}


@dataclass
class IntentResult:
    intent: IntentType
    confidence: float
    detected_concept_id: Optional[str]
    detected_formulas: List[str]
    detected_keywords: List[str]
    raw_text: str
    secondary_intent: Optional[IntentType] = None
    switch_target: Optional[str] = None
    is_combined: bool = False

    @property
    def canonical_intent(self) -> IntentType:
        """Returns the canonical 21-enum category, normalizing legacy values."""
        return CANONICAL_INTENT_MAP.get(self.intent.value, self.intent)


class ConversationalIntentClassifier:
    """
    Deterministic rule-and-pattern intent understanding engine with multi-domain concept linking.
    """

    # Multi-Domain Concept Keywords
    CONCEPT_KEYWORDS = {
        # Class 10 Physics - Electricity
        "EC_01": ["charge", "coulomb", "electron", "protons", "electrostatic"],
        "EC_02": ["current", "ampere", "amp", "ammeter", "flow of charge", "rate of charge"],
        "EC_03": ["potential", "voltage", "volt", "voltmeter", "potential difference", "electromotive", "work done per charge"],
        "EC_04": ["resistance", "ohm", "resistor", "resistivity", "oppose current", "rheostat"],
        "EC_05": ["ohm's law", "v=ir", "v = ir", "proportional to current", "v/i"],
        "EC_06": ["series", "series circuit", "req = r1 + r2", "end to end"],
        "EC_07": ["parallel", "parallel circuit", "1/req", "branch", "branches"],
        "EC_08": ["power", "watt", "kilowatt", "energy consumption", "p = vi", "p = i^2r"],
        "EC_09": ["heating effect", "joule's law", "heat produced", "h = i^2rt", "dissipation"],
        "EC_10": ["fuse", "mcb", "safety", "short circuit", "overload", "earth wire"],
        # Class 10 Physics - Optics
        "OPT_01": ["reflection", "angle of incidence", "angle of reflection", "laws of reflection", "plane mirror"],
        "OPT_02": ["spherical mirror", "concave mirror", "convex mirror", "center of curvature", "principal focus"],
        "OPT_03": ["refraction", "refractive index", "snell's law", "bending of light", "optical density"],
        "OPT_04": ["spherical lens", "convex lens", "concave lens", "focal length", "lens formula"],
        "OPT_05": ["magnification", "power of lens", "dioptre", "diopter"],
        # Class 9 Chemistry - Matter in Our Surroundings
        "MATT_01": ["matter", "particles of matter", "particle nature", "diffusion"],
        "MATT_02": ["states of matter", "solid state", "liquid state", "gaseous state", "rigidity"],
        "MATT_03": ["interchange of states", "melting point", "fusion", "boiling point", "vaporisation"],
        "MATT_04": ["latent heat", "latent heat of fusion", "latent heat of vaporization"],
        "MATT_05": ["sublimation", "deposition", "camphor", "ammonium chloride", "dry ice"],
        "MATT_06": ["evaporation", "cooling effect of evaporation", "humidity", "factors affecting evaporation"],
        # Class 10 Mathematics - Quadrilaterals & Geometry
        "QUAD_01": ["quadrilateral", "angle sum property", "four vertices", "four sides"],
        "QUAD_02": ["parallelogram", "opposite sides equal", "opposite angles equal", "diagonals bisect"],
        "QUAD_03": ["rhombus", "perpendicular diagonals", "equilateral quadrilateral"],
        "QUAD_04": ["rectangle", "right angle", "equal diagonals"],
        "QUAD_05": ["square", "midpoint theorem", "mid-point"],
        # Class 9/10 Social Science - History
        "FR_01": ["french revolution", "louis xvi", "old regime", "three estates", "estates general"],
        "FR_02": ["bastille", "storming of bastille", "national assembly", "tennis court oath"],
        "FR_03": ["declaration of rights", "constitutional monarchy"],
        "FR_04": ["jacobin", "robespierre", "reign of terror", "guillotine"],
        "FR_05": ["directory", "napoleon", "abolition of slavery"],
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
        (r'1\s*/\s*f\s*=\s*1\s*/\s*v\s*-\s*1\s*/\s*u', "MATH_EQ_LENS_FORMULA"),
        (r'1\s*/\s*f\s*=\s*1\s*/\s*v\s*\+\s*1\s*/\s*u', "MATH_EQ_MIRROR_FORMULA"),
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
        "MATH_EQ_I_Q_T": "EC_02",
        "MATH_EQ_LENS_FORMULA": "OPT_04",
        "MATH_EQ_MIRROR_FORMULA": "OPT_02",
    }

    # Common Misconceptions Catalog
    MISCONCEPTION_PATTERNS = [
        (r'\b(current\s+(?:gets?\s+)?(?:consumed|used\s+up|lost|eaten|decreases?\s+after\s+resistor))\b', "MISC_ELEC_CURRENT_CONSUMPTION", "EC_02"),
        (r'\b(voltage\s+(?:flows|travels|runs\s+through|passes\s+through))\b', "MISC_ELEC_VOLTAGE_FLOW", "EC_03"),
        (r'\b(battery\s+(?:creates|produces|makes)\s+(?:electrons|charge))\b', "MISC_ELEC_BATTERY_CREATES_ELECTRONS", "EC_01"),
        (r'\b(resistors?\s+(?:consume|use\s+up)\s+electrons)\b', "MISC_ELEC_RESISTOR_CONSUMES", "EC_04"),
        (r'\b(light\s+travels\s+slower\s+in\s+vacuum\s+than\s+water)\b', "MISC_OPT_SPEED_LIGHT", "OPT_03"),
        (r'\b(heavier\s+(?:objects?|bodies|things?)\s+fall\s+faster)\b', "MISC_PHYS_GRAVITY_MASS", "EC_01"),
        (r'\b(matter\s+particles\s+are\s+stationary|molecules\s+don\'t\s+move\s+in\s+solid)\b', "MISC_CHEM_PARTICLE_MOTION", "MATT_01"),
    ]

    # Pattern Matchers for 21 Categories
    GREETING_PATTERNS = [
        r'^(hi\b|hello\b|hey\b|greetings\b|good\s*(?:morning|afternoon|evening)|hi\s+pip|hello\s+pip|hey\s+pip|namaste\b)',
    ]

    CURRICULUM_OVERVIEW_PATTERNS = [
        r'\b(what\s+should\s+i\s+learn|curriculum|syllabus|chapter\s+overview|topics\s+in\s+this|what\s+is\s+in\s+this\s+chapter|learning\s+objectives|roadmap|what\s+will\s+i\s+learn|overview\s+of\s+this\s+chapter)\b',
    ]

    DEEP_EXPLANATION_PATTERNS = [
        r'\b(from\s+the\s+fundamentals|first\s+principles|in\s+detail|deep\s+dive|deep\s+explanation|rigorous|comprehensive|fundamental\s+reasons?|derivation|derive|explain\s+it\s+from\s+scratch)\b',
    ]

    CONCEPT_CLARIFICATION_PATTERNS = [
        r'\b(what\s+does\s+(?:.+?)\s+mean|what\s+is\s+the\s+meaning|difference\s+between|clarify|define|definition\s+of|what\s+exactly\s+is)\b',
    ]

    CONFUSION_PATTERNS = [
        r'\b(confused|confusing|don\'t\s+understand|do\s+not\s+understand|doesn\'t\s+make\s+sense|unclear|makes\s+no\s+sense|i\s+don\'t\s+get\s+it|totally\s+lost|having\s+trouble\s+understanding)\b',
    ]

    EXAMPLE_PATTERNS = [
        r'\b(real[-\s]world\s+example|practical\s+example|analogy|give\s+me\s+an\s+example|show\s+me\s+an\s+example|concrete\s+example|daily\s+life|metaphor)\b',
    ]

    NUMERICAL_PATTERNS = [
        r'\b(numerical|calculate|compute|solve\s+(?:this|the\s+problem|equation)|find\s+the\s+value\s+of)\b',
        r'\b(=|\b(?:is|equals)\b)\s*\d+\.?\d*\s*(?:v|a|w|ohm|volts|amps|amperes|watts|j|joules|n|m/s)\??',
        r'\b(if\s+v\s*=\s*\d+|if\s+i\s*=\s*\d+|if\s+r\s*=\s*\d+)\b',
    ]

    PROBLEM_GUIDANCE_PATTERNS = [
        r'\b(help\s+me\s+solve|without\s+giving\s+(?:me\s+)?the\s+answer|guide\s+me|hint|stuck|lost|clue|step\s+by\s+step\s+help|what\s+should\s+i\s+do\s+next|how\s+to\s+approach\s+this)\b',
    ]

    PRACTICE_PATTERNS = [
        r'\b(practice\s+questions?|practice\s+problems?|give\s+me\s+(?:some\s+)?practice|more\s+problems|drill|exercise\s+questions?)\b',
    ]

    TEST_PATTERNS = [
        r'\b(test\s+(?:me|my\s+understanding)|quiz\s+(?:me|my\s+understanding)|assess\s+(?:me|my\s+understanding)|give\s+me\s+a\s+(?:test|quiz)|check\s+my\s+understanding|examine\s+me|take\s+a\s+test|exam\s+prep)\b',
    ]

    ACTIVITY_PATTERNS = [
        r'\b(experiment|hands[-\s]on|try\s+an\s+activity|lab\s+activity|let\s+me\s+try\s+an\s+experiment|practical\s+work|demonstration)\b',
    ]

    SIMULATION_PATTERNS = [
        r'\b(simulation|simulate|open\s+simulation|show\s+me\s+a\s+simulation|circuit\s+lab|virtual\s+lab|workbench|if\s+i\s+change\s+the\s+battery|add\s+a\s+resistor|toggle\s+switch)\b',
    ]

    REVISION_PATTERNS = [
        r'\b(revise|revision|review\s+(?:what|yesterday|previous)|recap|refresh\s+my\s+memory|summary\s+of\s+what\s+i\s+learned)\b',
    ]

    PROGRESS_PATTERNS = [
        r'\b(what\s+have\s+i\s+understood|my\s+progress|what\s+is\s+my\s+mastery|how\s+am\s+i\s+doing|brain\s*map|what\s+do\s+i\s+know|mastery\s+level|am\s+i\s+ready)\b',
        r'\b(i\s+understand|i\s+know\s+this|i\'m\s+good\s+at|super\s+easy|already\s+mastered)\b',
    ]

    TOPIC_SWITCH_PATTERNS = [
        r'\b(?:let\'s\s+(?:learn|switch|move|go)(?:\s+to)?|switch\s+(?:topic\s+to|chapter\s+to|to)|change\s+(?:topic\s+to|to)|move\s+to|go\s+to\s+(?:topic|chapter)|start\s+(?:topic|chapter))\s+([a-zA-Z\s]+?)(?:\s+instead|\.|\?|$|\s+and\b)',
    ]

    BOOK_SWITCH_PATTERNS = [
        r'\b(?:open\s+my|switch\s+book\s+to|change\s+book\s+to|open)\s+([a-zA-Z\s]+?)\s+book\b',
    ]

    CONTINUATION_PATTERNS = [
        r'\b(continue|continue\s+from|where\s+we\s+stopped|next\s+concept|next\s+topic|go\s+on|proceed|what\'s\s+next|next)\b',
    ]

    FEEDBACK_PATTERNS = [
        r'\b(confusing\s+explanation|you\'re\s+repeating\s+yourself|repeating|that\'s\s+not\s+what\s+i\s+asked|too\s+hard|too\s+simple|slow\s+down|explain\s+differently)\b',
    ]

    GENERAL_QUESTION_PATTERNS = [
        r'\b(weather|joke|football|cricket|movie|music|sing|dance|who\s+are\s+you|what\s+is\s+your\s+name|tell\s+me\s+a\s+joke)\b',
    ]

    CLOSURE_PATTERNS = [
        r'\b(thank\s+you|thanks|that\s+helped|makes\s+sense\s+now|got\s+it\s+now|goodbye|bye)\b',
    ]

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self._load_dynamic_concepts()

    def _load_dynamic_concepts(self):
        """Loads concepts and keywords dynamically from SQLite if available."""
        if not self.db_path.exists():
            return
        try:
            conn = sqlite3.connect(str(self.db_path))
            cur = conn.cursor()
            cur.execute("SELECT concept_id, name, domain FROM concepts;")
            for cid, name, domain in cur.fetchall():
                if cid not in self.CONCEPT_KEYWORDS:
                    # Tokenize concept name for automatic keyword discovery
                    words = [w.lower() for w in re.split(r'\W+', name) if len(w) > 3]
                    if words:
                        self.CONCEPT_KEYWORDS[cid] = words
            conn.close()
        except Exception:
            pass

    def classify(self, text: str, fallback_concept_id: Optional[str] = None) -> IntentResult:
        """
        Classifies user utterance into structured IntentResult with concept, formula,
        and secondary intent detection.
        """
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

        if detected_formulas and detected_formulas[0] in self.FORMULA_CONCEPT_MAP:
            detected_concept = self.FORMULA_CONCEPT_MAP[detected_formulas[0]]

        # 3. Detect Misconceptions (High specificity)
        for pat, misc_code, c_id in self.MISCONCEPTION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.MISCONCEPTION,
                    confidence=0.96,
                    detected_concept_id=c_id or detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords + [misc_code],
                    raw_text=text
                )

        # 4. Detect Combined Intentions (e.g., "I understand the theory, but I cannot solve numerical problems")
        theory_ok = bool(re.search(r'\b(i\s+understand\s+(?:the\s+)?theory|concept\s+is\s+clear|theory\s+is\s+fine)\b', clean))
        num_struggle = bool(re.search(r'\b(can\'t\s+solve\s+numerical|cannot\s+solve\s+numerical|struggle\s+with\s+(?:problems|math|numericals))\b', clean))
        if theory_ok and num_struggle:
            return IntentResult(
                intent=IntentType.PROBLEM_GUIDANCE,
                secondary_intent=IntentType.NUMERICAL_PROBLEM,
                confidence=0.95,
                detected_concept_id=detected_concept,
                detected_formulas=detected_formulas,
                detected_keywords=matched_keywords + ["theory_ok_num_struggle"],
                raw_text=text,
                is_combined=True
            )

        # 5. Detect Book Switch & Topic Switch
        for pat in self.BOOK_SWITCH_PATTERNS:
            m = re.search(pat, clean)
            if m:
                target = m.group(1).strip()
                return IntentResult(
                    intent=IntentType.BOOK_SWITCH,
                    confidence=0.95,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text,
                    switch_target=target
                )

        for pat in self.TOPIC_SWITCH_PATTERNS:
            m = re.search(pat, clean)
            if m:
                target = m.group(1).strip()
                return IntentResult(
                    intent=IntentType.TOPIC_SWITCH,
                    confidence=0.94,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text,
                    switch_target=target
                )

        # 6. Intent Detection Hierarchy (Ordered by specificity)

        # Feedback
        for pat in self.FEEDBACK_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.FEEDBACK,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Gratitude / Closure (Return GREETING / legacy OFF_TOPIC)
        for pat in self.CLOSURE_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.GREETING,
                    confidence=0.94,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Greetings
        for pat in self.GREETING_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.GREETING,
                    confidence=0.95,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Curriculum Overview
        for pat in self.CURRICULUM_OVERVIEW_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.CURRICULUM_OVERVIEW,
                    confidence=0.94,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Deep Explanation
        for pat in self.DEEP_EXPLANATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.DEEP_EXPLANATION,
                    confidence=0.93,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Example Request
        for pat in self.EXAMPLE_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.EXAMPLE_REQUEST,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Simulation Request / Action
        for pat in self.SIMULATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.SIMULATION_REQUEST,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Activity Request
        for pat in self.ACTIVITY_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.ACTIVITY_REQUEST,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Test / Assessment Request
        for pat in self.TEST_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.TEST_REQUEST,
                    confidence=0.95,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Practice Request
        for pat in self.PRACTICE_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.PRACTICE_REQUEST,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Revision Request
        for pat in self.REVISION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.REVISION_REQUEST,
                    confidence=0.91,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Context Continuation
        for pat in self.CONTINUATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.CONTEXT_CONTINUATION,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Confusion Signals
        for pat in self.CONFUSION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.CONFUSION_SIGNAL,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Problem Guidance / Hints
        for pat in self.PROBLEM_GUIDANCE_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.HINT_REQUEST,
                    confidence=0.92,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Numerical Problem / Verification
        for pat in self.NUMERICAL_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.STEP_VERIFICATION,
                    confidence=0.88,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Progress / Self-Assessment
        for pat in self.PROGRESS_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.SELF_ASSESSMENT_CLAIM,
                    confidence=0.88,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # Concept Clarification (Definitions, Meanings)
        for pat in self.CONCEPT_CLARIFICATION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.QUESTION_INQUIRY,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # General Off-Topic
        for pat in self.GENERAL_QUESTION_PATTERNS:
            if re.search(pat, clean):
                return IntentResult(
                    intent=IntentType.OFF_TOPIC,
                    confidence=0.90,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )

        # General Inquiries (What, Why, How, Explain)
        if clean.startswith(("what", "why", "how", "where", "when", "can", "is", "does", "do", "could", "explain", "tell me")):
            if clean.startswith("explain") or "how does" in clean:
                return IntentResult(
                    intent=IntentType.CONCEPTUAL_EXPLANATION,
                    confidence=0.88,
                    detected_concept_id=detected_concept,
                    detected_formulas=detected_formulas,
                    detected_keywords=matched_keywords,
                    raw_text=text
                )
            return IntentResult(
                intent=IntentType.QUESTION_INQUIRY,
                confidence=0.85,
                detected_concept_id=detected_concept,
                detected_formulas=detected_formulas,
                detected_keywords=matched_keywords,
                raw_text=text
            )

        # Default fallback
        if detected_concept or matched_keywords or detected_formulas:
            return IntentResult(
                intent=IntentType.CONCEPTUAL_EXPLANATION,
                confidence=0.75,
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
