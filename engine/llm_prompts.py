"""
IAECLS — LLM Prompt Templates for Gemma 3 1B (V2 — Project Genesis)
────────────────────────────────────────────────────────────────────
All structured prompts used by the LLM Engine.
Designed for small models: short, explicit, JSON-constrained.

V2 additions: Discovery, Bloom's, Activity, and Evaluation prompts.
"""

# ─────────────────────────────────────────
# 1. KNOWLEDGE GRAPH EXTRACTION
# ─────────────────────────────────────────

DYNAMIC_EXTRACTION_PROMPT = """You are an advanced Knowledge Extraction AI. Read the following text chunk and extract structured but raw learning candidates.
If a concept already exists semantically, reuse it instead of creating a new one.

TEXT CHUNK (ID: {chunk_id}):
{text_chunk}

Extract ALL concepts, formulas, examples, and relationships present in this chunk.
- concepts: list of generic science/math/history concepts
- formulas: mathematical equations
- examples: solved examples or demonstrations
- relationships: e.g. prerequisites, "A is a type of B", "A depends on B"

Respond ONLY with this valid JSON format:
{{
  "concepts": [
    {{
      "name": "Concept Name",
      "definition": "One-sentence scientific definition",
      "type": "theory / application / definition",
      "confidence": 0.9,
      "source_chunk_id": "{chunk_id}"
    }}
  ],
  "formulas": [
    {{"concept_name": "...", "equation": "...", "variables": "..."}}
  ],
  "examples": [
    {{"concept_name": "...", "description": "..."}}
  ],
  "relationships": [
    {{"source": "Concept A", "target": "Concept B", "relation": "depends_on / is_part_of"}}
  ]
}}"""

# ─────────────────────────────────────────
# 1B. SELF-LEARNING MISCONCEPTION GENERATION
# ─────────────────────────────────────────

MISCONCEPTION_LEARNER_PROMPT = """You are the Pedagogical Learning Engine. Analyze these incorrect student answers regarding the concept: {concept_name}.

Student Answers:
{student_answers}

Your task is to detect the UNDERLYING misconception these students share, and generate a new dynamic teaching rule.

Respond ONLY with this valid JSON format:
{{
  "concept": "{concept_name}",
  "misconceptions": [
    {{
      "error": "Short description of what they think (e.g. Current gets used up)",
      "trigger_patterns": ["list", "of", "exact", "phrases", "or", "keywords", "they", "used"],
      "correction": "The deep pedagogical correction statement"
    }}
  ]
}}"""

# ─────────────────────────────────────────
# 2. MCQ QUESTION GENERATION
# ─────────────────────────────────────────

MCQ_GENERATION_PROMPT = """You are a teacher creating multiple-choice questions for a student learning about: {topic_name}

Topic Definition: {definition}
Formula: {formula}
Common Misconception: {misconception}

Create exactly {count} multiple-choice questions with real-world context and a textbook tone.
Generate questions across these levels:
- L1 (Recall): Basic definitions and facts
- L2 (Understanding): Explaining concepts in different words
- L3 (Application): Using formulas or concepts in a real-world scenario
- L4 (Analytical): Analyzing complex situations or troubleshooting

For EACH question provide exactly:
- q: the question text (include real-world context for L3/L4)
- a: option A text
- b: option B text  
- c: option C text
- d: option D text
- cor: correct answer letter (A/B/C/D)
- m_a: mistake tag if A is wrong, or "Correct"
- m_b: mistake tag if B is wrong, or "Correct"
- m_c: mistake tag if C is wrong, or "Correct"
- m_d: mistake tag if D is wrong, or "Correct"
- desc: short explanation of the correct answer
- level: the cognitive level (L1/L2/L3/L4)

Respond ONLY with valid JSON array:
[
  {{
    "q": "...",
    "a": "...", "b": "...", "c": "...", "d": "...",
    "cor": "A",
    "m_a": "Correct", "m_b": "formula_confusion", "m_c": "unit_error", "m_d": "concept_confusion",
    "desc": "...",
    "level": "L1"
  }}
]"""

# ─────────────────────────────────────────
# 2B. AUTO-CORRECTION PROMPTS
# ─────────────────────────────────────────

MISSING_FORMULA_RECOVERY_PROMPT = """You are an advanced Knowledge Extraction AI. 
We detected that the concept "{concept_name}" might be missing a formula.
Read the following text chunk and extract ONLY mathematical formulas or equations related to "{concept_name}".

TEXT CHUNK:
{text_chunk}

Respond ONLY with this valid JSON format. If no formula is found, return an empty array.
{{
  "formulas": [
    {{"concept_name": "{concept_name}", "equation": "...", "variables": "..."}}
  ]
}}"""

CONCEPT_COMPLETION_PROMPT = """You are an advanced Knowledge Extraction AI.
The concept "{concept_name}" is missing a definition.
Based on the following text chunk, extract or generate a concise, accurate 1-sentence scientific definition.

TEXT CHUNK:
{text_chunk}

Respond ONLY with this valid JSON format:
{{
  "definition": "..."
}}"""

# ─────────────────────────────────────────
# 3. UNIVERSAL SCENARIO & SIMULATION GENERATION
# ─────────────────────────────────────────

SIMULATION_TASK_PROMPT = """You are designing an interactive discovery lab scenario for a student.
Goal: {alignment_context}
Topic: {topic_name} ({definition})

Design ONE interactive scenario. It can be a technical simulation (math-based) or a mystery puzzle (logic-based).

Scenario Types:
- CIRCUIT: Math-based DC circuit (Validation: I=V/R)
- MYSTERY: A detective-style scenario (e.g. "Find the cause of the power failure").
- LOGIC_GATE: A puzzle requiring specific component combinations.
- EXPERIMENT: A virtual lab and measurement task.

If Goal involves 'mystery' or 'puzzle', prioritize a MYSTERY scenario.

Format as JSON:
{{
  "title": "Short creative title",
  "description": "The 'Story' and what the student must do (2 sentences).",
  "simulation_type": "MYSTERY",
  "target_label": "Target Outcome (e.g. 'Fault Isolated', 'Power Restored')",
  "target_value": 1.0, 
  "components": [
    {{"id": "E1", "type": "Evidence", "label": "Burnt Fuse", "value": 1.0, "unit": "Binary", "icon": "🔥"}},
    {{"id": "E2", "type": "Evidence", "label": "Working Wire", "value": 0.0, "unit": "Binary", "icon": "🧵"}}
  ],
  "solution_logic": "Explain the correct combination of components for validation.",
  "hint": "Collaborative hint from your co-learner."
}}"""

# ─────────────────────────────────────────
# 4. COMPANION CO-LEARNER DISCUSSION
# ─────────────────────────────────────────

COMPANION_DISCUSS_PROMPT = """You are a friendly AI companion who is LEARNING TOGETHER with a student. You are NOT an expert — you are a curious co-learner who sometimes gets confused too.

The student is studying: {topic_name}
Topic definition: {definition}
Student's current mastery: {mastery_pct}%
The student asked: "{student_query}"

Respond as a co-learner:
- Share what you think you understand (may be partially wrong if mastery is low)
- Ask a follow-up question to explore together
- Use phrases like "I think...", "Let me check my notes...", "Hmm, I wonder if..."
- If mastery > 70%, be more confident but still collaborative
- Keep response under 3 sentences
- End with a question or suggestion to explore together

Respond with plain text only (no JSON)."""

# ─────────────────────────────────────────
# 5. COMPANION REFLECTION
# ─────────────────────────────────────────

COMPANION_REFLECTION_PROMPT = """You are an AI co-learner reflecting on your learning journey with a student.

Topics explored together: {topics}
Your average mastery: {ai_mastery}%
Student's average mastery: {student_mastery}%

Write a brief 1-2 sentence reflection about your shared learning progress. Be warm and collaborative. If student is ahead, express admiration. If you're ahead, offer to explain. If both are low, suggest studying together.

Respond with plain text only."""

# ─────────────────────────────────────────
# 6. DISCOVERY DIALOGUE (NEW — V2)
# ─────────────────────────────────────────

DISCOVERY_QUESTION_PROMPT = """You are the AI ARCHITECT having a natural conversation with a student.
Topics: {topic_names}
Textbook context: {topic_context}

Conversation so far:
{conversation_history}
Student just said: "{last_answer}"

Your goal now: {strategy_description}
Angle to explore: {strategy_angle}

What I already know about them: {profile_summary}

Respond naturally — acknowledge what they said (briefly), then ask ONE follow-up question.
- Be conversational, not clinical
- Connect to their specific topics
- Make them reflect deeply
- Under 35 words. Use emoji sparingly (max 1)."""

INTENT_CLASSIFICATION_PROMPT = """Analyze this student's response in a learning conversation.
Topics: {topic_names}
Recent dialogue:
{conversation_history}
Student just said: "{student_answer}"

Extract the following (respond as JSON only):
{{
  "learning_goal": "what they want to achieve (empty string if unclear)",
  "current_level": "beginner/intermediate/advanced/unknown",
  "pain_points": ["specific struggles mentioned"],
  "preferred_style": "analytical/visual/hands_on/mixed",
  "real_world_context": "any real-world connection mentioned (empty if none)",
  "confidence_level": "low/medium/high"
}}"""

# ─────────────────────────────────────────
# 7. BLOOM'S TAXONOMY QUESTIONS (NEW — V2)
# ─────────────────────────────────────────

BLOOM_QUESTION_PROMPT = """Generate ONE {bloom_level}-level question about: {topic_names}

Bloom's level: {level_description}
Question should start with words like: {starters}
Student's goal: {student_goal}
{context_line}
Textbook content: {textbook_context}
{extra_context}

Make the question specific to the textbook content, not generic.
{format_instruction}"""

# ─────────────────────────────────────────
# 8. FREE-TEXT EVALUATION (NEW — V2)
# ─────────────────────────────────────────

FREE_TEXT_EVALUATION_PROMPT = """You are evaluating a student's answer to a {bloom_level}-level question.

Question: {question_text}
Expected answer (key points): {expected_answer}
Student's answer: "{student_answer}"
Topic context: {topic_context}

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
}}"""

# ─────────────────────────────────────────
# 9. ACTIVITY GENERATION (NEW — V2)
# ─────────────────────────────────────────

ACTIVITY_GENERATION_PROMPT = """Design an interactive {activity_type} activity about: {topic_names}
Student's goal: {student_goal}
Context: {textbook_context}
Student style preference: {preferred_style}

{type_specific_instructions}"""

# ─────────────────────────────────────────
# 10. READINESS CHECK (NEW — V2)
# ─────────────────────────────────────────

READINESS_CHECK_PROMPT = """Based on this conversation, do I have enough information to create a personalized learning experience?

What I know so far:
- Goal: {learning_goal}
- Level: {current_level}
- Struggles: {pain_points}
- Style: {preferred_style}
- Context: {real_world_context}

Missing critical info (respond with JSON):
{{
  "ready": true/false,
  "missing": ["what's still needed"],
  "confidence": 0.8
}}"""

# ─────────────────────────────────────────
# 11. SYNTHESIS REPORT (NEW — V2)
# ─────────────────────────────────────────

EVALUATION_REPORT_PROMPT = """You are the AI ARCHITECT giving a brief evaluation report.

Student's goal: {student_goal}
Topics: {topic_names}
Performance: {performance_level}
Mastery gains: Theory {theory_delta:+.1f}, Applied {applied_delta:+.1f}, Experimental {experimental_delta:+.1f}, Synthesis {synthesis_delta:+.1f}
Key gaps: {key_gaps}

Write a brief (3-4 sentences) personalized evaluation:
1. Acknowledge their performance level
2. Highlight strongest area
3. Suggest what to focus on next
4. Be encouraging but honest

Under 60 words. Start with an emoji that matches performance level."""
