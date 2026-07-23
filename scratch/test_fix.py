import sys
import os
from unittest.mock import MagicMock

# --- MOCKING PROBLEMATIC IMPORTS ---
mock_st = MagicMock()
sys.modules["sentence_transformers"] = mock_st
sys.modules["llama_cpp"] = MagicMock()

# Add project root to path
sys.path.append(os.getcwd())

from ss_agent.ss_agent import SSAgent
from engine.conversational_orchestrator import conversational_orchestrator
from engine.session_memory import SessionMemory
from engine.llm_engine import llm_engine

# Mock the LLM to simulate a validation failure
llm_engine.generate_text = MagicMock(return_value="This is not a single question. Is it? Or is it not?")
llm_engine._ensure_loaded = MagicMock(return_value=True) 

def simulate_interaction():
    print("--- SIMULATING FIXED INTERACTION ---")
    
    session_id = "test_fix_session"
    node_ids = ["test_node_1"]
    user_input = "dont know"
    
    # 1. Test SSAgent Directly
    agent = SSAgent(session_id, 10, ["Globalization"])
    classification = agent.classify(user_input)
    print(f"DEBUG: Student Input: {user_input}")
    print(f"DEBUG: Normalized Input: '{classification['normalized_input']}'")
    print(f"DEBUG: SSAgent Intent: {classification['intent']}")

    # 2. Setup Session Memory
    session_memory = SessionMemory(session_id, "Globalization")
    session_memory.derived_state = {"class_level": 10}
    concept_graph = {"Globalization": {"depends_on": []}}
    
    # 3. Process step
    print("\nProcessing via Orchestrator...")
    result = conversational_orchestrator.process_step(
        user_input, {}, node_ids,
        session_memory=session_memory,
        concept_graph=concept_graph,
        chapter_ctx="Globalization is the process of interaction."
    )
    
    print(f"Engine Response: {result['message']}")

    # Verification
    if "how that works" in result['message'] and "dont know" in result['message']:
        print("\n[RESULT] FAIL: Old bad fallback detected.")
    elif "take a step back" in result['message']:
        print("\n[RESULT] PASS: New empathetic fallback detected.")
    else:
        print(f"\n[RESULT] UNKNOWN: {result['message']}")

if __name__ == "__main__":
    simulate_interaction()
