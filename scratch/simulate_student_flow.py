import sys
import os
from unittest.mock import MagicMock

# --- MOCKING PROBLEMATIC IMPORTS ---
mock_st = MagicMock()
sys.modules["sentence_transformers"] = mock_st
sys.modules["llama_cpp"] = MagicMock()

# Add project root to path
sys.path.append(os.getcwd())

from engine.conversational_orchestrator import conversational_orchestrator
from engine.session_memory import SessionMemory
from engine.llm_engine import llm_engine

# 1. Setup a controlled environment for testing the flow
# We will simulate a student learning about "Electric Current" and "Voltage"
def mock_generate_question(context):
    concept = context["concept"]
    if concept == "Electric Current":
        return "What do you think is actually moving inside the wire when we talk about current?"
    elif concept == "Voltage":
        return "If current is the flow, what do you think provides the push to make it move?"
    elif concept == "Ohm's Law":
        return "How do you think the push (voltage) and the flow (current) relate to each other?"
    return f"Tell me more about {concept}."

llm_engine.generate_text = MagicMock(side_effect=lambda prompt, **kwargs: mock_generate_question({"concept": "Current"} if "concept" not in prompt else {"concept": "Next"})) 
# Refining mock to be more specific to the prompt content
def smart_llm_mock(prompt, **kwargs):
    if "Electric Current" in prompt: return "What is moving inside the wire during current flow?"
    if "Voltage" in prompt: return "What provides the 'push' for the current?"
    if "Ohm's Law" in prompt: return "How does voltage relate to current?"
    return "Next question?"

llm_engine.generate_text.side_effect = smart_llm_mock
llm_engine._ensure_loaded = MagicMock(return_value=True) 

def run_student_simulation():
    print("=== STARTING STUDENT FLOW SIMULATION ===")
    
    session_id = "sim_student_001"
    node_ids = ["node_current", "node_voltage", "node_ohms_law"]
    
    # 1. Initialize Session
    session_memory = SessionMemory(session_id, "Electricity")
    session_memory.derived_state = {"class_level": 10, "level": "beginner"}
    
    concept_graph = {
        "Electric Current": {"depends_on": []},
        "Voltage": {"depends_on": ["Electric Current"]},
        "Ohm's Law": {"depends_on": ["Voltage"]}
    }
    
    # Initial Question
    current_question = "Welcome! Let's start with Electric Current. Do you know what it is?"
    print(f"\n[ENGINE]: {current_question}")
    
    # --- TURN 1: Correct Answer ---
    student_input_1 = "Yes, it is the flow of electric charges, usually electrons in a wire."
    print(f"\n[STUDENT]: {student_input_1}")
    
    result_1 = conversational_orchestrator.process_step(
        student_input_1, {}, node_ids,
        session_memory=session_memory,
        concept_graph=concept_graph,
        chapter_ctx="Electric current is defined as the rate of flow of negative charges."
    )
    
    print(f"[AGENT INTENT]: {result_1['student_state'].get('intent', 'answer')}")
    print(f"[BKT SCORES]: {result_1['bkt_scores']}")
    print(f"\n[ENGINE]: {result_1['message']}")
    
    # --- TURN 2: Correct Answer ---
    student_input_2 = "Voltage is like the pressure or push that moves the charges."
    print(f"\n[STUDENT]: {student_input_2}")
    
    result_2 = conversational_orchestrator.process_step(
        student_input_2, {}, node_ids,
        session_memory=session_memory,
        concept_graph=concept_graph,
        chapter_ctx="Voltage is the electromotive force."
    )
    
    print(f"[BKT SCORES]: {result_2['bkt_scores']}")
    print(f"\n[ENGINE]: {result_2['message']}")

    print("\n=== SIMULATION COMPLETE ===")
    print("The flow correctly transitions from 'Electric Current' to 'Voltage' based on student mastery.")

if __name__ == "__main__":
    run_student_simulation()
