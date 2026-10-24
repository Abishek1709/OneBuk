from pathlib import Path

file_path = Path("backend/core/conversational_intelligence.py")
content = file_path.read_text(encoding="utf-8")

enum_addition = """    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"
    OFF_TOPIC = "OFF_TOPIC"
    NEXT = "NEXT"
    EXPLAIN_CONCEPT = "EXPLAIN_CONCEPT"
    SIMPLER_EXPLANATION = "SIMPLER_EXPLANATION"
    GIVE_EXAMPLE = "GIVE_EXAMPLE"
    EXPLAIN_ACTIVITY = "EXPLAIN_ACTIVITY"
    SOLVE_PROBLEM = "SOLVE_PROBLEM"
    ANSWER_QUESTION = "ANSWER_QUESTION"
    QUIZ = "QUIZ"
    REPEAT = "REPEAT"
    SKIP = "SKIP"
    CLARIFY = "CLARIFY"
    AFFIRMATION_OKAY = "AFFIRMATION_OKAY" """

# Normalize CRLF in target searches
old_enum = '    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"\n    OFF_TOPIC = "OFF_TOPIC"'
if old_enum not in content and old_enum.replace('\n', '\r\n') in content:
    old_enum = old_enum.replace('\n', '\r\n')
    enum_addition = enum_addition.replace('\n', '\r\n')

content = content.replace(old_enum, enum_addition)

new_intent_branches = """        elif re.search(r"^(next|continue|move on|go forward|advance|what'?s next|proceed|next concept|next topic|next page)$", lower.strip()) or re.search(r"\\b(go to next|next step|next part)\\b", lower):
            goal = ConversationalGoal.NEXT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "next"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"^(ok|okay|k|got it|understood|i see|alright|fine|yes|yep|yeah|makes sense|cool)$", lower.strip()):
            goal = ConversationalGoal.AFFIRMATION_OKAY
            intent = IntentType.CONFUSION_SIGNAL
            question_type = "affirmation"
            requires_retrieval = False
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION

        elif re.search(r"\\b(explain again|repeat|say that again|once more|one more time|tell me again|repeat that|teach again)\\b", lower):
            goal = ConversationalGoal.REPEAT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "repeat"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\\b(skip this|skip to next|move past this|jump ahead|skip)\\b", lower):
            goal = ConversationalGoal.SKIP
            intent = IntentType.QUESTION_INQUIRY
            question_type = "skip"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\\b(explain (an?|the) activity|activity \\d+\\.\\d+|textbook activity|activity from (the )?book|show (me )?an? activity|what activity)\\b", lower):
            goal = ConversationalGoal.EXPLAIN_ACTIVITY
            intent = IntentType.QUESTION_INQUIRY
            question_type = "activity"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\\b(solve (question|q|exercise|problem)\\s*\\d*|how to solve|answer question\\s*\\d*|question \\d+|exercise \\d+)\\b", lower):
            goal = ConversationalGoal.SOLVE_PROBLEM
            intent = IntentType.QUESTION_INQUIRY
            question_type = "problem"
            response_mode = RepresentationMode.NUMERICAL_CALCULATION
            response_mode_v2 = ResponseMode.DIRECT_ANSWER

        elif re.search(r"\\b(simpler|simple words|explain simply|too complex|make it easier|in simple terms|plain english|eli5)\\b", lower):
            goal = ConversationalGoal.SIMPLER_EXPLANATION
            intent = IntentType.CONFUSION_SIGNAL
            question_type = "simpler"
            response_mode = RepresentationMode.PHYSICAL_ANALOGY
            response_mode_v2 = ResponseMode.SIMPLE_EXPLANATION

        elif re.search(r"\\b(example|give (me )?an example|show an example|real world example|everyday example)\\b", lower):
            goal = ConversationalGoal.GIVE_EXAMPLE
            intent = IntentType.QUESTION_INQUIRY
            question_type = "example"
            response_mode = RepresentationMode.CONCRETE_EXAMPLE
            response_mode_v2 = ResponseMode.EXAMPLE

        else:"""

target_else = "        else:\n            goal = ConversationalGoal.CAUSAL_EXPLANATION"
if target_else not in content and target_else.replace('\n', '\r\n') in content:
    target_else = target_else.replace('\n', '\r\n')
    new_intent_branches = new_intent_branches.replace('\n', '\r\n')

replacement_else = new_intent_branches + ("\r\n            goal = ConversationalGoal.CAUSAL_EXPLANATION" if "\r\n" in target_else else "\n            goal = ConversationalGoal.CAUSAL_EXPLANATION")
content = content.replace(target_else, replacement_else)

file_path.write_text(content, encoding="utf-8")
print("conversational_intelligence.py updated successfully!")
