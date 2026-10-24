from pathlib import Path

gov_path = Path("backend/core/governor.py")
content = gov_path.read_text(encoding="utf-8")

crlf = "\r\n" in content
nl = "\r\n" if crlf else "\n"

# 1. Add concept progression on NEXT
target_target_concept = f"""        if not target_concept:{nl}            target_concept = "EC_01" if (not topic_id or "circuit" in str(topic_id).lower() or "electric" in str(topic_id).lower()) else "CONCEPT_01"{nl}        understanding_ms = (time.perf_counter() - t_und_0) * 1000"""

progression_code = f"""        if not target_concept:{nl}            target_concept = "EC_01" if (not topic_id or "circuit" in str(topic_id).lower() or "electric" in str(topic_id).lower()) else "CONCEPT_01"{nl}        # 1b. Concept Progression for NEXT{nl}        if interp.goal == ConversationalGoal.NEXT:{nl}            try:{nl}                from backend.core.curriculum_service import curriculum_service{nl}                next_c = curriculum_service.get_next_concept(target_concept, book_id=book_id or "39"){nl}                if next_c:{nl}                    old_concept = target_concept{nl}                    target_concept = next_c.concept_id{nl}                    interp.concept_id = next_c.concept_id{nl}                    try:{nl}                        from backend.core.active_context import active_context_store{nl}                        active_context_store.update_concept(student_id, next_c.concept_id, next_c.title){nl}                    except Exception:{nl}                        pass{nl}                    try:{nl}                        state = curriculum_service.get_tutoring_state(student_id, session_id){nl}                        completed = list(set(state.get("completed_concepts", []) + [old_concept])){nl}                        curriculum_service.update_tutoring_state(student_id, session_id, {{{nl}                            "current_concept_id": next_c.concept_id,{nl}                            "teaching_stage": "INTRODUCE",{nl}                            "completed_concepts": completed{nl}                        }}){nl}                    except Exception:{nl}                        pass{nl}            except Exception as e:{nl}                print(f"⚠️ Concept progression error: {{e}}"){nl}        understanding_ms = (time.perf_counter() - t_und_0) * 1000"""

if target_target_concept in content:
    content = content.replace(target_target_concept, progression_code)
    print("Concept progression on NEXT inserted.")
else:
    print("WARNING: target_target_concept not matched!")

# 2. Update search_query for NEXT, EXPLAIN_ACTIVITY, SOLVE_PROBLEM
target_search = f"""        if active_retriever and ret_plan.get("should_retrieve", True):{nl}            search_query = ret_plan.get("query") or user_message{nl}            try:"""
replacement_search = f"""        if active_retriever and (ret_plan.get("should_retrieve", True) or interp.goal in [ConversationalGoal.NEXT, ConversationalGoal.EXPLAIN_ACTIVITY, ConversationalGoal.SOLVE_PROBLEM]):{nl}            search_query = user_message{nl}            if interp.goal == ConversationalGoal.NEXT:{nl}                search_query = target_concept{nl}            try:"""

if target_search in content:
    content = content.replace(target_search, replacement_search)
    print("Retrieval search query updated.")
else:
    print("WARNING: target_search not matched!")

# 3. Update directive.strategy specialization
target_directive = f"""        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND, ConversationalGoal.DIRECT_TEACHING]:{nl}            directive.strategy = "FOUNDATIONAL_EXPLANATION"{nl}            directive.scaffolding_level = "LOW"{nl}        elif interp.goal == ConversationalGoal.STUDENT_UNCERTAIN:{nl}            directive.strategy = "FOUNDATIONAL_EXPLANATION"{nl}            directive.scaffolding_level = "MODERATE\""""

replacement_directive = f"""        elif interp.goal in [ConversationalGoal.DEFINITION, ConversationalGoal.DIRECT_ANSWER_DEMAND, ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.NEXT, ConversationalGoal.REPEAT, ConversationalGoal.EXPLAIN_CONCEPT]:{nl}            directive.strategy = "FOUNDATIONAL_EXPLANATION"{nl}            directive.scaffolding_level = "LOW"{nl}        elif interp.goal == ConversationalGoal.AFFIRMATION_OKAY:{nl}            directive.strategy = "CHECK_UNDERSTANDING"{nl}            directive.scaffolding_level = "LOW"{nl}        elif interp.goal == ConversationalGoal.EXPLAIN_ACTIVITY:{nl}            directive.strategy = "EXPLAIN_ACTIVITY"{nl}            directive.scaffolding_level = "LOW"{nl}        elif interp.goal == ConversationalGoal.SOLVE_PROBLEM:{nl}            directive.strategy = "SOLVE_PROBLEM"{nl}            directive.scaffolding_level = "LOW"{nl}        elif interp.goal == ConversationalGoal.SIMPLER_EXPLANATION:{nl}            directive.strategy = "SIMPLER_EXPLANATION"{nl}            directive.scaffolding_level = "MODERATE"{nl}        elif interp.goal == ConversationalGoal.STUDENT_UNCERTAIN:{nl}            directive.strategy = "FOUNDATIONAL_EXPLANATION"{nl}            directive.scaffolding_level = "MODERATE\""""

if target_directive in content:
    content = content.replace(target_directive, replacement_directive)
    print("Directive strategy updated.")
else:
    print("WARNING: target_directive not matched!")

# 4. Update teaching_move determination
target_teaching_move = f"""        # Determine Authoritative Teaching Move{nl}        teaching_move = "TARGETED_QUESTION"{nl}        if interp.goal in [ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.STUDENT_UNCERTAIN]:{nl}            teaching_move = "FOUNDATIONAL_EXPLANATION\""""

replacement_teaching_move = f"""        # Determine Authoritative Teaching Move{nl}        teaching_move = "TARGETED_QUESTION"{nl}        if interp.goal in [ConversationalGoal.DIRECT_TEACHING, ConversationalGoal.STUDENT_UNCERTAIN, ConversationalGoal.NEXT, ConversationalGoal.REPEAT, ConversationalGoal.EXPLAIN_CONCEPT]:{nl}            teaching_move = "FOUNDATIONAL_EXPLANATION"{nl}        elif interp.goal == ConversationalGoal.AFFIRMATION_OKAY:{nl}            teaching_move = "CHECK_UNDERSTANDING"{nl}        elif interp.goal == ConversationalGoal.EXPLAIN_ACTIVITY:{nl}            teaching_move = "EXPLAIN_ACTIVITY"{nl}        elif interp.goal == ConversationalGoal.SOLVE_PROBLEM:{nl}            teaching_move = "SOLVE_PROBLEM"{nl}        elif interp.goal == ConversationalGoal.SIMPLER_EXPLANATION:{nl}            teaching_move = "SIMPLER_EXPLANATION\""""

if target_teaching_move in content:
    content = content.replace(target_teaching_move, replacement_teaching_move)
    print("Teaching move determination updated.")
else:
    print("WARNING: target_teaching_move not matched!")

gov_path.write_text(content, encoding="utf-8")
print("governor.py updated successfully!")
