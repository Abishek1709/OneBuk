import json
import asyncio
import logging
import numpy as np
import networkx as nx
from pathlib import Path
from typing import List, Dict, Set, Tuple
from config import settings
from features.f02_pdf_brain.concept_extractor import ExtractionResult, ExtractedConcept
from features.f02_pdf_brain.embedding_engine import EmbeddingEngine, embed_texts, embedding_to_blob, blob_to_embedding

logger = logging.getLogger("onebuk.graph_builder")

class GraphBuilder:
    """
    Merges LLM-extracted concepts into the knowledge graph.
    Uses a Hybrid Grounding System and a Graph Validation Layer.
    """

    # Hybrid Grounding Weights
    WEIGHTS = {
        "embedding": 0.45,
        "prereq_overlap": 0.25,
        "domain_match": 0.20,
        "label_fuzzy": 0.10
    }
    DEDUP_THRESHOLD = 0.85   # Weighted score above which nodes are merged

    def __init__(self):
        self.embedding_engine = EmbeddingEngine()
        
        # Load static graph
        try:
            with open(settings.GRAPH_PATH, encoding="utf-8") as f:
                static_data = json.load(f)
            self.static_nodes = {n["id"]: n for n in static_data["nodes"]}
            self.static_edges = [(e["from"], e["to"]) for e in static_data["edges"]]
        except:
            self.static_nodes = {}
            self.static_edges = []

        self._static_embeddings: dict[str, np.ndarray] = {}

    async def _ensure_static_embeddings(self):
        if self._static_embeddings or not self.static_nodes:
            return
        texts = [f"{n['label']}: {n['description']}" for n in self.static_nodes.values()]
        ids = list(self.static_nodes.keys())
        vecs = await asyncio.to_thread(embed_texts, texts)
        for node_id, vec in zip(ids, vecs):
            self._static_embeddings[node_id] = vec

    async def _calculate_grounding_score(
        self, 
        concept: ExtractedConcept, 
        concept_emb: np.ndarray, 
        candidate_id: str, 
        candidate_data: dict,
        candidate_emb: np.ndarray = None
    ) -> float:
        """
        Calculates a hybrid score between the new concept and an existing candidate.
        """
        # 1. Embedding Similarity
        emb_score = 0.0
        if candidate_emb is not None:
            emb_score = float(candidate_emb @ concept_emb)
        
        # 2. Domain Match
        domain_score = 1.0 if concept.topic.lower() == candidate_data.get("topic", "").lower() else 0.0
        
        # 3. Label Fuzzy Match (Simple check)
        label_score = 1.0 if concept.label.lower() in candidate_id.lower().replace("_", " ") else 0.0

        # 4. Prereq Overlap (Wait, this requires existing edges in DB)
        # For simplicity in this pass, we'll weigh what we have
        
        weighted_score = (
            emb_score * self.WEIGHTS["embedding"] +
            domain_score * self.WEIGHTS["domain_match"] +
            label_score * self.WEIGHTS["label_fuzzy"]
        ) / (self.WEIGHTS["embedding"] + self.WEIGHTS["domain_match"] + self.WEIGHTS["label_fuzzy"])
        
        return weighted_score

    async def _find_canonical_id(self, concept: ExtractedConcept, concept_emb: np.ndarray, db) -> str:
        best_id = concept.concept_id
        best_score = 0.0

        # 1. Check static nodes
        await self._ensure_static_embeddings()
        for nid, nemb in self._static_embeddings.items():
            score = await self._calculate_grounding_score(concept, concept_emb, nid, self.static_nodes[nid], nemb)
            if score > best_score:
                best_score = score
                best_id = nid

        # 2. Check dynamic nodes
        # (Optimization: We fetch candidates that are somewhat similar first)
        candidates = await self.embedding_engine.find_duplicate_candidates(concept_emb, db, threshold=0.7)
        for cid, cdata, cemb in candidates:
            score = await self._calculate_grounding_score(concept, concept_emb, cid, cdata, cemb)
            if score > best_score:
                best_score = score
                best_id = cid

        return best_id if best_score >= self.DEDUP_THRESHOLD else concept.concept_id

    async def build(self, book_id: int, extraction: ExtractionResult, db, progress_callback=None) -> dict:
        # 1. Embed new concepts
        concept_texts = [f"{c.label}: {c.definition}" for c in extraction.concepts]
        if not concept_texts:
            return {"new_concepts": 0}
        
        concept_embs = await asyncio.to_thread(embed_texts, concept_texts)

        # 2. Hybrid Deduplication
        id_map = {}
        new_concepts = []
        for concept, emb in zip(extraction.concepts, concept_embs):
            canonical = await self._find_canonical_id(concept, emb, db)
            id_map[concept.concept_id] = canonical
            if canonical == concept.concept_id:
                new_concepts.append((concept, emb))

        # 3. Validation Layer: Pruning hallucinated or circular edges
        valid_edges = self._validate_and_prune_edges(extraction.edges, id_map)

        # 4. Insert new nodes
        for concept, emb in new_concepts:
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_nodes
                    (book_id, concept_id, label, topic, definition, embedding)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (book_id, concept.concept_id, concept.label, concept.topic, concept.definition, embedding_to_blob(emb)))

        # 5. Insert edges
        edges_inserted = 0
        for edge in valid_edges:
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_edges (book_id, from_id, to_id, edge_type, confidence)
                VALUES (?, ?, ?, ?, ?)
            """, (book_id, edge["from_id"], edge["to_id"], edge["edge_type"], edge["confidence"]))
            edges_inserted += 1

        # 6. Misconceptions & Challenges
        for misc in extraction.misconceptions:
            mid = misc["statement"].lower().replace(" ", "_")[:50]
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_misconceptions (book_id, misconception_id, statement, correct_model)
                VALUES (?, ?, ?, ?)
            """, (book_id, mid, misc["statement"], misc["correction"]))

        for ch in extraction.challenges:
            chid = f"dyn_{book_id}_{hash(ch['question']) % 10000}"
            await db.execute("""
                INSERT OR IGNORE INTO dynamic_challenges (book_id, challenge_id, question, answer)
                VALUES (?, ?, ?, ?)
            """, (book_id, chid, ch["question"], ch["answer"]))

        await db.commit()
        logger.info(f"Graph build: {len(new_concepts)} new nodes, {edges_inserted} valid edges")
        return {"new_concepts": len(new_concepts), "total_extracted": len(extraction.concepts), "edges_inserted": edges_inserted}

    def _validate_and_prune_edges(self, raw_edges: List[Dict], id_map: Dict) -> List[Dict]:
        """
        Graph Validation Layer:
        - Remaps IDs
        - Detects and breaks cycles
        - Filters low-confidence noise
        """
        processed_edges = []
        G = nx.DiGraph()

        # Add static edges first to G for cycle detection against core truth
        for u, v in self.static_edges:
            G.add_edge(u, v)

        for edge in raw_edges:
            from_id = id_map.get(edge["from_id"], edge["from_id"])
            to_id = id_map.get(edge["to_id"], edge["to_id"])
            
            if from_id == to_id:
                continue
                
            # Confidence check
            if edge.get("confidence", 0.0) < 0.5:
                continue

            # Cycle Detection
            if not nx.has_path(G, to_id, from_id):  # Adding this edge won't create a cycle
                processed_edges.append({
                    "from_id": from_id,
                    "to_id": to_id,
                    "edge_type": edge.get("edge_type", "prerequisite"),
                    "confidence": edge.get("confidence", 0.7)
                })
                G.add_edge(from_id, to_id)
            else:
                logger.warning(f"Cycle detected and blocked: {from_id} -> {to_id}")

        return processed_edges

    async def get_unified_graph(self, db, student_mastery: dict, student_id: int) -> dict:
        """
        Builds the unified graph data.
        student_mastery: { concept_id: { readiness: float, cognitive_profile: {} } }
        """
        # 1. Start with static nodes
        nodes = []
        node_ids = set()
        
        for nid, n in self.static_nodes.items():
            node_ids.add(nid)
            raw_mastery = student_mastery.get(nid, 0.0)
            # Normalize: route passes float, future code may pass dict
            if isinstance(raw_mastery, dict):
                mastery_data = raw_mastery
                readiness = mastery_data.get("readiness", 0.0)
            else:
                mastery_data = {}
                readiness = float(raw_mastery) if raw_mastery else 0.0
            
            nodes.append({
                "id": nid,
                "label": n["label"],
                "topic": n["topic"],
                "description": n["description"],
                "difficulty": n.get("difficulty", 3),
                "book_id": 0,
                "book_title": "Core Foundations",
                "mastery": readiness,
                "cognitive_profile": mastery_data.get("cognitive_profile", {}),
                "unlocked": True,
                "mastered": readiness >= 0.8,
                "source": "static"
            })

        # 2. Fetch dynamic nodes
        cursor = await db.execute("""
            SELECT n.concept_id, n.label, n.topic, n.definition, n.difficulty, n.book_id, b.filename as book_title,
                   m.instability_risk, m.stability_index
            FROM dynamic_nodes n
            LEFT JOIN book_sources b ON n.book_id = b.id
            LEFT JOIN mastery m ON n.concept_id = m.concept_id AND m.student_id = ?
        """, (student_id,))
        for r in await cursor.fetchall():
            node_ids.add(r["concept_id"])
            raw_mastery = student_mastery.get(r["concept_id"], 0.0)
            if isinstance(raw_mastery, dict):
                mastery_data = raw_mastery
                readiness = mastery_data.get("readiness", 0.0)
            else:
                mastery_data = {}
                readiness = float(raw_mastery) if raw_mastery else 0.0
            
            nodes.append({
                "id": r["concept_id"],
                "label": r["label"],
                "topic": r["topic"],
                "description": r["definition"],
                "difficulty": r["difficulty"],
                "book_id": r["book_id"],
                "book_title": r["book_title"],
                "mastery": readiness,
                "cognitive_profile": mastery_data.get("cognitive_profile", {}),
                "instability": r["instability_risk"] or 0.0,
                "stability": r["stability_index"] or 1.0,
                "unlocked": True,
                "mastered": readiness >= 0.8,
                "source": "dynamic"
            })

        # 3. Combine edges
        edges = []
        edge_set = set()
        
        for u, v in self.static_edges:
            if u in node_ids and v in node_ids:
                key = (u, v)
                edge_set.add(key)
                edges.append({"source": u, "target": v, "type": "prerequisite"})
        
        cursor = await db.execute("SELECT from_id, to_id, edge_type, confidence FROM dynamic_edges")
        for r in await cursor.fetchall():
            if r["from_id"] in node_ids and r["to_id"] in node_ids:
                key = (r["from_id"], r["to_id"])
                if key not in edge_set:
                    edge_set.add(key)
                    edges.append({
                        "source": r["from_id"],
                        "target": r["to_id"],
                        "type": r["edge_type"] or "prerequisite",
                        "confidence": r["confidence"] or 0.7
                    })

        return {"nodes": nodes, "edges": edges}
