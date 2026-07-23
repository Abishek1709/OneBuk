"""
Simple LLM Extraction Debug Script
"""
import sys, os, json
sys.path.append(os.path.dirname(__file__))

from engine.llm_engine import llm_engine

text = "Photosynthesis is the process by which green plants and some other organisms use sunlight to synthesize foods with the help of chlorophyll. It involves the conversion of light energy into chemical energy."
chunk_id = "debug_chunk_01"

from engine.llm_prompts import DYNAMIC_EXTRACTION_PROMPT
prompt = DYNAMIC_EXTRACTION_PROMPT.format(text_chunk=text, chunk_id=chunk_id)

print("--- PROMPT ---")
print(prompt)
print("--- GENERATING ---")

raw = llm_engine._generate(prompt)
print("--- RAW OUTPUT ---")
print(raw)

extracted = llm_engine._extract_json(raw)
print("--- EXTRACTED JSON ---")
print(json.dumps(extracted, indent=2))
