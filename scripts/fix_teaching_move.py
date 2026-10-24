path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\backend\core\governor.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '''        # Determine Authoritative Teaching Move
        teaching_move = "TARGETED_QUESTION"
        if interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW:
            teaching_move = "ROADMAP_OVERVIEW"
        elif interp.goal == ConversationalGoal.SIMULATION_REQUEST or (interp.cross_system_action and interp.cross_system_action.get("action_type") == "SUGGEST_ACTIVITY"):
            teaching_move = "SUGGEST_ACTIVITY"
        elif interp.goal == ConversationalGoal.ACTIVITY_DECLINED:
            teaching_move = "ACTIVITY_DECLINED"
        elif interp.goal == ConversationalGoal.UNSUPPORTED_CAPABILITY_REQUEST:
            teaching_move = "UNSUPPORTED_CAPABILITY"
        elif interp.goal == ConversationalGoal.STUDENT_UNCERTAIN:
            teaching_move = "FOUNDATIONAL_EXPLANATION"
        elif interp.goal == ConversationalGoal.CAUSAL_EXPLANATION:
            teaching_move = "CAUSAL_MECHANISM"
        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND]:
            teaching_move = "DIRECT_ANSWER"
        elif "MISCONCEPTION" in evidence.signal_type:
            teaching_move = "MISCONCEPTION_CORRECTION"
        elif interp.goal == ConversationalGoal.ANALOGY_REQUEST:
            teaching_move = "ANALOGY"
        elif interp.goal == ConversationalGoal.PRACTICE_REQUEST:
            teaching_move = "GUIDED_PRACTICE"
        elif interp.goal == ConversationalGoal.CLOSURE_OR_THANKS:
            teaching_move = "INDEPENDENT_CHOICE"'''

replacement = '''        # Determine Authoritative Teaching Move
        teaching_move = "TARGETED_QUESTION"
        if interp.goal in [ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.STUDENT_UNCERTAIN]:
            teaching_move = "FOUNDATIONAL_EXPLANATION"
        elif interp.goal in [ConversationalGoal.CURRICULUM_OVERVIEW, ConversationalGoal.SYLLABUS_ALIGNMENT]:
            teaching_move = "ROADMAP_OVERVIEW"
        elif interp.goal == ConversationalGoal.SIMULATION_REQUEST or (interp.cross_system_action and interp.cross_system_action.get("action_type") == "SUGGEST_ACTIVITY"):
            teaching_move = "SUGGEST_ACTIVITY"
        elif interp.goal == ConversationalGoal.ACTIVITY_DECLINED:
            teaching_move = "ACTIVITY_DECLINED"
        elif interp.goal == ConversationalGoal.UNSUPPORTED_CAPABILITY_REQUEST:
            teaching_move = "UNSUPPORTED_CAPABILITY"
        elif interp.goal in [ConversationalGoal.CAUSAL_EXPLANATION, ConversationalGoal.DERIVATION_REQUEST]:
            teaching_move = "CAUSAL_MECHANISM"
        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND]:
            teaching_move = "DIRECT_ANSWER"
        elif "MISCONCEPTION" in getattr(evidence, "signal_type", ""):
            teaching_move = "MISCONCEPTION_CORRECTION"
        elif interp.goal in [ConversationalGoal.ANALOGY_REQUEST, ConversationalGoal.CONCRETE_EXAMPLE]:
            teaching_move = "ANALOGY"
        elif interp.goal in [ConversationalGoal.PRACTICE_REQUEST, ConversationalGoal.QUIZ_REQUEST]:
            teaching_move = "GUIDED_PRACTICE"
        elif interp.goal == ConversationalGoal.CLOSURE_OR_THANKS:
            teaching_move = "INDEPENDENT_CHOICE"'''

target_lf = target.replace('\r\n', '\n')
replacement_lf = replacement.replace('\r\n', '\n')
content_lf = content.replace('\r\n', '\n')

assert target_lf in content_lf, "Target not found in governor.py"
content_lf = content_lf.replace(target_lf, replacement_lf, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content_lf)

print("SUCCESS: governor.py teaching_move ladder updated")
