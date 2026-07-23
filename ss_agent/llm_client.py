import requests
import json
import logging
import os

# Configure logging
LOG_FILE = "ss_agent/logs/llm_failures.log"
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(filename=LOG_FILE, level=logging.ERROR, 
                    format='%(asctime)s - %(message)s')

LLM_URL = "http://localhost:8080/completion"
TIMEOUT = 10  # Seconds

class LLMClient:
    def __init__(self, url=LLM_URL):
        self.url = url

    def classify_with_llm(self, prompt_vars, max_retries=1):
        prompt = self._build_prompt(prompt_vars)
        payload = {
            "prompt": prompt,
            "n_predict": 200,
            "temperature": 0.1,
            "stop": ["```", "---", "\n\n\n"],
            "stream": False
        }

        try:
            response = requests.post(self.url, json=payload, timeout=TIMEOUT)
            response.raise_for_status()
            raw_text = response.json().get("content", "")
            
            # Validation Step
            valid_json = self._extract_and_validate_json(raw_text)
            if valid_json:
                return valid_json
            
            # Repair Step (Single Retry with specific instruction)
            if max_retries > 0:
                repair_prompt = prompt + "\n\nERROR: Your previous response was not valid JSON. Please try again and return ONLY the JSON object."
                payload["prompt"] = repair_prompt
                response = requests.post(self.url, json=payload, timeout=TIMEOUT)
                raw_text = response.json().get("content", "")
                valid_json = self._extract_and_validate_json(raw_text)
                if valid_json:
                    return valid_json

        except Exception as e:
            logging.error(f"LLM Call Error: {str(e)}")
        
        return None

    def _build_prompt(self, v):
        context_block = v.get('context_block', 'DOC_CONTEXT: Unknown')
        history_block = v.get('history_block', 'RECENT CONVERSATION: None')
        available_concepts = v.get('available_concepts', [])
        concepts_str = ", ".join(available_concepts) if available_concepts else "unknown"
        
        return f"""
{context_block}

{history_block}

You are a student input classifier for an Indian CBSE/NCERT tutoring system. 
Your only job is to classify a student's message.

STUDENT CLASS: {v.get('class_level', 'unknown')}
SUBJECT CONTEXT: {v.get('current_subject', 'unknown')}
AVAILABLE CONCEPTS IN THIS CHAPTER: {concepts_str}
CONVERSATION TURNS SO FAR: {v.get('turn_id', 1)}

STUDENT'S MESSAGE:
"{v.get('normalized_input')}"

Classify this message. Respond ONLY with a JSON object. No explanation. 
No extra text. Only the JSON.

Required JSON format:
{{
  "intent": "LEARN or DOUBT or EXPLORE or STUCK or ANSWER or REPEAT_REQUEST or OFF_TOPIC",
  "student_state": "NEW_CONCEPT_REQUEST or CONFUSION_SIGNAL or PARTIAL_UNDERSTANDING or CONFIDENT_WRONG or CORRECT_SURFACE or CORRECT_DEEP or STUCK_SILENT or FRUSTRATION_SIGNAL or EXPLORATION_REQUEST",
  "target_concept": "concept name or empty string",
  "subject": "Physics or Chemistry or Biology or Mathematics or Science or Unknown",
  "confidence_signal": "LOW or MEDIUM or HIGH",
  "clarification_needed": true or false,
  "clarification_question": "one question or empty string",
  "recommended_mode": "EXPLAIN or QUESTION or SIMULATE or ACTIVITY or CHALLENGE or FALLBACK_PREREQUISITE"
}}
"""

    def _extract_and_validate_json(self, text):
        try:
            # Simple extraction
            start = text.find('{')
            end = text.rfind('}') + 1
            if start == -1 or end == 0:
                return None
            
            data = json.loads(text[start:end])
            
            # Required keys check
            required = [
                "intent", "student_state", "target_concept", "subject", 
                "confidence_signal", "clarification_needed", 
                "clarification_question", "recommended_mode"
            ]
            if not all(k in data for k in required):
                return None
            
            return data
        except:
            logging.error(f"JSON Validation Failure: {text}")
            return None

    def check_health(self):
        try:
            # llama.cpp server usually has a /health endpoint or just check /
            response = requests.get(self.url.replace("/completion", "/health"), timeout=2)
            return response.status_code == 200
        except:
            return False
