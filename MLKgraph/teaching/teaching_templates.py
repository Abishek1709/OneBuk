# Defines structured response templates for different pedagogical strategies

RETEACH_TEMPLATE = [
    "analogy",
    "core",
    "clarification",
    "comparison",
    "reinforcement"
]

TARGETED_EXPLANATION_TEMPLATE = [
    "core",
    "clarification"
]

CONCEPT_COMPARISON_TEMPLATE = [
    "comparison",
    "clarification"
]

GIVE_HINT_TEMPLATE = [
    "question"
]

# Advanced Cognitive Strategies

CONCEPT_REINFORCEMENT_LOOP_TEMPLATE = [
    "core",
    "clarification",
    "question"
]

CONTRASTIVE_LEARNING_MODE_TEMPLATE = [
    "comparison",
    "comparison", # Force side-by-side repeatedly or deeper
    "clarification"
]

PROGRESSIVE_HINT_CHAIN_TEMPLATE = [
    "question" # We'll manage chaining in question_generator
]

ERROR_DRIVEN_MICRO_LESSON_TEMPLATE = [
    "core",
    "analogy",
    "reinforcement"
]

def get_template(action: str) -> list:
    """Returns the ordered list of components required for a pedagogical action."""
    if action == "RETEACH_DEEPLY":
        return RETEACH_TEMPLATE
    elif action == "TARGETED_EXPLANATION":
        return TARGETED_EXPLANATION_TEMPLATE
    elif action == "CONCEPT_COMPARISON":
        return CONCEPT_COMPARISON_TEMPLATE
    elif action == "GIVE_HINT":
        return GIVE_HINT_TEMPLATE
    elif action == "CONCEPT_REINFORCEMENT_LOOP":
        return CONCEPT_REINFORCEMENT_LOOP_TEMPLATE
    elif action == "CONTRASTIVE_LEARNING_MODE":
        return CONTRASTIVE_LEARNING_MODE_TEMPLATE
    elif action == "PROGRESSIVE_HINT_CHAIN":
        return PROGRESSIVE_HINT_CHAIN_TEMPLATE
    elif action == "ERROR_DRIVEN_MICRO_LESSON":
        return ERROR_DRIVEN_MICRO_LESSON_TEMPLATE
    return []
