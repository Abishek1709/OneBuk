# ONEBUK / IAECLS — Evidence Engine & Schema Specification (Phase 0.5)
**Document Version:** 1.0.0  
**Status:** Canonical Evidence Contract  
**Target Hardware:** Raspberry Pi 4 Model B (8GB RAM)  

---

## 1. The Evidence-First Philosophy

In OneBuk, **all learning deductions are backed by explicit, immutable Evidence records**.
No agent can update a student's cognitive model without emitting an Evidence artifact that links the updated metric directly to a raw observation.

---

## 2. Canonical Evidence Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "LearningEvidence",
  "type": "object",
  "required": [
    "evidence_id",
    "interaction_id",
    "student_id",
    "concept_id",
    "source",
    "signal_type",
    "observation",
    "strength",
    "confidence",
    "timestamp"
  ],
  "properties": {
    "evidence_id": {
      "type": "string",
      "description": "Unique UUID for this evidence record"
    },
    "interaction_id": {
      "type": "string",
      "description": "Foreign key pointing to the raw learner interaction"
    },
    "student_id": {
      "type": "integer",
      "description": "ID of the student"
    },
    "session_id": {
      "type": "string",
      "description": "Active learning session ID"
    },
    "concept_id": {
      "type": "string",
      "description": "Knowledge Graph concept node ID (e.g., 'EC_05')"
    },
    "micro_skill_id": {
      "type": "string",
      "description": "Granular micro-skill (e.g., 'resistance_relation')"
    },
    "source": {
      "type": "string",
      "enum": [
        "mcq_assessment",
        "socratic_dialogue",
        "simulation_action",
        "hardware_gpio_event",
        "diagnostic_probe"
      ]
    },
    "signal_type": {
      "type": "string",
      "enum": [
        "CONCEPTUAL_SUCCESS",
        "CALCULATION_SLIP",
        "SYSTEMATIC_MISCONCEPTION",
        "ROTE_RECALL_CONFIRMED",
        "GUESS_SUSPECTED",
        "HINT_ASSISTED_SUCCESS",
        "PREREQUISITE_FAILURE",
        "SIMULATION_TARGET_REACHED",
        "SIMULATION_SHORT_CIRCUIT",
        "SIMULATION_INCOMPLETE",
        "HARDWARE_CONTINUITY_VERIFIED"
      ]
    },
    "observation": {
      "type": "string",
      "description": "Human-readable summary of what the student did"
    },
    "strength": {
      "type": "number",
      "minimum": 0.0,
      "maximum": 1.0,
      "description": "Magnitude of the learning signal (+1.0 strong positive, 0.0 neutral, negative impact handled by signal_type)"
    },
    "confidence": {
      "type": "number",
      "minimum": 0.0,
      "maximum": 1.0,
      "description": "Certainty of the inference based on noise and task constraints"
    },
    "metadata": {
      "type": "object",
      "description": "Arbitrary diagnostic payload (latency, component values, options)"
    },
    "timestamp": {
      "type": "string",
      "format": "date-time"
    }
  }
}
```

---

## 3. Evidence Confidence Scoring Rubric

The Evidence Engine computes `confidence` $\in [0.0, 1.0]$ using deterministic rubrics:

| Interaction Source | Observed Behavior | Computed Confidence | Rationale |
|---|---|---|---|
| **MCQ Question** | Correct answer, response time $< 3$ seconds | **0.35** | High probability of guessing or rote memorization; weak evidence. |
| **MCQ Question** | Correct answer, response time $10\text{s} - 35\text{s}$, zero hints | **0.85** | Deliberate, unassisted problem-solving; strong positive evidence. |
| **MCQ Question** | Correct answer after 2 hints | **0.50** | Scaffolding was required; discounted evidence. |
| **MCQ Question** | Wrong answer, matches regex for known misconception | **0.88** | Strong positive match against diagnostic rule catalog. |
| **Simulation Lab** | Successfully configures series-parallel circuit to match target current within $5\%$ tolerance | **0.95** | Empirical verification; guessing a multi-component circuit is near-impossible. |
| **Simulation Lab** | Connects battery to direct wire with 0 resistance | **0.99** | Direct physical short-circuit; undeniable conceptual omission of resistance. |
| **Socratic Dialogue**| Free-text explanation matches causal keywords | **0.75** | LLM-assisted linguistic match; slightly discounted for natural language noise. |
| **Hardware GPIO** | Physical wire creates circuit continuity on pins 17–27 | **0.95** | Physical sensor verification; high empirical fidelity. |

---

## 4. Evidence Persistence & Traceability

1. Every Evidence record is inserted into the `learning_evidence` table in `DATABASE/onebuk.db`.
2. When the Student Brain updates $P(L_t)$ or a micro-skill, it records the `evidence_id` in `student_state_history`.
3. An auditor, teacher, or student viewing the Knowledge Inspector can click any mastery bar and trace it back to the exact list of Evidence items that produced it.
