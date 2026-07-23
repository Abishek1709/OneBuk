import time
from engine.conversation_state import MCPConversationState
from engine.rag_context_manager import rag_context_manager
from engine.mcp_prompts import EXPLORE_PROMPT, PROBE_PROMPT, ASSESS_PROMPT, SYNTHESIZE_PROMPT
from engine.llm_engine import llm_engine
from engine.graph_flattener import flatten_graph
from engine.concept_selection_engine import select_next_concept
from ss_agent.ss_agent import SSAgent

class MCPController:
    def start_session(self, node_ids, topic_names):
        session_id = f"sess_{int(time.time())}"
        state = MCPConversationState(session_id, topic_names)
        
        # Get chapter overview from RAG
        context = rag_context_manager.get_chapter_overview(node_ids)
        
        # Generate opening based on EXPLORE prompt
        prompt = EXPLORE_PROMPT.format(topics=", ".join(topic_names), context=context)
        opening = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=60)
        
        if not opening:
            opening = f"Hi! I see we are exploring {', '.join(topic_names[:2])}. What got you interested in this?"
            
        state.add_exchange("", opening)
        
        return {
            "message": opening,
            "phase": "discovery",
            "state": state.to_dict(),
            "ready": False
        }

    def process_input(self, user_input, state_dict, node_ids, concept_graph=None):
        state = MCPConversationState.from_dict(state_dict)
        flat_graph = flatten_graph(concept_graph)
        
        # 1. SSAgent Pre-filter & Interpretation
        ss_agent = SSAgent(state.session_id, current_topics=state.topics)
        interpretation = ss_agent.classify(user_input)
        
        # Override phase if frustrated
        if interpretation.get("frustration_flag"):
            state.phase = "ASSESS"
            interpretation["type"] = "misconception"
            
        intent = interpretation.get("intent", "unknown")
        concept = interpretation.get("target_concept")
        
        # Update profile
        if intent == "confusion" and concept:
            if concept not in state.student_profile["pain_points"]:
                state.student_profile["pain_points"].append(concept)
        
        # Update BKT (rough estimate)
        if concept:
            current_score = state.concept_scores.get(concept, 0.5)
            if interpretation.get("is_answer"):
                # Rough approximation without full time-aware BKT
                state.concept_scores[concept] = min(0.99, current_score + 0.2)
            elif intent == "confusion" or interpretation.get("type") == "misconception":
                state.concept_scores[concept] = max(0.1, current_score - 0.2)
        
        # Select active concept
        if not state.active_concept:
            state.active_concept = state.topics[0] if state.topics else "General"
            
        # Update active concept using graph selection
        if concept:
            # map intent for concept selection
            interp_mapped = {"type": "guess", "concept": concept}
            if interpretation.get("is_answer"): interp_mapped["type"] = "correct"
            elif intent == "confusion": interp_mapped["type"] = "misconception"
            
            next_c = select_next_concept(flat_graph, state.concept_scores, interp_mapped, state.student_profile)
            if next_c and next_c != "unknown":
                state.active_concept = next_c
                
        # 2. Phase Router
        cache_id = node_ids[0].split('_chap_')[0] if node_ids else None
        
        if state.phase == "EXPLORE":
            response = self._run_explore_phase(user_input, state, cache_id)
        elif state.phase == "PROBE":
            response = self._run_probe_phase(user_input, state, cache_id)
        elif state.phase == "ASSESS":
            response = self._run_assess_phase(user_input, state, interpretation, cache_id)
        else:
            response = self._run_synthesize_phase(state)
            
        state.add_exchange(user_input, response)
        
        # 3. Next Phase Decision (Content-aware)
        if state.phase == "EXPLORE":
            if state.student_profile.get("goal"):
                state.phase = "PROBE"
        elif state.phase == "PROBE":
            if len(state.concept_scores) >= 1:
                state.phase = "ASSESS"
        elif state.phase == "ASSESS":
            if len(state.concept_scores) >= 3 or state.turn_count >= 6:
                state.phase = "SYNTHESIZE"
            
        ready = (state.phase == "SYNTHESIZE" and state.turn_count >= 4)
        
        return {
            "message": response,
            "phase": "discovery",
            "state": state.to_dict(),
            "ready": ready,
            "active_node": state.active_concept,
            "bkt_scores": state.concept_scores,
            "student_state": state.student_profile,
            "connections_to_activate": [k for k, v in state.concept_scores.items() if v >= 0.8]
        }

    def _run_explore_phase(self, user_input, state, cache_id):
        # Update profile goal heuristically
        if len(user_input) > 5 and not state.student_profile["goal"]:
            state.student_profile["goal"] = user_input[:50]
            
        context = rag_context_manager.get_chapter_overview([f"{cache_id}_chap_0"])
        prompt = EXPLORE_PROMPT.format(topics=", ".join(state.topics), context=context)
        
        for _ in range(2):
            resp = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=60)
            if resp and not state.has_asked(resp):
                return resp.strip()
        return "Got it! To help me tailor this, how much do you already know about these topics?"

    def _run_probe_phase(self, user_input, state, cache_id):
        context = rag_context_manager.get_concept_context(state.active_concept, cache_id)
        prompt = PROBE_PROMPT.format(
            active_concept=state.active_concept, 
            context=context,
            history=state.get_history_context(),
            previous_questions=state.get_asked_questions_text()
        )
        
        # Track probed
        state.concepts_probed.add(state.active_concept)
        
        for _ in range(2):
            resp = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=60)
            if resp and not state.has_asked(resp):
                return resp.strip()
                
        return f"Can you explain {state.active_concept} in your own words?"

    def _run_assess_phase(self, user_input, state, interpretation, cache_id):
        context = rag_context_manager.get_concept_context(state.active_concept, cache_id)
        intent = interpretation.get("intent", "unknown")
        
        # Track probed
        state.concepts_probed.add(state.active_concept)
        
        prompt = ASSESS_PROMPT.format(
            active_concept=state.active_concept,
            context=context,
            history=state.get_history_context(),
            intent=intent,
            previous_questions=state.get_asked_questions_text()
        )
        
        for _ in range(3): # Try up to 3 times to not repeat
            resp = llm_engine.generate_text(prompt, temperature=0.7, max_tokens=80)
            if resp and not state.has_asked(resp):
                return resp.strip()
                
        return f"Interesting. Let's think about how that applies to {state.active_concept}. What do you think?"

    def _run_synthesize_phase(self, state):
        prompt = SYNTHESIZE_PROMPT.format(
            goal=state.student_profile.get("goal", "Learning"),
            level=state.student_profile.get("level", "beginner"),
            pain_points=", ".join(state.student_profile.get("pain_points", []))
        )
        resp = llm_engine.generate_text(prompt, temperature=0.5, max_tokens=80)
        return resp if resp else "Great! I have everything I need. Let's start the personalized lab!"

mcp_controller = MCPController()
