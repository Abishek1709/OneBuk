"""
Relationship Synthesizer — Post-extraction pass that builds rich inter-concept edges.

Runs AFTER all chunks have been processed and all concepts extracted.
Analyzes the full set of extracted concepts to generate:
  1. LLM-identified prerequisite chains
  2. Topic-based hierarchical edges
  3. Difficulty-progression edges within topics
  4. Cross-topic bridge connections

This is what makes the brain map look like the rich, hand-crafted static graph
instead of a disconnected set of floating nodes.
"""

import json
import re
import asyncio
import logging
from typing import List, Dict, Tuple
from collections import defaultdict
from models.llm import generate_response
from config import settings
from features.f02_pdf_brain.candidate_extractor import normalize_concept_id

logger = logging.getLogger("onebuk.relationship_synthesizer")


RELATIONSHIP_PROMPT = """You are building a knowledge graph for a {subject} textbook.

Given these concepts extracted from the book, identify ALL prerequisite relationships.
A relationship "A → B" means: "A must be understood before learning B."

CONCEPTS (with their topics):
{concept_list}

Rules:
- Every concept should have at least 1 incoming OR outgoing connection
- Foundational/basic concepts should point TO more advanced concepts  
- Within the same topic, create a learning sequence (easy → hard)
- Across topics, connect concepts that share underlying principles
- Do NOT create circular dependencies (A→B→C→A)
- Be generous with connections — more is better than fewer

OUTPUT ONLY a valid JSON array of edges:
[
  {{"from": "exact concept label", "to": "exact concept label", "confidence": 0.5 to 1.0}}
]"""


BRIDGE_PROMPT = """You are connecting topics in a {subject} knowledge graph.

TOPIC A: {topic_a}
Concepts in A: {concepts_a}

TOPIC B: {topic_b}
Concepts in B: {concepts_b}

Identify any concepts in Topic A that are prerequisites for concepts in Topic B, or vice versa.
Only include connections where there is a genuine conceptual dependency.

OUTPUT ONLY a valid JSON array:
[
  {{"from": "exact concept label from source topic", "to": "exact concept label from target topic", "confidence": 0.5 to 1.0}}
]

If no connections exist between these topics, output: []"""


class RelationshipSynthesizer:
    """
    Synthesizes edges across all extracted concepts after chunk-by-chunk extraction.
    Uses multiple strategies to maximize edge coverage.
    """
    
    # Maximum concepts per LLM call (constrained by context window)
    BATCH_SIZE = 20
    
    # Minimum edges per node target
    MIN_EDGE_RATIO = 1.2
    
    async def synthesize(
        self,
        concepts: List[Dict],
        subject: str,
        existing_edges: List[Tuple[str, str]],
        progress_callback=None,
    ) -> List[Dict]:
        """
        Generate edges for extracted concepts.
        
        Args:
            concepts: List of dicts with keys: concept_id, label, topic, difficulty, definition
            subject: The detected subject domain
            existing_edges: List of (from_id, to_id) tuples already in the database
            progress_callback: async callable(pct, step) for progress updates
            
        Returns:
            List of edge dicts: {from_id, to_id, edge_type, confidence}
        """
        if len(concepts) < 2:
            return []
        
        all_edges = []
        existing_set = set(existing_edges)
        
        # Build lookup maps
        id_to_label = {c["concept_id"]: c["label"] for c in concepts}
        label_to_id = {c["label"].lower(): c["concept_id"] for c in concepts}
        
        # Also map normalized labels
        for c in concepts:
            norm = normalize_concept_id(c["label"])
            label_to_id[norm] = c["concept_id"]
            label_to_id[c["label"].lower().strip()] = c["concept_id"]
        
        # Group by topic
        topics = defaultdict(list)
        for c in concepts:
            topics[c.get("topic", "general")].append(c)
        
        # ── Strategy 1: Intra-topic LLM relationship detection ──
        if progress_callback:
            await progress_callback(82, "Building intra-topic connections...")
        
        topic_names = list(topics.keys())
        for i, topic in enumerate(topic_names):
            topic_concepts = topics[topic]
            if len(topic_concepts) < 2:
                continue
            
            # Process in batches if topic has many concepts
            for batch_start in range(0, len(topic_concepts), self.BATCH_SIZE):
                batch = topic_concepts[batch_start:batch_start + self.BATCH_SIZE]
                edges = await self._llm_find_relationships(batch, subject, id_to_label, label_to_id)
                
                for edge in edges:
                    key = (edge["from_id"], edge["to_id"])
                    if key not in existing_set:
                        existing_set.add(key)
                        all_edges.append(edge)
        
        # ── Strategy 2: Cross-topic bridge connections ──
        if progress_callback:
            await progress_callback(88, "Building cross-topic bridges...")
        
        if len(topic_names) > 1:
            bridge_edges = await self._find_cross_topic_bridges(
                topics, subject, id_to_label, label_to_id, existing_set
            )
            all_edges.extend(bridge_edges)
            for e in bridge_edges:
                existing_set.add((e["from_id"], e["to_id"]))
        
        # ── Strategy 3: Difficulty-based ordering within topics ──
        if progress_callback:
            await progress_callback(92, "Building learning paths...")
        
        difficulty_edges = self._difficulty_chain_edges(topics, existing_set)
        all_edges.extend(difficulty_edges)
        
        logger.info(
            f"Relationship synthesis complete: {len(all_edges)} new edges "
            f"({len(concepts)} concepts, {len(topic_names)} topics)"
        )
        
        return all_edges
    
    async def _llm_find_relationships(
        self,
        concepts: List[Dict],
        subject: str,
        id_to_label: Dict,
        label_to_id: Dict,
    ) -> List[Dict]:
        """Use LLM to identify prerequisite relationships within a batch of concepts."""
        concept_list = "\n".join(
            f"- {c['label']} (topic: {c.get('topic', '?')}, difficulty: {c.get('difficulty', 3)})"
            for c in concepts
        )
        
        raw = await generate_response(
            system_prompt=f"You are a {subject} curriculum designer. Identify learning prerequisites. Output ONLY valid JSON.",
            history=[],
            user_message=RELATIONSHIP_PROMPT.format(
                subject=subject,
                concept_list=concept_list
            ),
            temperature=settings.TEMP_SYNTHESIS
        )
        
        return self._parse_edges(raw, label_to_id)
    
    async def _find_cross_topic_bridges(
        self,
        topics: Dict[str, List[Dict]],
        subject: str,
        id_to_label: Dict,
        label_to_id: Dict,
        existing_set: set,
    ) -> List[Dict]:
        """Find connections between different topics using LLM."""
        edges = []
        topic_names = list(topics.keys())
        
        # Only check pairs that are likely related (limit LLM calls)
        # For small topic counts, check all pairs; for large, limit to adjacent/nearby topics
        pairs_to_check = []
        for i in range(len(topic_names)):
            for j in range(i + 1, min(i + 4, len(topic_names))):  # check up to 3 next topics
                pairs_to_check.append((topic_names[i], topic_names[j]))
        
        for topic_a, topic_b in pairs_to_check:
            concepts_a = topics[topic_a][:10]  # limit per topic to keep prompt small
            concepts_b = topics[topic_b][:10]
            
            if not concepts_a or not concepts_b:
                continue
            
            concepts_a_str = ", ".join(c["label"] for c in concepts_a)
            concepts_b_str = ", ".join(c["label"] for c in concepts_b)
            
            raw = await generate_response(
                system_prompt=f"You are a {subject} curriculum designer. Find cross-topic prerequisites. Output ONLY valid JSON.",
                history=[],
                user_message=BRIDGE_PROMPT.format(
                    subject=subject,
                    topic_a=topic_a,
                    concepts_a=concepts_a_str,
                    topic_b=topic_b,
                    concepts_b=concepts_b_str,
                ),
                temperature=settings.TEMP_SYNTHESIS
            )
            
            parsed = self._parse_edges(raw, label_to_id)
            for edge in parsed:
                key = (edge["from_id"], edge["to_id"])
                if key not in existing_set:
                    edges.append(edge)
            
            await asyncio.sleep(0)  # yield between LLM calls
        
        return edges
    
    def _difficulty_chain_edges(
        self,
        topics: Dict[str, List[Dict]],
        existing_set: set,
    ) -> List[Dict]:
        """Create edges based on difficulty ordering within each topic.
        
        Within a topic, if concept A has difficulty 2 and concept B has difficulty 4,
        and no edge exists yet, create A → B with moderate confidence.
        Only connects adjacent difficulty levels to avoid over-connecting.
        """
        edges = []
        
        for topic, concepts in topics.items():
            if len(concepts) < 2:
                continue
            
            # Sort by difficulty
            sorted_concepts = sorted(concepts, key=lambda c: c.get("difficulty", 3))
            
            # Connect adjacent difficulty levels
            for i in range(len(sorted_concepts) - 1):
                curr = sorted_concepts[i]
                next_c = sorted_concepts[i + 1]
                
                # Only connect if difficulty actually increases
                curr_diff = curr.get("difficulty", 3)
                next_diff = next_c.get("difficulty", 3)
                
                if next_diff > curr_diff:
                    key = (curr["concept_id"], next_c["concept_id"])
                    if key not in existing_set:
                        existing_set.add(key)
                        edges.append({
                            "from_id": curr["concept_id"],
                            "to_id": next_c["concept_id"],
                            "edge_type": "builds_on",
                            "confidence": 0.6
                        })
        
        return edges
    
    def _parse_edges(self, raw: str, label_to_id: Dict) -> List[Dict]:
        """Parse LLM output into resolved edge dicts."""
        edges = []
        
        try:
            # Try direct parse
            parsed = None
            raw = raw.strip()
            
            if raw.startswith("["):
                parsed = json.loads(raw)
            else:
                # Extract JSON array from response
                match = re.search(r'\[.*\]', raw, re.DOTALL)
                if match:
                    parsed = json.loads(match.group())
            
            if not parsed or not isinstance(parsed, list):
                return []
            
            for item in parsed:
                from_label = item.get("from", "")
                to_label = item.get("to", "")
                confidence = item.get("confidence", 0.7)
                
                if not from_label or not to_label:
                    continue
                
                # Resolve labels to concept IDs
                from_id = self._resolve_label(from_label, label_to_id)
                to_id = self._resolve_label(to_label, label_to_id)
                
                if from_id and to_id and from_id != to_id:
                    edges.append({
                        "from_id": from_id,
                        "to_id": to_id,
                        "edge_type": "prerequisite",
                        "confidence": min(1.0, max(0.0, float(confidence)))
                    })
                    
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse relationship edges: {e}")
        
        return edges
    
    def _resolve_label(self, label: str, label_to_id: Dict) -> str | None:
        """Resolve a label to a concept_id using multiple strategies."""
        label_lower = label.lower().strip()
        
        # 1. Direct match
        if label_lower in label_to_id:
            return label_to_id[label_lower]
        
        # 2. Normalized match
        normalized = normalize_concept_id(label)
        if normalized in label_to_id:
            return label_to_id[normalized]
        
        # 3. Check if normalized is itself a valid concept_id
        # (label_to_id also contains concept_id -> concept_id mappings)
        for key, cid in label_to_id.items():
            if cid == normalized:
                return cid
        
        # 4. Fuzzy substring match
        from difflib import SequenceMatcher
        best_score = 0.0
        best_id = None
        
        for key, cid in label_to_id.items():
            score = SequenceMatcher(None, label_lower, key).ratio()
            if score > best_score:
                best_score = score
                best_id = cid
        
        if best_score >= 0.65 and best_id:
            return best_id
        
        # 5. If all else fails, return the normalized form (edge will still be inserted,
        #    and may match a concept from another chunk or the static graph)
        return normalized if len(normalized) > 2 else None
