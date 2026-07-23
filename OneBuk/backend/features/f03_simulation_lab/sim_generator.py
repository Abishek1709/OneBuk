import json
import logging
import aiosqlite
from core.llm_service import generate_response
from config import settings

logger = logging.getLogger("onebuk.features.f03.sim_generator")

class SimGenerator:
    """
    Generates dynamic Interactive Simulation JSON Schemas based on textbook context.
    """

    SYSTEM_PROMPT = """You are the OneBuk AI Simulation Engineer.
You build interactive 2D simulation schemas or neural stimulation setups for an educational sandbox.
Your task is to take a Concept Name and its Context, and generate a JSON schema that the frontend engine will render.

There are THREE possible engine types:
1. "physics": For physical, mechanical, or kinematic concepts. Uses a 2D physics engine (Matter.js).
   You can define 'world' (gravity), 'bodies' (circle, rectangle), and 'variables'.
2. "concept": For abstract, linguistic, or structural concepts. Uses a drag-and-drop canvas.
   You can define 'entities', 'zones', and 'variables'.
3. "stimulation": For biological, neural, electrical, feedback control, signal-processing, or dynamic system concepts (e.g. Action Potential, Synapse, Feedback, PID, Neurons, current).
   You MUST define a 'stimulation_config' containing:
     - "model": "izhikevich", "hodgkin_huxley", or "neural_population"
     - "controller": "pid", "lqr", "mpc", "adaptive_filter", or "reinforcement_learning"
     - "baseline_current": (float, e.g. 10.0)
     - "target_setpoint": (float, e.g. 0.5)
     - "duration_ms": (int, e.g. 500)
     - "explanation": (string, explaining in 2 sentences why this specific model/controller configuration is chosen to represent this topic based on the context)

OUTPUT FORMAT MUST BE STRICTLY VALID JSON. NO MARKDOWN OR EXPLANATIONS.

{
  "engine_type": "stimulation", // or "physics", "concept"
  "title": "Simulation Title",
  "description": "Short instruction for the student",
  "stimulation_config": {
    "model": "izhikevich",
    "controller": "pid",
    "baseline_current": 10.0,
    "target_setpoint": 0.5,
    "duration_ms": 500,
    "explanation": "This is a custom neural closed-loop simulation designed to demonstrate the dynamics of this concept."
  },
  "world": { "gravity_y": 1.0, "gravity_x": 0.0 }, // Only for physics
  "bodies": [], // Only for physics
  "entities": [], // Only for concept
  "zones": [], // Only for concept
  "variables": []
}
"""

    async def _get_context(self, db: aiosqlite.Connection, concept_id: str) -> str:
        # Fetch chunk content related to this concept
        cursor = await db.execute("""
            SELECT content FROM book_chunks 
            WHERE id IN (SELECT source_chunk_id FROM dynamic_nodes WHERE concept_id = ?)
            LIMIT 2
        """, (concept_id,))
        rows = await cursor.fetchall()
        if rows:
            return "\n\n".join([r["content"] for r in rows])
        return "No specific context available. Infer physics, feedback, or biological neural simulation based on the concept name."

    async def generate_schema(self, db: aiosqlite.Connection, concept_id: str) -> dict:
        """Generates the JSON blueprint for the simulation."""
        
        context = await self._get_context(db, concept_id)
        concept_label = concept_id.replace("_", " ").title()

        user_prompt = f"Concept: {concept_label}\nContext:\n{context}\n\nGenerate the JSON simulation schema."

        raw_json = await generate_response(
            system_prompt=self.SYSTEM_PROMPT,
            history=[],
            user_message=user_prompt,
            temperature=settings.TEMP_SYNTHESIS
        )

        try:
            # Clean markdown if present
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
            
            schema = json.loads(raw_json.strip())
            return schema
        except Exception as e:
            logger.error(f"Failed to parse simulation JSON: {e}\nRaw output: {raw_json}")
            # Fallback schema
            return {
                "engine_type": "physics",
                "title": f"Explore {concept_label}",
                "description": "AI failed to build a complex model. Here is a basic sandbox.",
                "world": {"gravity_y": 1.0, "gravity_x": 0.0},
                "bodies": [
                    {"id": "obj", "type": "circle", "x": 400, "y": 100, "radius": 30, "isStatic": False, "render_color": "#ff3b30", "label": concept_label},
                    {"id": "floor", "type": "rectangle", "x": 400, "y": 580, "width": 800, "height": 40, "isStatic": True, "render_color": "#333333", "label": "Ground"}
                ],
                "variables": [
                    {"id": "grav", "label": "Gravity", "type": "slider", "min": 0, "max": 20, "default": 9.8, "target": "world.gravity_y", "multiplier": 0.1}
                ]
            }
