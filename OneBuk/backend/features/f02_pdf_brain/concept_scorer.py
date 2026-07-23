"""
Pass 2 of the Smart Graph pipeline: The 5-Signal Scorer.
Filters candidates to ensure only 'taught' concepts make it to the graph.
"""

import json
import logging
from typing import List, Dict
from models.llm import generate_response
from config import settings

logger = logging.getLogger("onebuk.scorer")

class ConceptScorer:
    SCORER_PROMPT = """Evaluate if this term is a 'Core Concept' taught in the text or just a 'Mentioned Term'.

TERM: {term}
CONTEXT: {context}

SCORING SIGNALS (0-1):
1. Instructional Weight: Is it explicitly defined and explained?
2. Logical Dependency: Is it required to understand subsequent parts?
3. Domain Centrality: Is it a foundational pillar of {subject}?
4. Curricular Recurrence: Is it mentioned multiple times in different ways?
5. Application Potential: Can you build a practice problem around it?

OUTPUT JSON:
{{
  "importance_score": 0.0 to 1.0,
  "is_taught": true/false,
  "prerequisites": ["list", "of", "required", "concept_ids"]
}}"""

    async def score_concept(self, term: str, context: str, subject: str) -> Dict:
        """Pass 2: 5-signal importance scoring."""
        raw_json = await generate_response(
            system_prompt=f"You are a pedagogical analyst. Score concept importance.",
            history=[],
            user_message=self.SCORER_PROMPT.format(term=term, context=context, subject=subject),
            temperature=settings.TEMP_ANALYTICAL
        )
        
        try:
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            return json.loads(raw_json)
        except Exception:
            return {"importance_score": 0.3, "is_taught": False, "prerequisites": []}
