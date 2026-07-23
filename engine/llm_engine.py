"""
IAECLS — LLM Engine (Gemma 3 1B via llama-cpp-python)
──────────────────────────────────────────────────────
Singleton wrapper for local LLM inference.
Optimized for CPU-only (Intel i3 / Raspberry Pi 5 8GB).
"""

import os
import json
import re
import traceback

# Model configuration
MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "local_model", "gemma3")
MODEL_FILENAME = "gemma-3-1b-it-Q4_K_M.gguf"
MODEL_PATH = os.path.join(MODEL_DIR, MODEL_FILENAME)

# Inference defaults (tuned for RPi 5 / i3)
DEFAULT_CTX = 4096       # Context window (balance speed vs capacity)
DEFAULT_THREADS = 4      # CPU threads
DEFAULT_TEMP_FACTUAL = 0.2
DEFAULT_TEMP_CREATIVE = 0.6
DEFAULT_MAX_TOKENS = 1024


class LLMEngine:
    """Singleton LLM Engine wrapping Gemma 3 1B for all AI generation tasks."""

    _instance = None
    _llm = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _ensure_loaded(self):
        """Lazy-load the model on first use."""
        if self._llm is not None:
            return True

        if not os.path.exists(MODEL_PATH):
            print(f"⚠️  LLM model not found at: {MODEL_PATH}")
            print("   Run: python scripts/download_gemma3.py")
            return False

        try:
            from llama_cpp import Llama
            print(f"🧠 Loading Gemma 3 1B from {MODEL_PATH}...")
            self._llm = Llama(
                model_path=MODEL_PATH,
                n_ctx=DEFAULT_CTX,
                n_threads=DEFAULT_THREADS,
                n_gpu_layers=0,      # CPU only (RPi 5 / i3 compatible)
                verbose=False
            )
            print("✅ LLM loaded successfully.")
            return True
        except ImportError:
            print("⚠️  llama-cpp-python not installed. Run: pip install llama-cpp-python")
            return False
        except Exception as e:
            print(f"❌ LLM load failed: {e}")
            traceback.print_exc()
            return False

    def is_available(self):
        """Check if the LLM is available without loading it."""
        return os.path.exists(MODEL_PATH)

    def generate_text(self, prompt, temperature=0.2, max_tokens=1024):
        """Public method for text generation."""
        return self._generate(prompt, temperature, max_tokens)

    def generate_json(self, prompt, temperature=0.2, max_tokens=1024):
        """Public method for JSON generation (delegates to _generate_json)."""
        return self._generate_json(prompt, temperature, max_tokens)

    def _generate(self, prompt, temperature=0.2, max_tokens=1024):
        """Raw text generation."""
        if not self._ensure_loaded():
            return None

        try:
            output = self._llm(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,
                stop=["```", "\n\n\n"],
                echo=False
            )
            text = output["choices"][0]["text"].strip()
            return text
        except Exception as e:
            print(f"❌ LLM generation error: {e}")
            traceback.print_exc()
            return None

    def _generate_json(self, prompt, temperature=0.2, max_tokens=1024):
        """Generate and parse JSON output. Retries once on parse failure."""
        raw = self._generate(prompt, temperature, max_tokens)
        if raw is None:
            return None

        # Try to extract JSON from the response
        json_data = self._extract_json(raw)
        if json_data is not None:
            return json_data

        # Retry with explicit instruction
        retry_prompt = prompt + "\n\nIMPORTANT: Your previous response was not valid JSON. Respond with ONLY a valid JSON array or object, no other text."
        raw = self._generate(retry_prompt, temperature, max_tokens)
        if raw is None:
            return None

        return self._extract_json(raw)

    def _extract_json(self, text):
        """Extract JSON from LLM output, handling common formatting issues."""
        if not text:
            return None

        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try to find JSON in markdown code blocks
        match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find array or object pattern
        for pattern in [r'(\[[\s\S]*\])', r'(\{[\s\S]*\})']:
            match = re.search(pattern, text)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass

        print(f"⚠️  Could not parse JSON from LLM output: {text[:200]}...")
        return None

    # ─────────────────────────────────────────
    # PUBLIC API
    # ─────────────────────────────────────────

    def extract_knowledge_candidates(self, text_chunk, chunk_id, chunk_size=3000):
        """
        Extract raw, noisy learning candidates from a textbook chunk.
        Returns a dict: {concepts: [], formulas: [], examples: [], relationships: []}
        """
        from engine.llm_prompts import DYNAMIC_EXTRACTION_PROMPT
        
        # Original attempt
        prompt = DYNAMIC_EXTRACTION_PROMPT.format(text_chunk=text_chunk[:chunk_size], chunk_id=chunk_id)
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_FACTUAL, max_tokens=DEFAULT_MAX_TOKENS)
        
        if result and isinstance(result, dict):
            return result
            
        # Fallback: Retry with smaller chunk if first attempt fails
        if chunk_size > 1500:
            print(f"⚠️  Extraction failed for {chunk_id}, retrying with smaller chunk...")
            return self.extract_knowledge_candidates(text_chunk, chunk_id, chunk_size=1500)
            
        return None

    def generate_dynamic_misconception_rule(self, concept_name, student_answers):
        """
        Takes a list of wrong answers for a concept and infers a dynamic pedagogical rule.
        Returns a dict with 'misconceptions' list.
        """
        from engine.llm_prompts import MISCONCEPTION_LEARNER_PROMPT
        
        answers_str = "\n".join([f"- {a}" for a in student_answers])
        prompt = MISCONCEPTION_LEARNER_PROMPT.format(concept_name=concept_name, student_answers=answers_str)
        
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_CREATIVE, max_tokens=600)
        if result and isinstance(result, dict):
            return result
        return None

    def generate_mcq_questions(self, node_data, count=4, alignment_context=None):
        """
        Generate MCQ questions for a knowledge node.
        node_data: dict with name, definition, formula, misconception
        """
        from engine.llm_prompts import MCQ_GENERATION_PROMPT
        
        ctx_str = " ".join(alignment_context) if alignment_context else "General learning."
        
        prompt = MCQ_GENERATION_PROMPT.format(
            topic_name=node_data.get("name", ""),
            definition=node_data.get("definition", ""),
            formula=node_data.get("formula", ""),
            misconception=node_data.get("misconception", ""),
            count=count
        )
        
        # Inject context-awareness
        prompt += f"\n\nSTUDENT'S PROBLEM CONTEXT: {ctx_str}. Tailor questions to this problem."
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_FACTUAL, max_tokens=1500)
        if result and isinstance(result, list):
            return result
        return None

    def recover_missing_formula(self, text_chunk, concept_name):
        """
        Attempt to extract a missing formula from a chunk.
        """
        from engine.llm_prompts import MISSING_FORMULA_RECOVERY_PROMPT
        prompt = MISSING_FORMULA_RECOVERY_PROMPT.format(text_chunk=text_chunk[:3000], concept_name=concept_name)
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_FACTUAL, max_tokens=500)
        if result and isinstance(result, dict) and "formulas" in result:
            return result["formulas"]
        return []

    def complete_concept(self, text_chunk, concept_name):
        """
        Generate a missing definition for a concept based on text.
        """
        from engine.llm_prompts import CONCEPT_COMPLETION_PROMPT
        prompt = CONCEPT_COMPLETION_PROMPT.format(text_chunk=text_chunk[:3000], concept_name=concept_name)
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_FACTUAL, max_tokens=300)
        if result and isinstance(result, dict) and "definition" in result:
            return result["definition"]
        return ""

    def generate_simulation_task(self, node_data, alignment_context=None):
        """
        Generate a simulation task for a knowledge node.
        """
        from engine.llm_prompts import SIMULATION_TASK_PROMPT
        
        ctx_str = " ".join(alignment_context) if alignment_context else "General experimentation."
        
        prompt = SIMULATION_TASK_PROMPT.format(
            topic_name=node_data.get("name", ""),
            definition=node_data.get("definition", ""),
            alignment_context=ctx_str
        )
        
        result = self._generate_json(prompt, temperature=DEFAULT_TEMP_CREATIVE, max_tokens=800)
        if result and isinstance(result, dict):
            return result
        return None

    def discuss_as_companion(self, topic_name, definition, mastery_pct, student_query):
        """
        Generate a co-learner response for the companion.
        Returns plain text string.
        """
        from engine.llm_prompts import COMPANION_DISCUSS_PROMPT
        prompt = COMPANION_DISCUSS_PROMPT.format(
            topic_name=topic_name,
            definition=definition,
            mastery_pct=mastery_pct,
            student_query=student_query
        )
        return self._generate(prompt, temperature=DEFAULT_TEMP_CREATIVE, max_tokens=200)

    def reflect_as_companion(self, topics, ai_mastery, student_mastery):
        """
        Generate a reflection message for the companion.
        Returns plain text string.
        """
        from engine.llm_prompts import COMPANION_REFLECTION_PROMPT
        prompt = COMPANION_REFLECTION_PROMPT.format(
            topics=topics,
            ai_mastery=ai_mastery,
            student_mastery=student_mastery
        )
        return self._generate(prompt, temperature=DEFAULT_TEMP_CREATIVE, max_tokens=150)


# ─────────────────────────────────────────
# GLOBAL SINGLETON
# ─────────────────────────────────────────
llm_engine = LLMEngine()
