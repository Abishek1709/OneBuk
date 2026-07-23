"""
The Orchestrator for Smart Graph extraction.
Implements the multi-pass pipeline: Subject Detection -> Candidate Extraction -> Edge Resolution.
"""

import re
import logging
from typing import List, Dict
from difflib import SequenceMatcher
from pydantic import BaseModel
from features.f02_pdf_brain.subject_detector import SubjectDetector
from features.f02_pdf_brain.candidate_extractor import CandidateExtractor, normalize_concept_id
from features.f02_pdf_brain.concept_scorer import ConceptScorer

logger = logging.getLogger("onebuk.extractor")

class ExtractedConcept(BaseModel):
    concept_id: str
    label: str
    definition: str
    topic: str
    subtopic: str = ""
    importance_score: float
    prerequisites: List[str] = []
    key_formula: str = ""
    difficulty: int = 3
    estimated_minutes: int = 30
    color: str = "#6B7280"

class ExtractionResult(BaseModel):
    concepts: List[ExtractedConcept]
    misconceptions: List[Dict]
    challenges: List[Dict]
    edges: List[Dict]


def _fuzzy_match_id(label: str, known_ids: dict) -> str | None:
    """Find the best matching concept_id for a label using fuzzy matching.
    
    Args:
        label: The raw label text to match
        known_ids: Dict mapping concept_id -> concept label
    
    Returns:
        The best matching concept_id, or None if no good match found.
    """
    normalized = normalize_concept_id(label)
    
    # 1. Exact match on normalized ID
    if normalized in known_ids:
        return normalized
    
    # 2. Check if normalized ID is a substring or superstring of any known ID
    for kid in known_ids:
        if normalized in kid or kid in normalized:
            return kid
    
    # 3. Fuzzy string match on labels (not IDs) — more forgiving
    best_score = 0.0
    best_id = None
    label_lower = label.lower().strip()
    
    for kid, klabel in known_ids.items():
        # Compare the original labels for better fuzzy matching
        score = SequenceMatcher(None, label_lower, klabel.lower()).ratio()
        if score > best_score:
            best_score = score
            best_id = kid
    
    # Threshold: 0.7 means ~70% character similarity
    if best_score >= 0.7 and best_id:
        return best_id
    
    return None


class ConceptExtractor:
    def __init__(self):
        self.subject_detector = SubjectDetector()
        self.candidate_extractor = CandidateExtractor()
        self.scorer = ConceptScorer()

    async def process_chunk(self, text: str, subject: str = None) -> ExtractionResult:
        """Runs the multi-pass extraction on a text chunk."""
        # 1. Detect Subject if not provided
        if not subject:
            subject = await self.subject_detector.detect(text)
            
        # 2. Extract Candidates (Pass 1) — now includes relationships
        candidates = await self.candidate_extractor.extract_candidates(text, subject)
        
        final_concepts = []
        final_edges = []
        
        # Build a map of concept_id -> label for fuzzy matching
        concept_id_map = {}  # concept_id -> label
        
        # 3. Filter and Format Concepts
        for cand in candidates.get("candidates", []):
            importance = cand.get("importance_score", 0.5)
            if not isinstance(importance, (int, float)):
                importance = 0.5
            
            # Filter out low-importance noise
            if importance > 0.4:
                label_text = cand.get("label", "Unknown Concept")
                concept_id = normalize_concept_id(label_text)
                
                # Skip empty or tiny IDs
                if len(concept_id) < 2:
                    continue
                
                concept_id_map[concept_id] = label_text
                
                final_concepts.append(ExtractedConcept(
                    concept_id=concept_id,
                    label=label_text,
                    definition=cand.get("definition", "No definition extracted."),
                    topic=cand.get("topic", subject),
                    importance_score=float(importance),
                    prerequisites=cand.get("prerequisites", [])
                ))
        
        # 4. Process prerequisite-based edges (improved matching)
        for concept in final_concepts:
            for prereq_label in concept.prerequisites:
                prereq_id = _fuzzy_match_id(prereq_label, concept_id_map)
                if prereq_id and prereq_id != concept.concept_id:
                    final_edges.append({
                        "from_id": prereq_id,
                        "to_id": concept.concept_id,
                        "edge_type": "prerequisite",
                        "confidence": concept.importance_score
                    })
        
        # 5. Process explicit relationships from the LLM
        for rel in candidates.get("relationships", []):
            from_label = rel.get("from", "")
            to_label = rel.get("to", "")
            
            if not from_label or not to_label:
                continue
            
            from_id = _fuzzy_match_id(from_label, concept_id_map)
            to_id = _fuzzy_match_id(to_label, concept_id_map)
            
            # If fuzzy match fails, try direct normalization
            if not from_id:
                from_id = normalize_concept_id(from_label)
            if not to_id:
                to_id = normalize_concept_id(to_label)
            
            if from_id and to_id and from_id != to_id:
                # Check for duplicate edges
                edge_key = (from_id, to_id)
                existing_keys = {(e["from_id"], e["to_id"]) for e in final_edges}
                if edge_key not in existing_keys:
                    final_edges.append({
                        "from_id": from_id,
                        "to_id": to_id,
                        "edge_type": rel.get("type", "prerequisite"),
                        "confidence": 0.8
                    })
        
        logger.info(f"Chunk extraction: {len(final_concepts)} concepts, {len(final_edges)} edges")
        
        return ExtractionResult(
            concepts=final_concepts,
            misconceptions=candidates.get("misconceptions", []),
            challenges=candidates.get("challenges", []),
            edges=final_edges
        )
