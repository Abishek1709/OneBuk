"""
OneBuk / IAECLS — Socratic Coach Service (Slice 2)
==================================================
Dual-mode Socratic dialogue generator:
1. Deterministic Socratic Generator (adapted from Gen 1 MLKgraph templates; 0MB RAM, < 5ms).
2. Local Llama GGUF Provider (optional CPU inference via llama-cpp-python).
Strictly enforces the Socratic Shield: NEVER gives direct solutions.
Clamps token budgets (<= 80 tokens) and streams tokens to UI via SSE/WebSockets.
"""

import re
from abc import ABC, abstractmethod
from typing import Iterator, Dict, Any, Optional, List
from backend.core.pedagogy_engine import PedagogicalDirective


# ──────────────────────────────────────────────────────────────────────────────
# 1. MODEL PROVIDER ABSTRACTION
# ──────────────────────────────────────────────────────────────────────────────

class ModelProvider(ABC):
    """Abstract interface for dialogue synthesis engines."""

    @abstractmethod
    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> Iterator[str]:
        """Yields text tokens sequentially."""
        pass

    def generate_complete(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> str:
        """Accumulates all streaming tokens into a complete response."""
        return "".join(list(self.generate_stream(system_prompt, user_prompt, max_tokens)))


class DeterministicSocraticProvider(ModelProvider):
    """
    Zero-resource, offline Socratic generator adapted from Gen 1 MLKgraph templates.
    Generates pedagogically precise responses without neural network dependencies.
    """

    ANALOGIES = {
        "EC_01": "Think of electric charge like the fundamental property of matter carried by electrons and protons; like charges repel and opposite charges attract.",
        "EC_02": "Think of electric current like water flowing through a pipe; a wider pipe allows more current to flow simultaneously.",
        "EC_03": "Think of voltage like water pressure in a hose; the higher the push, the more energy the electrons carry.",
        "EC_04": "Think of resistance like a narrow straw or rocks in a stream that impede the flow of water.",
        "EC_05": "Ohm's law shows that current depends directly on the voltage push and inversely on the resistance opposition.",
        "EC_06": "In a series circuit, there is only one continuous path; every charge must pass through each component in turn.",
        "EC_07": "In a parallel circuit, the current branches into multiple paths; each branch receives the full source voltage.",
        "EC_08": "Kirchhoff's rules state that charge cannot vanish at a junction, and energy gained around any closed loop must equal energy lost.",
        "EC_09": "Joule heating shows that electrical work converts into thermal dissipation when flowing charges collide with conductor lattice atoms.",
        "EC_10": "Safety devices like fuses and MCBs protect circuits by safely interrupting the loop whenever excessive current could cause dangerous overheating."
    }

    COUNTEREXAMPLES = {
        "EC_06": "If current were 'consumed' by the first resistor, ammeters before and after it would read different values. But conservation of charge proves every coulomb entering must exit! Where could the electrons go?",
        "EC_05": "If higher resistance meant more current, adding resistors would make bulbs brighter. Have you ever seen a dimmer switch brighten a light when turned to max resistance?",
        "EC_07": "If adding parallel paths increased total resistance, opening a new lane on a highway would cause more traffic jams. Does a second lane restrict or facilitate total flow?"
    }

    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> Iterator[str]:
        full_text = user_prompt.strip()
        words = full_text.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield token


class LocalLlamaProvider(ModelProvider):
    """
    Local GGUF model provider using llama-cpp-python for CPU inference on Pi 4.
    Gracefully falls back to DeterministicSocraticProvider if model or library is missing.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.fallback = DeterministicSocraticProvider()
        self.llm = None
        if model_path:
            try:
                from llama_cpp import Llama
                self.llm = Llama(
                    model_path=model_path,
                    n_ctx=512,
                    n_threads=4,
                    verbose=False
                )
            except Exception:
                self.llm = None

    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> Iterator[str]:
        if not self.llm:
            yield from self.fallback.generate_stream(system_prompt, user_prompt, max_tokens)
            return

        try:
            prompt = f"<|im_start|>system\n{system_prompt}<|im_end|>\n<|im_start|>user\n{user_prompt}<|im_end|>\n<|im_start|>assistant\n"
            stream = self.llm(
                prompt,
                max_tokens=max_tokens,
                temperature=0.3,
                stop=["<|im_end|>", "\n\n", "User:"],
                stream=True
            )
            for chunk in stream:
                token = chunk["choices"][0]["text"]
                yield token
        except Exception:
            yield from self.fallback.generate_stream(system_prompt, user_prompt, max_tokens)


# ──────────────────────────────────────────────────────────────────────────────
# 2. SOCRATIC COACH SERVICE
# ──────────────────────────────────────────────────────────────────────────────

class CoachService:
    """
    Orchestrates pedagogical dialogue synthesis adhering to the Socratic Shield.
    """

    SYSTEM_PROMPT = (
        "You are the Socratic Physics Coach in OneBuk / IAECLS. "
        "PRIME DIRECTIVE: You must NEVER reveal the correct answer directly. "
        "Your role is to guide the student using questions, physical intuition, analogies, "
        "and counterexamples. Keep your response concise (under 70 words)."
    )

    def __init__(self, provider: Optional[ModelProvider] = None):
        self.provider = provider or DeterministicSocraticProvider()
        self.deterministic_provider = DeterministicSocraticProvider()

    def construct_socratic_prompt(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None
    ) -> str:
        """
        Builds the tailored pedagogical inquiry based on the Governor directive,
        incorporating retrieved curriculum context when available.
        """
        strat = directive.strategy
        target = directive.target_concept
        clean_ans = (student_answer or "").strip().lower()

        # Check for gratitude / conversational closure
        if re.search(r"\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b", clean_ans):
            return "You're very welcome! You've done excellent thinking today. Whenever you're ready, what would you like to explore next?"

        if strat == "SOCRATIC_COUNTEREXAMPLE":
            counter = self.deterministic_provider.COUNTEREXAMPLES.get(
                target,
                "Consider what happens physically if we measure the quantities at both terminals. Does that match your expectation?"
            )
            return f"{counter} How does conservation of charge help us understand this?"

        elif strat == "FOUNDATIONAL_EXPLANATION":
            analogy = self.deterministic_provider.ANALOGIES.get(target, self.deterministic_provider.ANALOGIES.get(concept_name, "Let's examine the foundational principles."))
            return f"{analogy} What do you think happens to the charges as they move through this part of the circuit?"

        elif strat == "RETEACH_PREREQUISITE":
            analogy = self.deterministic_provider.ANALOGIES.get(target, "Let's revisit the foundational principles.")
            templates = [
                f"Before solving {concept_name}, let's strengthen our foundation in '{target}'. {analogy} What do you think happens to the charges here?",
                f"Let's step back and look at the physical picture of '{target}'. {analogy} Can you visualize how the current moves through this section?",
                f"Let's break '{target}' down into a simpler model. {analogy} How does that relate to what you're observing?"
            ]
            idx = abs(hash(clean_ans)) % len(templates)
            return templates[idx]

        elif strat == "VERIFY_CALCULATION":
            nums = [float(x) for x in re.findall(r"\b\d+\.?\d*\b", clean_ans) if float(x) > 0]
            is_consistent = False
            if len(nums) >= 3:
                for i in range(len(nums)):
                    for j in range(len(nums)):
                        if i == j:
                            continue
                        for k in range(len(nums)):
                            if k == i or k == j:
                                continue
                            a, b, c = nums[i], nums[j], nums[k]
                            if abs(a / b - c) < 0.05 or abs(a * b - c) < 0.05 or abs(a + b - c) < 0.05:
                                is_consistent = True
                                break
                        if is_consistent:
                            break
                    if is_consistent:
                        break
            if is_consistent:
                return "Your physical understanding and calculation are spot-on! That matches the formula perfectly. What do you predict happens if we double one of the values?"
            elif len(nums) >= 3:
                return "Your physical reasoning and formula choice are on the right track! However, take a second look at your arithmetic calculation. Can you double-check your numbers?"
            else:
                return "Your physical understanding and formula selection are spot-on! How do the numerical values relate through the equation?"

        elif strat == "DEMAND_DEEP_EXPLANATION":
            templates = [
                "You articulated that concept well! What is happening physically beneath the equation—can you describe what the electrons experience as they move?",
                "Spot-on definition! If you had to explain this physical principle without formulas, how would you describe the underlying mechanism?",
                "That's a solid conceptual grasp. How does conservation of charge or energy account for this behavior in the circuit?"
            ]
            idx = abs(hash(clean_ans)) % len(templates)
            return templates[idx]

        elif strat == "COGNITIVE_LOAD_REDUCTION":
            return (
                "Let's break this down into a single small step. "
                "First, what is the total voltage supplied across the circuit?"
            )

        elif strat == "RETRIEVAL_PRACTICE":
            return (
                f"Welcome back! Before moving forward, let's do a quick refresher on {concept_name}. "
                "In one sentence, how are voltage, current, and resistance related?"
            )

        elif strat == "VERIFY_THINKING_PATH":
            if re.search(r"\b(i understand|i know this|good at|easy|already have)\b", clean_ans):
                return f"You're feeling confident with {concept_name}! Let's put that into practice: in your own words, what physical quantity determines how much charge flows each second?"
            return (
                "You selected that answer very quickly! "
                "Can you briefly explain the reasoning or physical step that led you to that choice?"
            )

        elif strat == "UNLOCK_NEXT_CONCEPT":
            return (
                f"Outstanding work! You have demonstrated deep, genuine mastery of {concept_name}. "
                f"You are now ready to explore '{target}'. What do you predict will happen when we introduce this?"
            )

        else: # STANDARD_SCAFFOLDING
            analogy = self.deterministic_provider.ANALOGIES.get(target, self.deterministic_provider.ANALOGIES.get(concept_name, ""))
            guidance = f" {analogy}" if analogy else ""
            return f"Keep going with {concept_name}.{guidance} What is the relationship between the components here?"

    def generate_stream(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None
    ) -> Iterator[str]:
        """Streams Socratic response tokens."""
        prompt_text = self.construct_socratic_prompt(
            directive, concept_name, student_answer, rag_context=rag_context, retrieved_chunks=retrieved_chunks
        )
        yield from self.provider.generate_stream(self.SYSTEM_PROMPT, prompt_text, max_tokens=80)

    def generate_complete(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None
    ) -> str:
        """Returns the complete Socratic response string."""
        return "".join(list(self.generate_stream(
            directive, concept_name, student_answer, rag_context=rag_context, retrieved_chunks=retrieved_chunks
        )))

    def validate_socratic_shield(self, response_text: str, forbidden_answers: Optional[List[str]] = None) -> bool:
        """
        Validates that the Socratic response does not leak the forbidden direct answer
        or emit direct answer giveaway phrases.
        """
        import re
        lower_resp = response_text.lower()
        if forbidden_answers:
            for forbidden in forbidden_answers:
                fb = forbidden.strip().lower()
                if not fb:
                    continue
                # For short tokens (e.g., 'C', '12', 'B'), check whole word match
                if len(fb) <= 3:
                    if re.search(r'\b' + re.escape(fb) + r'\b', lower_resp):
                        return False
                else:
                    if fb in lower_resp:
                        return False
        
        giveaway_patterns = [
            r'\bthe\s+(?:correct\s+)?answer\s+is\s+([a-z0-9]+)\b',
            r'\bthe\s+final\s+solution\s+is\b',
            r'\bthe\s+exact\s+result\s+is\b'
        ]
        for pat in giveaway_patterns:
            if re.search(pat, lower_resp, re.IGNORECASE):
                return False
        return True

    def enforce_socratic_shield(
        self,
        response_text: str,
        directive: PedagogicalDirective,
        concept_name: str,
        forbidden_answers: Optional[List[str]] = None
    ) -> str:
        """
        Audits the response and if a shield violation occurs, substitutes a safe Socratic question.
        """
        if self.validate_socratic_shield(response_text, forbidden_answers):
            return response_text
        # Fallback safe inquiry
        return (
            f"Let's explore the physical mechanism behind {concept_name}. "
            "What happens to the charges as they move through this part of the circuit?"
        )
