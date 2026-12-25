"""
OneBuk / IAECLS — Validated Turn Contract & Structured Cognitive Output Representation
====================================================================================
Formalizes the turn-by-turn contract between the conversational tutor, teaching planner,
adaptive output engine, and student evidence tracking.

Enforces:
1. 14 Explicit Intent Categories.
2. 14 Cognitive Output Patterns.
3. Typed, ordered Response Blocks.
4. Activity execution truthfulness.
5. Strict topic & source grounding.
"""

from enum import Enum
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone
import uuid
import re
from pydantic import BaseModel, Field


class IntentCategory(str, Enum):
    """The 14 authoritative student intent categories."""
    GREETING_CLOSURE = "GREETING_CLOSURE"               # Greetings, thanks, closure
    CHAPTER_ROADMAP = "CHAPTER_ROADMAP"                 # What to learn, overview, topics in chapter
    DIRECT_TEACHING = "DIRECT_TEACHING"                 # "Teach me", "Explain how it works"
    FACTUAL_INQUIRY = "FACTUAL_INQUIRY"                 # Simple definitions, formulas, terms
    CONTEXTUAL_FOLLOWUP = "CONTEXTUAL_FOLLOWUP"         # "Why?", "How?", "Show me", "Explain again"
    EXPLANATION_DEPTH = "EXPLANATION_DEPTH"             # Simpler or deeper explanation request
    EXAMPLE_ANALOGY = "EXAMPLE_ANALOGY"                 # Request for physical analogy or real-world example
    ANSWER_SUBMISSION = "ANSWER_SUBMISSION"             # Response to a check question or exercise
    UNCERTAINTY_CONFUSION = "UNCERTAINTY_CONFUSION"     # "I don't know", "I'm lost", confusion signals
    PRACTICE_ASSESSMENT = "PRACTICE_ASSESSMENT"         # "Quiz me", practice problem, challenge
    ACTIVITY_REQUEST = "ACTIVITY_REQUEST"               # Simulation lab, experiment, interactive workbench
    MASTERY_REVIEW = "MASTERY_REVIEW"                   # "What have I mastered?", progress inspection
    TOPIC_SWITCH = "TOPIC_SWITCH"                       # Switching book, chapter, or topic
    UNSUPPORTED_AMBIGUOUS = "UNSUPPORTED_AMBIGUOUS"     # Out of scope, unsupported capability, or ambiguous query


class OutputPattern(str, Enum):
    """The 14 composable educational presentation patterns."""
    DIRECT_ANSWER = "DIRECT_ANSWER"                     # Direct concise answer + short explanation
    CONCEPT_REVEAL = "CONCEPT_REVEAL"                   # Goal, central idea, plain text, mental model, check
    STEPWISE_BUILD = "STEPWISE_BUILD"                   # Numbered sequential steps, causal rationale, conclusion
    WORKED_EXAMPLE = "WORKED_EXAMPLE"                   # Problem, principle, step reasoning, intermediate, answer
    COMPARE_CONNECT = "COMPARE_CONNECT"                 # Compared concepts, similarities, differences, decision rule
    VISUAL_MODEL = "VISUAL_MODEL"                       # Spatial, physical, or simulation model preview
    GUIDED_DISCOVERY = "GUIDED_DISCOVERY"               # Observation, reasoning challenge, targeted feedback
    RETRIEVAL_PRACTICE = "RETRIEVAL_PRACTICE"           # Targeted challenge question, response prompt, feedback
    MISCONCEPTION_REPAIR = "MISCONCEPTION_REPAIR"       # Acknowledge partial truth, identify fallacy, contrast
    KNOWLEDGE_MAP = "KNOWLEDGE_MAP"                     # Central concept, prerequisites, dependents, milestones
    LEARNING_ROADMAP = "LEARNING_ROADMAP"               # Sequential units, purpose, status, next step
    MASTERY_REVIEW = "MASTERY_REVIEW"                   # Topics encountered vs assessed vs mastered, gaps
    REFLECTION_TRANSFER = "REFLECTION_TRANSFER"         # Higher-order transfer challenge, novel context
    ACTIVITY_LAUNCH = "ACTIVITY_LAUNCH"                 # Verified activity name, readiness, launch action


class ResponseBlockType(str, Enum):
    HEADER = "HEADER"
    CENTRAL_IDEA = "CENTRAL_IDEA"
    PLAIN_EXPLANATION = "PLAIN_EXPLANATION"
    STEP = "STEP"
    WORKED_EXAMPLE = "WORKED_EXAMPLE"
    COMPARISON_TABLE = "COMPARISON_TABLE"
    MENTAL_MODEL_ANALOGY = "MENTAL_MODEL_ANALOGY"
    VISUAL_MODEL = "VISUAL_MODEL"
    MISCONCEPTION_CONTRAST = "MISCONCEPTION_CONTRAST"
    ROADMAP_LIST = "ROADMAP_LIST"
    MASTERY_METRICS = "MASTERY_METRICS"
    ACTIVITY_CARD = "ACTIVITY_CARD"
    CHECK_QUESTION = "CHECK_QUESTION"
    CITATIONS = "CITATIONS"
    NEXT_ACTION = "NEXT_ACTION"


class ResponseBlock(BaseModel):
    block_id: str = Field(default_factory=lambda: f"blk_{uuid.uuid4().hex[:8]}")
    block_type: ResponseBlockType
    title: Optional[str] = None
    content: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ActivityReference(BaseModel):
    module_id: str
    facility: str
    title: str
    description: str = ""
    route: str
    status: str = "READY"  # READY, BUILDING, UNAVAILABLE
    rationale: str = ""
    supported_alternatives: List[str] = Field(default_factory=list)


class CheckQuestion(BaseModel):
    question_id: str
    prompt: str
    question_type: str = "conceptual"  # conceptual, numerical, multiple_choice
    options: List[Dict[str, Any]] = Field(default_factory=list)
    hint: Optional[str] = None


class TurnContract(BaseModel):
    turn_id: str = Field(default_factory=lambda: f"turn_{uuid.uuid4().hex[:12]}")
    session_id: str
    student_id: int = 1
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Active Context references
    book_id: str
    topic_id: str
    concept_id: str
    subject: str = "Science"
    topic_label: str = ""

    # Interpreted Intent & Strategy
    intent: IntentCategory
    teaching_objective: str = "Mastery of foundational concept"
    strategy: str = "FOUNDATIONAL_EXPLANATION"
    scaffolding_level: str = "MODERATE"  # LOW, MODERATE, HIGH

    # Output Presentation
    output_pattern: OutputPattern
    response_blocks: List[ResponseBlock] = Field(default_factory=list)

    # Educational Interactivity
    check_question: Optional[CheckQuestion] = None
    activity_reference: Optional[ActivityReference] = None
    proposed_next_action: Optional[str] = None

    # Evidence & Validation Bounds
    retrieved_evidence: List[Dict[str, Any]] = Field(default_factory=list)
    can_record_evidence: bool = True
    validation_warnings: List[str] = Field(default_factory=list)

    def to_frontend_dict(self) -> Dict[str, Any]:
        """Serializes the turn contract cleanly for frontend consumption."""
        return {
            "turn_id": self.turn_id,
            "session_id": self.session_id,
            "book_id": self.book_id,
            "topic_id": self.topic_id,
            "concept_id": self.concept_id,
            "subject": self.subject,
            "topic_label": self.topic_label,
            "intent": self.intent.value,
            "teaching_objective": self.teaching_objective,
            "strategy": self.strategy,
            "scaffolding_level": self.scaffolding_level,
            "output_pattern": self.output_pattern.value,
            "response_blocks": [b.model_dump() for b in self.response_blocks],
            "check_question": self.check_question.model_dump() if self.check_question else None,
            "activity_reference": self.activity_reference.model_dump() if self.activity_reference else None,
            "proposed_next_action": self.proposed_next_action,
            "retrieved_evidence": self.retrieved_evidence,
            "can_record_evidence": self.can_record_evidence,
            "validation_warnings": self.validation_warnings
        }


class TurnContractValidator:
    """Validates turn contracts prior to client rendering and evidence writes."""

    @staticmethod
    def validate(contract: TurnContract, activity_registry: Optional[Any] = None) -> TurnContract:
        warnings = []

        # 1. Validate activity truthfulness
        if contract.activity_reference:
            act_ref = contract.activity_reference
            if act_ref.status == "READY" and activity_registry:
                try:
                    exists = activity_registry.find_ready_activity(
                        contract.topic_id,
                        contract.concept_id,
                        act_ref.facility.upper()
                    )
                    builtins = ["circuit_lab", "ray_optics", "particle_kinetics", "geometry_sandbox", "lorentz_field"]
                    if not exists and act_ref.facility not in builtins:
                        if act_ref.status != "UNAVAILABLE":
                            act_ref.status = "UNAVAILABLE"
                            warnings.append(f"Activity '{act_ref.title}' is not pre-compiled and marked UNAVAILABLE.")
                        if not act_ref.supported_alternatives:
                            act_ref.supported_alternatives = ["Socratic Dialogue", "Guided Worked Example"]
                except Exception as e:
                    warnings.append(f"Could not verify activity status: {e}")

        # 2. Check response blocks presence
        if not contract.response_blocks:
            warnings.append("TurnContract has no response blocks; defaulted to fallback explanation.")
            contract.response_blocks.append(
                ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    content="Let's continue exploring this concept."
                )
            )

        # 3. Grounding validation: No hallucinated cross-domain references
        c_str = str(contract.concept_id).upper()
        if not c_str.startswith("EC") and "circuit" not in contract.topic_id.lower():
            # Ensure no stray circuit lab blocks leaked into Matter or Math
            filtered_blocks = []
            for b in contract.response_blocks:
                if b.block_type == ResponseBlockType.ACTIVITY_CARD and "circuit" in str(b.content).lower():
                    warnings.append("Filtered out cross-domain circuit activity block.")
                else:
                    filtered_blocks.append(b)
            contract.response_blocks = filtered_blocks

        contract.validation_warnings = warnings
        return contract


class TurnContractBuilder:
    """Constructs, structures, and validates a complete TurnContract from conversational output."""

    @staticmethod
    def _is_echo(text: str, user_msg: str) -> bool:
        if not text or not user_msg:
            return False
        t = re.sub(r"[^\w\s]", "", text.strip().lower())
        u = re.sub(r"[^\w\s]", "", user_msg.strip().lower())
        if not u:
            return False
        if t == u or t.startswith(u) or u.startswith(t):
            return True
        u_words = set(u.split())
        t_words = set(t.split())
        if len(u_words) <= 5 and u_words.issubset(t_words) and len(t_words) <= len(u_words) + 2:
            return True
        return False

    @staticmethod
    def _extract_question(text: str, user_message: str = "") -> Tuple[str, Optional[str]]:
        """Separates trailing check question from explanation text."""
        lines = [line.strip() for line in text.strip().split("\n") if line.strip()]
        if not lines:
            return text, None
        
        last_line = lines[-1]
        if user_message and TurnContractBuilder._is_echo(last_line, user_message):
            return text, None

        # Check if the last line or paragraph is a question
        if last_line.endswith("?") or re.search(r"^(what|why|how|can you|which|explain|predict)\b", last_line, re.IGNORECASE):
            body_text = "\n\n".join(lines[:-1]) if len(lines) > 1 else ""
            return body_text, last_line
        
        # Look for explicit Question markers
        q_match = re.search(r"(?:\n\n|\n)(?:Check Question|Question|Quick Check|Challenge):\s*(.+)$", text, re.DOTALL | re.IGNORECASE)
        if q_match:
            body_text = text[:q_match.start()].strip()
            q_text = q_match.group(1).strip()
            return body_text, q_text

        return text, None

    @staticmethod
    def _extract_steps(text: str) -> List[Tuple[str, str]]:
        """Extracts sequential numbered steps from text."""
        steps = []
        # Pattern like "1. Step title: content" or "Step 1: content" or "**1.** content"
        step_pattern = re.compile(r"(?:^|\n)(?:(?:\*\*)?(?:Step\s*)?(\d+)[:.)]\s*(?:\*\*)?)\s*(.*?)(?=(?:\n(?:\*\*)?(?:Step\s*)?\d+[:.)])|$)", re.DOTALL | re.IGNORECASE)
        matches = list(step_pattern.finditer(text))
        if matches and len(matches) >= 2:
            for m in matches:
                step_num = m.group(1)
                step_content = m.group(2).strip()
                lines = step_content.split("\n", 1)
                title = lines[0].replace("**", "").strip() if lines else f"Step {step_num}"
                content = lines[1].strip() if len(lines) > 1 else step_content
                steps.append((f"Step {step_num}: {title}" if title and not title.lower().startswith("step") else f"Step {step_num}", content or title))
            return steps

        # Bullet list fallback
        bullet_pattern = re.compile(r"(?:^|\n)[-*•]\s+(.+?)(?=(?:\n[-*•]|\n\n|$))", re.DOTALL)
        b_matches = list(bullet_pattern.finditer(text))
        if b_matches and len(b_matches) >= 2:
            for idx, m in enumerate(b_matches, 1):
                b_text = m.group(1).strip()
                steps.append((f"Point {idx}", b_text))
            return steps

        return []

    @staticmethod
    def build(
        session_id: str,
        student_id: int,
        book_id: str,
        topic_id: str,
        concept_id: str,
        subject: str,
        topic_label: str,
        intent: IntentCategory,
        output_pattern: OutputPattern,
        teaching_objective: str,
        strategy: str,
        scaffolding_level: str,
        coach_response_text: str,
        citations: Optional[List[Dict[str, Any]]] = None,
        cross_system_action: Optional[Dict[str, Any]] = None,
        mental_model_anchor: Optional[str] = None,
        check_question: Optional[CheckQuestion] = None,
        activity_registry: Optional[Any] = None,
        mastery_score: float = 0.0,
        user_message: str = "",
        concept_definition: str = "",
        recently_used_analogies: Optional[List[str]] = None,
        roadmap_items: Optional[List[Dict[str, Any]]] = None
    ) -> TurnContract:
        """Decomposes coach response into authoritative cognitive blocks adhering to output_pattern."""
        citations = citations or []

        # 1. Strip trailing citation markers from body text
        clean_text = re.sub(r"\n+📖\s*Reference:.*$", "", coach_response_text, flags=re.DOTALL).strip()
        body_text, extracted_q = TurnContractBuilder._extract_question(clean_text, user_message=user_message)
        
        # Determine CheckQuestion
        resolved_check_q = check_question
        if not resolved_check_q and extracted_q and not TurnContractBuilder._is_echo(extracted_q, user_message):
            resolved_check_q = CheckQuestion(
                question_id=f"chk_{uuid.uuid4().hex[:8]}",
                prompt=extracted_q,
                question_type="conceptual"
            )
        elif not resolved_check_q and ("CHECK" in strategy or intent == IntentCategory.CONTEXTUAL_FOLLOWUP):
            resolved_check_q = CheckQuestion(
                question_id=f"chk_{uuid.uuid4().hex[:8]}",
                prompt=f"Can you explain in your own words: what is the fundamental principle of {concept_id} ({topic_label})?",
                question_type="conceptual"
            )

        # 2. Activity Resolution & Verification
        activity_ref = None
        if cross_system_action and cross_system_action.get("action_type") in ["SUGGEST_ACTIVITY", "LAUNCH_ACTIVITY"]:
            payload = cross_system_action.get("payload", {})
            fac = payload.get("facility", "").lower()
            act_title = payload.get("title", f"{topic_label} Workbench")
            route = payload.get("route", f"/lab/{fac}" if fac else "/activities")

            status = "READY"
            alternatives = []
            rationale = "Interactive simulation available for this concept."

            # Check built-in facilities
            builtins = ["circuit_lab", "ray_optics", "particle_kinetics", "geometry_sandbox", "lorentz_field"]
            if fac not in builtins:
                # Check persistent registry
                if activity_registry:
                    found = activity_registry.find_ready_activity(topic_id, concept_id)
                    if found:
                        status = "READY"
                        act_title = found.title
                    else:
                        status = "UNAVAILABLE"
                        rationale = f"A dedicated interactive activity for '{topic_label}' is not yet pre-compiled."
                        alternatives = ["Socratic Dialogue", "Guided Worked Example", "Physical Thought Experiment"]
                else:
                    status = "UNAVAILABLE"
                    alternatives = ["Socratic Dialogue", "Guided Worked Example"]

            activity_ref = ActivityReference(
                module_id=payload.get("module_id", f"act_{uuid.uuid4().hex[:6]}"),
                facility=fac or "sim_lab",
                title=act_title,
                description=payload.get("description", f"Interactive exploration for {topic_label}"),
                route=route,
                status=status,
                rationale=rationale,
                supported_alternatives=alternatives
            )
        elif output_pattern == OutputPattern.ACTIVITY_LAUNCH:
            # Check if domain has a matching ready facility
            fac = "circuit_lab" if "circuit" in topic_id.lower() or str(concept_id).startswith("EC") else \
                  ("particle_kinetics" if "matter" in topic_id.lower() or str(concept_id).startswith("MATT") else \
                  ("ray_optics" if "optics" in topic_id.lower() or str(concept_id).startswith("OPT") else \
                  ("geometry_sandbox" if "quad" in topic_id.lower() or str(concept_id).startswith("QUAD") else "activity_lab")))
            
            builtins = ["circuit_lab", "ray_optics", "particle_kinetics", "geometry_sandbox", "lorentz_field"]
            is_ready = fac in builtins
            activity_ref = ActivityReference(
                module_id=f"act_{uuid.uuid4().hex[:6]}",
                facility=fac,
                title=f"{topic_label} Interactive Workbench",
                description=f"Direct interactive experiment for {topic_label}.",
                route=f"/lab/{fac}" if is_ready else "/activities",
                status="READY" if is_ready else "UNAVAILABLE",
                rationale="Built-in interactive simulation ready." if is_ready else "Simulation not compiled for this specific domain.",
                supported_alternatives=["Conceptual Socratic Discussion", "Thought Experiment"] if not is_ready else []
            )

        # 3. Build Response Blocks according to OutputPattern
        blocks: List[ResponseBlock] = []

        paragraphs = [p.strip() for p in (body_text or clean_text).split("\n\n") if p.strip()]

        if output_pattern == OutputPattern.DIRECT_ANSWER:
            clean_paragraphs = [p for p in paragraphs if not TurnContractBuilder._is_echo(p, user_message)]
            first_p = clean_paragraphs[0] if clean_paragraphs else (clean_text if not TurnContractBuilder._is_echo(clean_text, user_message) else "Understood.")
            rest = "\n\n".join(clean_paragraphs[1:]) if len(clean_paragraphs) > 1 else ""
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Direct Answer",
                content=first_p
            ))
            if rest:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Explanation",
                    content=rest
                ))

        elif output_pattern == OutputPattern.CONCEPT_REVEAL:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title=f"{topic_label or 'Concept'}: {concept_id}",
                content=f"Focus: {teaching_objective}"
            ))
            clean_paragraphs = [p for p in paragraphs if not TurnContractBuilder._is_echo(p, user_message)]
            
            # Grounded Core Principle from authentic textbook definition
            core_principle = concept_definition.strip() if concept_definition else ""
            if not core_principle and clean_paragraphs:
                cand = clean_paragraphs[0]
                if len(cand) > 30 and not cand.endswith("?") and not TurnContractBuilder._is_echo(cand, user_message):
                    core_principle = cand
                    clean_paragraphs = clean_paragraphs[1:]

            if core_principle and not TurnContractBuilder._is_echo(core_principle, user_message):
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.CENTRAL_IDEA,
                    title="Core Principle",
                    content=core_principle
                ))

            explanation_text = "\n\n".join(clean_paragraphs) if clean_paragraphs else ""
            if explanation_text:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Detailed Explanation",
                    content=explanation_text
                ))

            used_analogies = recently_used_analogies or []
            if mental_model_anchor and mental_model_anchor not in used_analogies and mental_model_anchor not in explanation_text:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.MENTAL_MODEL_ANALOGY,
                    title="Physical Analogy & Mental Model",
                    content=mental_model_anchor
                ))

        elif output_pattern == OutputPattern.STEPWISE_BUILD:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Step-by-Step Breakdown",
                content=f"Deconstructing {topic_label} systematically."
            ))
            steps = TurnContractBuilder._extract_steps(clean_text)
            if steps:
                for st_title, st_content in steps:
                    blocks.append(ResponseBlock(
                        block_type=ResponseBlockType.STEP,
                        title=st_title,
                        content=st_content
                    ))
            else:
                for idx, p in enumerate(paragraphs, 1):
                    blocks.append(ResponseBlock(
                        block_type=ResponseBlockType.STEP,
                        title=f"Step {idx}",
                        content=p
                    ))

        elif output_pattern == OutputPattern.WORKED_EXAMPLE:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Worked Example",
                content="Problem formulation and systematic solution."
            ))
            problem_text = paragraphs[0] if paragraphs else "Exemplar Problem"
            solution_text = "\n\n".join(paragraphs[1:]) if len(paragraphs) > 1 else clean_text
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.WORKED_EXAMPLE,
                title="Problem & Given Data",
                content=problem_text
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Solution Steps & Reasoning",
                content=solution_text
            ))

        elif output_pattern == OutputPattern.COMPARE_CONNECT:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Compare & Connect",
                content=f"Comparing core dimensions in {topic_label}."
            ))
            # Check for Markdown table
            if "|" in clean_text:
                table_lines = [l for l in clean_text.split("\n") if "|" in l]
                non_table = [l for l in clean_text.split("\n") if "|" not in l and l.strip()]
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.COMPARISON_TABLE,
                    title="Comparison Matrix",
                    content="\n".join(table_lines)
                ))
                if non_table:
                    blocks.append(ResponseBlock(
                        block_type=ResponseBlockType.PLAIN_EXPLANATION,
                        title="Decision Rule",
                        content="\n".join(non_table)
                    ))
            else:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.COMPARISON_TABLE,
                    title="Key Comparisons",
                    content=clean_text
                ))

        elif output_pattern == OutputPattern.VISUAL_MODEL:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Visual & Physical Model",
                content=f"Mental model representation for {topic_label}."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.VISUAL_MODEL,
                title="Spatial / Structural Representation",
                content=paragraphs[0] if paragraphs else clean_text
            ))
            if len(paragraphs) > 1:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Physical Insight",
                    content="\n\n".join(paragraphs[1:])
                ))

        elif output_pattern == OutputPattern.GUIDED_DISCOVERY:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Guided Discovery",
                content="Examine the scenario and draw your conclusion."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Physical Observation",
                content=paragraphs[0] if paragraphs else clean_text
            ))
            if len(paragraphs) > 1:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Reasoning Clue",
                    content="\n\n".join(paragraphs[1:])
                ))

        elif output_pattern == OutputPattern.RETRIEVAL_PRACTICE:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Retrieval Practice Challenge",
                content="Active recall to reinforce memory stability."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Challenge Context",
                content=paragraphs[0] if paragraphs else clean_text
            ))
            if len(paragraphs) > 1:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Guiding Hint",
                    content="\n\n".join(paragraphs[1:])
                ))

        elif output_pattern == OutputPattern.MISCONCEPTION_REPAIR:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Conceptual Clarification & Misconception Repair",
                content=f"Addressing intuitive confusion in {topic_label}."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.MISCONCEPTION_CONTRAST,
                title="Common Intuitive Misconception vs Physical Reality",
                content=paragraphs[0] if paragraphs else clean_text
            ))
            if len(paragraphs) > 1:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.PLAIN_EXPLANATION,
                    title="Accurate Physical Principle",
                    content="\n\n".join(paragraphs[1:])
                ))

        elif output_pattern == OutputPattern.KNOWLEDGE_MAP:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Knowledge Dependency Map",
                content="Structural relationship between concepts."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.ROADMAP_LIST,
                title="Curriculum Graph",
                content=clean_text
            ))

        elif output_pattern == OutputPattern.LEARNING_ROADMAP:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Chapter Learning Roadmap",
                content=f"Timeline and learning milestones for {topic_label}."
            ))
            if roadmap_items:
                roadmap_lines = []
                for idx, item in enumerate(roadmap_items, 1):
                    cid = item.get("concept_id", f"UNIT_{idx}")
                    lbl = item.get("label", f"Unit {idx}")
                    dfn = item.get("definition", "")
                    short_dfn = f": {dfn[:110]}..." if dfn else ""
                    roadmap_lines.append(f"{idx}. 📌 **{lbl}** (`{cid}`){short_dfn}")
                roadmap_content = "\n\n".join(roadmap_lines)
            else:
                roadmap_content = clean_text

            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.ROADMAP_LIST,
                title="Sequential Units & Progress",
                content=roadmap_content
            ))

        elif output_pattern == OutputPattern.MASTERY_REVIEW:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Cognitive Mastery & Evidence Review",
                content="Evaluation of demonstrated learning vs curriculum coverage."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.MASTERY_METRICS,
                title="Current Mastery State",
                content=clean_text,
                metadata={"mastery_score": mastery_score}
            ))

        elif output_pattern == OutputPattern.REFLECTION_TRANSFER:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Transfer & Real-World Application",
                content="Connecting principle to novel, unfamiliar contexts."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Real-World Application Scenario",
                content=clean_text
            ))

        elif output_pattern == OutputPattern.ACTIVITY_LAUNCH:
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.HEADER,
                title="Interactive Activity Launch",
                content=f"Engage directly with the {topic_label} workbench."
            ))
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                title="Activity Overview",
                content=clean_text
            ))
            if activity_ref:
                blocks.append(ResponseBlock(
                    block_type=ResponseBlockType.ACTIVITY_CARD,
                    title=activity_ref.title,
                    content=activity_ref.description,
                    metadata=activity_ref.model_dump()
                ))

        else:
            # General fallback
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.PLAIN_EXPLANATION,
                content=clean_text
            ))

        # Append Activity Card if not already added
        if activity_ref and not any(b.block_type == ResponseBlockType.ACTIVITY_CARD for b in blocks):
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.ACTIVITY_CARD,
                title=activity_ref.title,
                content=activity_ref.description,
                metadata=activity_ref.model_dump()
            ))

        # Append Check Question block if resolved
        if resolved_check_q and not any(b.block_type == ResponseBlockType.CHECK_QUESTION for b in blocks):
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.CHECK_QUESTION,
                title="Check Your Understanding",
                content=resolved_check_q.prompt,
                metadata={"question_id": resolved_check_q.question_id, "type": resolved_check_q.question_type}
            ))

        # Append Citations block if citations present
        if citations:
            cite_str = "\n".join([f"- **{c.get('source_title', 'Curriculum Text')}** ({c.get('book_id', '')} §{c.get('section', '')}): {c.get('excerpt', '')[:120]}..." if isinstance(c, dict) else str(c) for c in citations])
            blocks.append(ResponseBlock(
                block_type=ResponseBlockType.CITATIONS,
                title="Curriculum References & Sources",
                content=cite_str,
                metadata={"citations": citations}
            ))

        # Construct final TurnContract
        contract = TurnContract(
            session_id=session_id,
            student_id=student_id,
            book_id=str(book_id),
            topic_id=str(topic_id),
            concept_id=str(concept_id),
            subject=subject or "Science",
            topic_label=topic_label or str(topic_id),
            intent=intent,
            teaching_objective=teaching_objective,
            strategy=strategy,
            scaffolding_level=scaffolding_level,
            output_pattern=output_pattern,
            response_blocks=blocks,
            check_question=resolved_check_q,
            activity_reference=activity_ref,
            proposed_next_action="Continue exploration" if not resolved_check_q else "Answer the check question",
            retrieved_evidence=citations,
            can_record_evidence=True
        )

        # Validate contract
        return TurnContractValidator.validate(contract, activity_registry=activity_registry)

