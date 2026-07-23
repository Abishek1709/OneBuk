"""
Pass 1 of the Smart Graph pipeline: Candidate Extraction.
Identifies potential concepts, misconceptions, challenges, AND inter-concept relationships.
"""

import json
import re
import logging
from typing import List, Dict
from models.llm import generate_response
from config import settings

logger = logging.getLogger("onebuk.candidate")


def normalize_concept_id(name: str) -> str:
    """Normalize a concept label into a stable snake_case ID.
    
    'Newton's Second Law' → 'newtons_second_law'
    'F = ma'              → 'f_ma'
    'Kinetic Energy (KE)' → 'kinetic_energy_ke'
    """
    s = name.lower().strip()
    s = re.sub(r"[''`']s?\b", "", s)          # remove possessives & smart quotes
    s = re.sub(r"[^a-z0-9\s\-]", " ", s)      # keep letters, numbers, spaces, hyphens
    s = re.sub(r"[\s\-]+", "_", s.strip())     # spaces/hyphens → underscore
    s = re.sub(r"_+", "_", s).strip("_")       # collapse multiple underscores
    return s[:60] or "unknown"


class CandidateExtractor:
    CANDIDATE_PROMPT = """Extract educational concepts and their RELATIONSHIPS from this {subject} textbook section.

For each concept, provide importance and prerequisite relationships.
CRITICALLY: Also extract explicit RELATIONSHIPS between concepts you find in this text.

SUBJECT: {subject}
TEXT:
{text}

OUTPUT JSON FORMAT (output ONLY valid JSON, no explanation):
{{
  "candidates": [
    {{
      "label": "Concept Name",
      "definition": "Clear 1-2 sentence definition",
      "topic": "Broader topic category",
      "importance_score": 0.0 to 1.0,
      "prerequisites": ["Concept Label A", "Concept Label B"]
    }}
  ],
  "relationships": [
    {{
      "from": "Concept A label (must understand first)",
      "to": "Concept B label (depends on A)",
      "type": "prerequisite",
      "reason": "Brief explanation of why A is needed for B"
    }}
  ],
  "misconceptions": [
    {{ "statement": "Common wrong belief", "correction": "Correct understanding" }}
  ],
  "challenges": [
    {{ "question": "Practice question text", "answer": "Correct answer" }}
  ]
}}

RELATIONSHIP TYPE GUIDE:
- prerequisite: A must be understood before B (e.g. Velocity → Acceleration)
- builds_on: B extends or deepens A (e.g. Newton's 2nd Law → Inclined Planes)
- applies: B is an application of A (e.g. Conservation of Energy → Pendulum Motion)
- part_of: A is a component within B (e.g. Amplitude → Wave Properties)

Be thorough with relationships — identify EVERY conceptual dependency you can see."""

    async def extract_candidates(self, text: str, subject: str) -> Dict:
        """Pass 1: Broad extraction of potential candidates and relationships."""
        raw_json = await generate_response(
            system_prompt=f"You are an expert {subject} educator. Extract concepts and their relationships for a knowledge graph. Output ONLY valid JSON.",
            history=[],
            user_message=self.CANDIDATE_PROMPT.format(subject=subject, text=text[:2500]),
            temperature=settings.TEMP_CREATIVE
        )
        
        try:
            if "```json" in raw_json:
                raw_json = raw_json.split("```json")[1].split("```")[0]
            elif "```" in raw_json:
                raw_json = raw_json.split("```")[1].split("```")[0]
            
            # Try to find JSON object in the response
            raw_json = raw_json.strip()
            if not raw_json.startswith("{"):
                match = re.search(r'\{.*\}', raw_json, re.DOTALL)
                if match:
                    raw_json = match.group()
            
            result = json.loads(raw_json)
            
            # Ensure all expected keys exist
            result.setdefault("candidates", [])
            result.setdefault("relationships", [])
            result.setdefault("misconceptions", [])
            result.setdefault("challenges", [])
            
            return result
        except Exception as e:
            logger.error(f"Candidate extraction failed: {e}")
            return {"candidates": [], "relationships": [], "misconceptions": [], "challenges": []}
