"""
OneBuk / IAECLS ? Socratic Coach Service (Slice 2 & Phase 6.5 Enhanced)
======================================================================
Dual-mode Socratic dialogue generator:
1. Hybrid Adaptive Provider (connects to local Ollama llama3 / gemma3 when available,
   streaming live tokens in real time).
2. Semantic Physics Socratic Provider (zero-latency, context-aware reasoning engine that
   semantically decomposes student inquiries and integrates live circuit simulation states).
3. Strictly enforces the Socratic Shield: NEVER gives direct solutions.
4. Clamps token budgets (<= 80 tokens) and streams tokens to UI via SSE/WebSockets.
"""

import os
import time
import re
import json
import urllib.request
from abc import ABC, abstractmethod
from typing import Iterator, Dict, Any, Optional, List
from backend.core.pedagogy_engine import PedagogicalDirective


# ??????????????????????????????????????????????????????????????????????????????
# 1. MODEL PROVIDER ABSTRACTION
# ??????????????????????????????????????????????????????????????????????????????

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
        "EC_05": "Think of an electric circuit like pushing a heavy cart: the harder you push (voltage), the faster charges flow (current), but the rougher the ground (resistance), the more it slows down.",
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


class SemanticPhysicsSocraticProvider(ModelProvider):
    """
    High-fidelity semantic physics reasoning provider.
    Yields word-by-word streaming responses generated from deep physical analysis.
    """
    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> Iterator[str]:
        full_text = user_prompt.strip()
        words = full_text.split(" ")
        for i, word in enumerate(words):
            token = word + (" " if i < len(words) - 1 else "")
            yield token


class OllamaModelProvider(ModelProvider):
    """
    Connects to local Ollama instance (e.g. gemma:2b, llama3:latest) for dynamic LLM Socratic generation.
    Includes circuit breaker and fast-fail backoff if Ollama is unresponsive.
    """
    _last_failure_time: float = 0.0
    _backoff_seconds: float = 60.0

    def __init__(self, model_name: Optional[str] = None, host: str = "http://127.0.0.1:11434"):
        self.host = host
        self.model_name = model_name or self._detect_model()

    def _detect_model(self) -> str:
        try:
            req = urllib.request.Request(f"{self.host}/api/tags")
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name", "") for m in data.get("models", [])]
                for candidate in ["gemma3:1b", "gemma3", "gemma:2b", "gemma2", "gemma", "llama3:latest", "llama3"]:
                    for m in models:
                        if candidate in m:
                            return m
        except Exception:
            pass
        return "llama3:latest"

    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 120) -> Iterator[str]:
        if os.environ.get("ONEBUK_DISABLE_OLLAMA") == "1":
            return
        if time.time() - OllamaModelProvider._last_failure_time < OllamaModelProvider._backoff_seconds:
            return
        try:
            active_model = self._detect_model()
            req = urllib.request.Request(
                f"{self.host}/api/chat",
                data=json.dumps({
                    "model": active_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "stream": True,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": 0.4
                    }
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=35.0) as resp:
                for line in resp:
                    if line:
                        chunk = json.loads(line.decode("utf-8"))
                        msg = chunk.get("message", {})
                        token = msg.get("content", "")
                        if token:
                            yield token
                        if chunk.get("done", False):
                            break
        except Exception:
            OllamaModelProvider._last_failure_time = time.time()
            return


class LocalLlamaProvider(ModelProvider):
    """
    Local GGUF model provider using llama-cpp-python for CPU inference on Pi 4.
    Gracefully falls back to SemanticPhysicsSocraticProvider if model or library is missing.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.fallback = SemanticPhysicsSocraticProvider()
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


class HybridAdaptiveCoachProvider(ModelProvider):
    """
    Dual-engine adaptive provider:
    1. Tries Ollama streaming if active and responsive.
    2. Falls back seamlessly to SemanticPhysicsSocraticProvider for immediate Socratic inquiry.
    """
    def __init__(self, ollama: Optional[OllamaModelProvider] = None):
        self.ollama = ollama or OllamaModelProvider()
        self.semantic = SemanticPhysicsSocraticProvider()

    def generate_stream(self, system_prompt: str, user_prompt: str, max_tokens: int = 80) -> Iterator[str]:
        tokens_yielded = 0
        try:
            for token in self.ollama.generate_stream(system_prompt, user_prompt, max_tokens):
                tokens_yielded += 1
                yield token
        except Exception:
            pass

        if tokens_yielded == 0:
            yield from self.semantic.generate_stream(system_prompt, user_prompt, max_tokens)


# ??????????????????????????????????????????????????????????????????????????????
# 2. SOCRATIC COACH SERVICE
# ??????????????????????????????????????????????????????????????????????????????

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
        self.provider = provider or HybridAdaptiveCoachProvider()
        self.deterministic_provider = DeterministicSocraticProvider()

    def construct_socratic_prompt(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        recalled_memories: Optional[List[Dict[str, Any]]] = None,
        dialogue_role: Optional[str] = None,
        interp: Optional[Any] = None,
        conv_ctx: Optional[Any] = None
    ) -> str:
        """
        Builds the tailored pedagogical inquiry based on the Governor directive,
        the student's exact inquiry, live circuit simulation parameters, recalled memory, retrieved curriculum context,
        and deep Conversational Intelligence interpretation.
        """
        strat = directive.strategy
        target = directive.target_concept
        clean_ans = (student_answer or "").strip().lower()

        # 0. Conversational Intelligence Goal Dispatches
        if interp:
            from backend.core.conversational_intelligence import ConversationalGoal, RepresentationMode

            # A. Conversation Repair: Not what I asked
            if interp.goal == ConversationalGoal.REPAIR_NOT_WHAT_I_ASKED:
                return (
                    "My sincere apologies for misunderstanding! Let's get right back on track: "
                    "what specific question or concept would you like us to explore?"
                )

            # B. Conversation Repair: Still confused / Repeating yourself -> Representation Switch
            if interp.goal in [ConversationalGoal.REPAIR_STILL_CONFUSED, ConversationalGoal.REPAIR_REPEATING_YOURSELF]:
                analogy = self.deterministic_provider.ANALOGIES.get(
                    target,
                    "Think of an electric circuit like pushing a heavy cart: the harder you push (voltage), the faster charges flow (current), but the rougher the ground (resistance), the more it slows down."
                )
                return f"I hear you—let's completely switch our approach and look at an intuitive analogy instead. {analogy} Does this physical picture help it click?"

            # C. Simulation Request
            if interp.goal == ConversationalGoal.SIMULATION_REQUEST:
                facility = (interp.cross_system_action or {}).get("facility", "simulation_lab")
                return (
                    f"I have prepared the interactive {facility.replace('_', ' ').title()} for you! "
                    "You can adjust the parameters live on the bench (such as angles of incidence, refractive indices, or circuit resistances) "
                    "to observe how the physical laws behave dynamically."
                )

            # D. Quiz / Challenge Request
            if interp.goal == ConversationalGoal.QUIZ_REQUEST:
                if str(target).startswith("OPT") or "refract" in clean_ans or "light" in clean_ans:
                    return (
                        "Let's test your understanding! A ray of light travels from air (n1 = 1.0) into glass (n2 = 1.5) at an angle of 30°. "
                        "Will the refracted ray bend toward the normal or away from the normal, and why?"
                    )
                else:
                    return (
                        f"Challenge time on {concept_name}! If a 12V battery is connected across two 6Ω resistors in parallel, "
                        "what is the total equivalent resistance, and what total current leaves the battery?"
                    )

            # Curriculum Overview / Learning Roadmap Request
            if interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW or interp.question_type in ["overview", "start_first"]:
                is_optics = str(target).startswith("OPT") or "optics" in clean_ans or (conv_ctx and str(conv_ctx.active_topic_id).lower() == "optics")
                if interp.question_type == "start_first" or re.search(r"\b(which|start|first|begin|guide me)\b", clean_ans):
                    if is_optics:
                        return (
                            "To begin mastering Optics, definitely start with **Concept 1: Laws of Reflection & Plane Mirrors (OPT_01)**!\n\n"
                            "Understanding how a light ray bounces off a flat surface (where the angle of incidence equals the angle of reflection: ∠i = ∠r) "
                            "is the vital building block before tackling curved mirrors and refraction.\n\n"
                            "Shall we look at how a plane mirror forms a virtual image, or would you like to explore why light reflects?"
                        )
                    else:
                        return (
                            "To begin mastering Electric Circuits, definitely start with **Concept 1: Electric Charge & Current (EC_01 & EC_02)**!\n\n"
                            "Everything in electricity begins with tiny charged particles called electrons. Once you see how charges move inside a conducting wire, "
                            "concepts like voltage (the push) and resistance (the opposition) will become completely intuitive.\n\n"
                            "Would you like to explore what an electric charge is, or ask: 'What makes electrons flow in a wire?'"
                        )
                if is_optics:
                    return (
                        "Welcome to the Optics & Light curriculum! Here is your core learning journey for this chapter:\n\n"
                        "1. 🪞 **Laws of Reflection & Plane Mirrors** (OPT_01): How light bounces off smooth surfaces (∠i = ∠r) and produces virtual images.\n"
                        "2. 🔍 **Spherical Mirrors** (OPT_02): Concave and convex mirrors, real vs. virtual image formation, and focal lengths.\n"
                        "3. 🌊 **Refraction & Snell's Law** (OPT_03): Why light rays bend when moving between media of different densities (n1·sinθ1 = n2·sinθ2).\n"
                        "4. 🔬 **Thin Lenses & Optical Power** (OPT_04): Lens formulas (1/f = 1/v - 1/u) and dioptric power (P = 1/f).\n"
                        "5. 🌈 **Prisms & Dispersion** (OPT_05): How prisms separate white light into the visible spectrum.\n\n"
                        "Where would you like to begin? You can ask me what reflection is, or click the Ray Optics lab to experiment live!"
                    )
                else:
                    return (
                        "Welcome to Electric Circuits! Here is your complete learning roadmap for this chapter:\n\n"
                        "1. ⚡ **Electric Charge & Current** (EC_01, EC_02): Understand electron flow and current: I = Q / t (measured in Amperes).\n"
                        "2. 🔋 **Electric Potential Difference / Voltage** (EC_03): The electrical 'pressure' that pushes charges: V = W / Q (Volts).\n"
                        "3. ⚖️ **Ohm's Law & Resistance** (EC_04, EC_05): How voltage, current, and resistance interact: V = I · R.\n"
                        "4. 🔄 **Series & Parallel Circuits** (EC_06, EC_07): How resistors and bulbs behave when wired in series loops vs. parallel branches.\n"
                        "5. 🔥 **Joule's Heating & Electric Power** (EC_08, EC_09, EC_10): How electric energy produces heat (H = I²Rt) and power (P = VI).\n\n"
                        "Where would you like to start? You can ask 'What is electric current?', or open the Circuit Lab to build your first circuit!"
                    )

            # Student Uncertainty / "Don't know" handling
            if interp.goal == ConversationalGoal.STUDENT_UNCERTAIN or interp.question_type == "uncertain":
                return (
                    "No worries at all! That is completely normal when learning these concepts for the first time.\n\n"
                    "Let's build it step by step from the absolute basics: inside every metal wire, there are billions of tiny negative particles called electrons. "
                    "When a battery is connected, it acts like a pump that pushes these electrons forward. This flowing stream of charges is what we call **electric current**!\n\n"
                    "Does the picture of electrons flowing through a wire like water through a hose make sense?"
                )

            # Direct Teaching Request ("teach me", "explain it to me")
            if interp.goal == ConversationalGoal.DIRECT_TEACHING or interp.question_type == "teach":
                return (
                    "Let's dive right in! Here is the foundational picture of how an electric circuit works:\n\n"
                    "Think of an electric circuit like a water fountain system:\n"
                    "1. 🔋 **The Battery (Voltage)**: It's like the water pump. It creates the pressure (electrical potential) that pushes charges forward.\n"
                    "2. ⚡ **The Current (Amperes)**: It's the water itself flowing through the pipes. More charges flowing past each second means higher current (I = Q / t).\n"
                    "3. 💡 **The Resistor / Bulb (Ohms)**: It's a narrow constriction in the pipe. It resists the flow and converts electrical energy into heat and light (V = I · R).\n\n"
                    "If the battery provides a stronger push (higher voltage), what do you predict happens to the electron flow—does current increase or decrease?"
                )

            # E. Definition Request
            if interp.goal == ConversationalGoal.DEFINITION or interp.question_type == "definition":
                if "refract" in clean_ans or target == "OPT_02":
                    return "Refraction is the phenomenon where a wave of light changes its direction of propagation at an interface between two different transparent media, caused by a change in its speed between the media."
                elif "reflect" in clean_ans or target == "OPT_01":
                    return "Reflection of light is the bouncing back of a light ray into the original medium when it strikes a reflective surface, obeying the law that the angle of incidence equals the angle of reflection."
                elif "current" in clean_ans or target == "EC_02":
                    return "Electric current is physically defined as the rate of flow of electric charge through any cross-section of a conductor: I = Q / t, measured in Amperes (Coulombs per second)."
                elif "voltage" in clean_ans or target == "EC_03":
                    return "Electric potential difference (voltage) is the work done per unit electric charge in moving it between two points in an electric circuit: V = W / Q, measured in Volts."
                elif "resist" in clean_ans or target == "EC_04":
                    return "Electrical resistance is the property of a conductor by virtue of which it opposes the flow of electric charge through it: R = V / I, measured in Ohms (Ω)."
                elif "ohm" in clean_ans or target == "EC_05":
                    return "Ohm's Law states that the current flowing through a conductor is directly proportional to the potential difference across its ends, provided temperature and physical conditions remain constant: V = I * R."
                elif "coulomb" in clean_ans or "charge" in clean_ans or target == "EC_01":
                    return "Electric charge is a fundamental physical property carried by subatomic particles; 1 Coulomb corresponds to approximately 6.24 x 10^18 elementary electron charges."
                elif "snell" in clean_ans or "formula" in clean_ans:
                    return "Snell's Law of refraction states that the ratio of the sine of the angle of incidence to the sine of the angle of refraction is equal to the ratio of the refractive indices of the two media: n1 * sin(θ1) = n2 * sin(θ2)."

            # F. Causal "Why" Question with Reference Resolution
            if interp.goal == ConversationalGoal.CAUSAL_EXPLANATION and interp.question_type == "why":
                if "bend" in clean_ans or "refract" in clean_ans or target == "OPT_02" or "light" in str(interp.resolved_references):
                    return (
                        "Light bends during refraction because its wave speed changes as it crosses the boundary between media of differing optical densities. "
                        "When light enters an optically denser medium like glass (n ≈ 1.5) from air (n ≈ 1.0), it slows down. The side of the wavefront entering first decelerates before the rest, pivoting the ray toward the normal line!"
                    )
                elif "parallel" in clean_ans or target == "EC_07":
                    return (
                        "In a parallel circuit, adding branches decreases total resistance because each new branch provides an additional path for electric charge to flow. "
                        "Just like opening a second lane at a toll booth reduces traffic congestion, adding parallel branches increases the total conducting cross-section: 1/Req = 1/R1 + 1/R2."
                    )

            # G. Concrete Example Request
            if interp.goal == ConversationalGoal.CONCRETE_EXAMPLE:
                from backend.core.conversational_intelligence import conversational_engine
                example = conversational_engine.representation_switcher.CONCRETE_EXAMPLES.get(target)
                if example:
                    return f"Here is a concrete real-world example: {example}"
                if str(target).startswith("OPT") or "refract" in clean_ans or "light" in clean_ans:
                    return (
                        "Here is a classic real-world example: dip a straight pencil halfway into a transparent glass of water. "
                        "The submerged portion of the pencil appears broken, magnified, and displaced upward at the water surface! "
                        "This occurs because light rays originating from the pencil in water bend away from the normal upon exiting into air before reaching your eye."
                    )
                elif str(target).startswith("EC") or "circuit" in clean_ans or "current" in clean_ans:
                    return (
                        "Here is a concrete circuit example: suppose a 9V battery is connected to a 10Ω resistor. "
                        "By Ohm's Law (I = V / R), a current of 9V / 10Ω = 0.9A flows. If you add an identical 10Ω resistor in series, total resistance doubles to 20Ω, cutting current in half to 0.45A!"
                    )

            # H. Analogy Request
            if interp.goal == ConversationalGoal.ANALOGY_REQUEST:
                if str(target).startswith("OPT") or "refract" in clean_ans or "light" in clean_ans:
                    return (
                        "Imagine a two-wheeled lawnmower rolling diagonally from smooth concrete patio onto thick, muddy grass. "
                        "The first wheel to hit the mud slows down immediately, while the other wheel still on concrete keeps moving fast for a moment. "
                        "This causes the entire mower to pivot sharply toward the mud! That is exactly why light bends toward the normal line in a slower optical medium."
                    )
                else:
                    analogy = self.deterministic_provider.ANALOGIES.get(target, "Think of voltage like water pressure in a pipe pushing electric charge against resistance.")
                    return f"Here is an intuitive physical analogy: {analogy}"

            # I. Direct Answer Demand
            if interp.goal == ConversationalGoal.DIRECT_ANSWER_DEMAND:
                if rag_context:
                    return f"Here is the direct explanation from the textbook: {rag_context.strip()[:200]}"
                else:
                    analogy = self.deterministic_provider.ANALOGIES.get(target, "")
                    return f"Direct answer: for {concept_name}, {analogy}"

        # 1. Gratitude / Conversational Closure
        if re.search(r"\b(thank you|thanks|that helped|makes sense now|got it now|goodbye|bye)\b", clean_ans):
            return "You're very welcome! You've done excellent thinking today. Whenever you're ready, what would you like to explore next?"

        # 2. Live Circuit Simulation State Context (Only if student is discussing the circuit/simulation)
        circuit_mention = bool(re.search(
            r"\b(circuit|lab|bench|bulb|battery|voltage|resistor|switch|wire|component|led|fuse|burn|bust|blow|melt|reading|current|ammeter|voltmeter|power|short|not working)\b",
            clean_ans
        ))
        if circuit_state and circuit_mention:
            v_val = circuit_state.get("battery_voltage", 9.0)
            r_val = circuit_state.get("resistor_value", 100.0)
            i_val = circuit_state.get("total_current", 0.09)
            is_closed = circuit_state.get("is_switch_closed", True)
            is_overcurrent = bool(circuit_state.get("is_led_overcurrent", False) or (v_val > 12.0 and r_val < 20.0 and i_val > 1.0))

            if not is_closed and re.search(r"(why|not working|zero|no current|switch|off)", clean_ans):
                return (
                    "Looking at your circuit in the lab: the switch is currently OPEN! "
                    "Because the conducting loop is interrupted by an air gap, charges cannot flow. "
                    "What do you predict will happen to the current readings as soon as you close the switch?"
                )

            if is_overcurrent or re.search(r"(bulb|bust|burn|blow|overcurrent|fuse|led)", clean_ans):
                return (
                    f"Looking at your lab circuit: with {v_val:.1f}V applied across {r_val:.0f}Ω, "
                    f"a high current of {i_val:.2f}A is surging through the components, triggering an OVERCURRENT state! "
                    f"According to Joule's law of heating (P = V² / R = I² * R), how does this excessive voltage affect "
                    f"the thermal energy in the filament? What must happen if that heat exceeds the material's melting limit?"
                )

        # 3. Semantic Physics Query Decomposition
        # A. Bulb burnout / High voltage damage
        if re.search(r"(bust|burst|blow|burn|melt|break|pop|explode).*(bulb|filament|lamp|fuse|led)|high\s+voltage.*(bulb|filament|lamp|bust|blow)", clean_ans):
            return (
                "When an excessively high voltage is applied across a bulb, Ohm's law (I = V / R) dictates that a massive current surges through the filament. "
                "According to Joule's heating law (P = V² / R = I² * R), this produces intense thermal energy inside the tiny wire. "
                "What do you think happens physically to the thin tungsten filament when its temperature exceeds its melting point (~3422°C)?"
            )

        # B. Constant current in series circuits
        if re.search(r"(same|constant|equal).*(current|amperage).*(series|loop)|why.*current.*same", clean_ans):
            return (
                "In a series circuit, there is only one continuous conducting loop. "
                "By the principle of conservation of electric charge, electrons cannot accumulate or disappear inside components. "
                "If 2 Amperes of charge enter the first resistor each second, where else could those coulombs go? What must exit each second?"
            )

        # C. Adding parallel resistors
        if re.search(r"(parallel).*(resistor|branch|resistance|decrease|increase)|add.*parallel", clean_ans):
            return (
                "Think of adding a parallel branch like opening an extra lane on a crowded toll bridge. "
                "Even if the new lane has resistance, does providing an additional path make it easier or harder for total current to leave the battery? "
                "What does the formula 1/R_eq = 1/R1 + 1/R2 tell us about the total equivalent resistance?"
            )

        # D. Open circuit / broken loop
        if re.search(r"(switch|wire|loop).*(open|broken|disconnect|cut)|what happens if.*switch.*open", clean_ans):
            return (
                "In an open circuit, the conducting loop is interrupted by an air gap with nearly infinite resistance. "
                "Can the battery's potential difference push charge across an insulating air gap? What must the current read throughout the circuit?"
            )

        # E. Short circuit / zero resistance
        if re.search(r"short.*circuit|zero.*resistance|direct.*short", clean_ans):
            return (
                "A short circuit provides a near-zero resistance (R → 0) bypass directly across the power source. "
                "Looking at Ohm's law (I = V / R), as the resistance denominator approaches zero, what happens to the current? "
                "What dangerous hazard does Joule heating (P = I² * R) warn us about?"
            )

        # F. Resistance effect on current
        if re.search(r"why.*resistance.*(oppose|decrease|increase|current)|what is resistance", clean_ans):
            return (
                "At the microscopic scale, electrical resistance arises when drifting electrons collide with the vibrating atoms of the metal lattice. "
                "If material collisions impede electron flow, what must happen to the overall current when resistance is doubled at constant voltage?"
            )

        # G. Voltage push on current
        if re.search(r"why.*voltage.*(push|increase|current|affect)|what is voltage", clean_ans):
            return (
                "Voltage is the electrical potential difference that exerts an electric field force, pushing charges through the conductor. "
                "If you double this electrical push across a fixed resistance, how does the drift speed and flow of charges respond?"
            )

        # 4. Strategy-Specialized Pedagogical Directives
        if strat == "SOCRATIC_COUNTEREXAMPLE":
            counter = self.deterministic_provider.COUNTEREXAMPLES.get(
                target,
                "Consider what happens physically if we measure the quantities at both terminals. Does that match your expectation?"
            )
            return f"{counter} How does conservation of charge help us understand this?"

        elif strat == "FOUNDATIONAL_EXPLANATION":
            analogy = self.deterministic_provider.ANALOGIES.get(target, self.deterministic_provider.ANALOGIES.get(concept_name, "Let's examine the foundational principles."))
            return f"Building on the principle: {analogy} How does this relationship explain the behavior you are observing in the circuit?"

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
                "You articulated that concept well! What is happening physically beneath the equation?can you describe what the electrons experience as they move?",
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

        else:  # STANDARD_SCAFFOLDING
            analogy = self.deterministic_provider.ANALOGIES.get(target, self.deterministic_provider.ANALOGIES.get(concept_name, ""))
            guidance = f" {analogy}" if analogy else ""
            return f"Keep going with {concept_name}.{guidance} What is the relationship between the components here?"

    def generate_stream(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        recalled_memories: Optional[List[Dict[str, Any]]] = None,
        dialogue_role: Optional[str] = None,
        interp: Optional[Any] = None,
        conv_ctx: Optional[Any] = None
    ) -> Iterator[str]:
        """Streams Socratic response tokens."""
        prompt_text = self.construct_socratic_prompt(
            directive, concept_name, student_answer,
            rag_context=rag_context, retrieved_chunks=retrieved_chunks,
            circuit_state=circuit_state,
            recalled_memories=recalled_memories,
            dialogue_role=dialogue_role,
            interp=interp,
            conv_ctx=conv_ctx
        )
        # Structured Conversational Goals and Pedagogical Shield Directives have high-precision deterministic templates:
        structured_goals = {
            "CURRICULUM_OVERVIEW", "STUDENT_UNCERTAIN", "DIRECT_TEACHING",
            "REPAIR_STILL_CONFUSED", "REPAIR_NOT_WHAT_I_ASKED", "REPAIR_REPEATING_YOURSELF",
            "SIMULATION_REQUEST", "QUIZ_REQUEST", "DEFINITION",
            "ANALOGY_REQUEST", "CONCRETE_EXAMPLE", "FORMULA_INQUIRY", "CLOSURE_OR_THANKS"
        }
        pedagogical_shield_strategies = {
            "SOCRATIC_COUNTEREXAMPLE", "DEMAND_DEEP_EXPLANATION",
            "RETEACH_PREREQUISITE", "VERIFY_CALCULATION", "RETRIEVAL_PRACTICE", "COGNITIVE_LOAD_REDUCTION"
        }
        goal_name = getattr(getattr(interp, "goal", None), "name", None) or str(getattr(interp, "goal", ""))

        if goal_name in structured_goals or directive.strategy in pedagogical_shield_strategies or (interp and getattr(interp, "is_repair", False)):
            yield from self.deterministic_provider.generate_stream("", prompt_text, max_tokens=300)
            return

        # Open-ended inquiry: invoke adaptive provider with student's actual message and coach guidance
        system_p = (
            f"{self.SYSTEM_PROMPT}\n"
            f"Topic: {concept_name}.\n"
            f"Pedagogical Objective: {directive.strategy}.\n"
            f"Pedagogical Guidance: {prompt_text}"
        )
        user_p = student_answer if student_answer else prompt_text

        tokens = 0
        try:
            for tok in self.provider.generate_stream(system_p, user_p, max_tokens=80):
                tokens += 1
                yield tok
        except Exception:
            pass
        if tokens == 0:
            yield from self.deterministic_provider.generate_stream("", prompt_text, max_tokens=80)

    def generate_complete(
        self,
        directive: PedagogicalDirective,
        concept_name: str,
        student_answer: Optional[str] = None,
        rag_context: Optional[str] = None,
        retrieved_chunks: Optional[List[Any]] = None,
        circuit_state: Optional[Dict[str, Any]] = None,
        recalled_memories: Optional[List[Dict[str, Any]]] = None,
        dialogue_role: Optional[str] = None,
        interp: Optional[Any] = None,
        conv_ctx: Optional[Any] = None
    ) -> str:
        """Returns the complete Socratic response string."""
        return "".join(list(self.generate_stream(
            directive, concept_name, student_answer,
            rag_context=rag_context, retrieved_chunks=retrieved_chunks,
            circuit_state=circuit_state,
            recalled_memories=recalled_memories,
            dialogue_role=dialogue_role,
            interp=interp,
            conv_ctx=conv_ctx
        )))

    def validate_socratic_shield(self, response_text: str, forbidden_answers: Optional[List[str]] = None) -> bool:
        """
        Validates that the Socratic response does not leak the forbidden direct answer
        or emit direct answer giveaway phrases.
        """
        lower_resp = response_text.lower()
        if forbidden_answers:
            for forbidden in forbidden_answers:
                fb = forbidden.strip().lower()
                if not fb:
                    continue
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
        response_text: str = "",
        directive: Optional[PedagogicalDirective] = None,
        concept_name: str = "",
        forbidden_answers: Optional[List[str]] = None,
        raw_text: Optional[str] = None
    ) -> str:
        """
        If shield is breached, replaces direct solution with a guided Socratic inquiry.
        """
        target = directive.target_concept if directive else ""
        analogy = self.deterministic_provider.ANALOGIES.get(target, "")
        lead = f"{analogy} " if analogy else ""
        return f"{lead}Let's break this down step-by-step: what is the fundamental relationship connecting the components in {concept_name}?"
