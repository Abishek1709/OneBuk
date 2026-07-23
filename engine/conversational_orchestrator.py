import sys
import os
import json
import time

from main import PipelineController
from engine.rag_engine import rag_engine
from ai_learning_engine.core.topic_extractor import extract_topic_metadata
from engine.session_memory import SessionMemory
from engine.learner_narrative import LearnerNarrative
from engine.tutoring_core import tutoring_core

# Fix Windows console encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

class ConversationalOrchestrator:
    def __init__(self):
        self.pipeline_controller = PipelineController()

    def start_interaction(self, node_ids):
        """
        Begins a new conversational session using the Learner Narrative architecture.
        """
        topic_names = self._get_topic_names(node_ids)
        session_id = f"sess_{int(time.time())}"
        
        # Initialize a blank narrative
        narrative = LearnerNarrative(session_id, topic_names)
        
        # Generate opening message by processing an empty input
        opening_msg, narrative = tutoring_core.process_turn(
            student_input="",
            narrative=narrative,
            node_ids=node_ids,
            session_context="Opening the discovery conversation. Welcome the student and ask an initial question to see what they know."
        )
        
        return {
            "message": opening_msg,
            "phase": "discovery",
            "state": narrative.to_dict(),
            "node_ids": node_ids
        }

    def process_step(self, user_input, state_dict, node_ids, session_memory=None, concept_graph=None, chapter_ctx=""):
        """
        Processes a turn using TutoringCore.
        """
        # Load the narrative from state_dict
        narrative = LearnerNarrative.from_dict(state_dict)
        
        # Process the turn
        tutor_response, updated_narrative = tutoring_core.process_turn(
            student_input=user_input,
            narrative=narrative,
            node_ids=node_ids,
            session_context="discovery conversation"
        )
        
        # Check readiness for graph generation
        is_ready, readiness_reason = tutoring_core.check_readiness(updated_narrative)
        
        return {
            "message": tutor_response,
            "phase": "discovery" if not is_ready else "synthesis",
            "state": updated_narrative.to_dict(),
            "ready": is_ready,
            "readiness_reason": readiness_reason,
            "bkt_scores": {}  # BKT is maintained separately
        }

    def run_graph_pipeline(self, node_ids, state_dict):
        """
        Executes the actual Phase 2 graph generation.
        """
        cache_id = node_ids[0].split('_chap_')[0] if node_ids else "DEFAULT"
        relevant_chunks = self._get_relevant_chunks(node_ids)
        
        if not relevant_chunks:
            return {"error": "No source content found for these topics."}
            
        # Run the full pipeline
        graph_v3 = self.pipeline_controller.generate_on_demand(cache_id, relevant_chunks)
        
        return {
            "status": "success",
            "graph": graph_v3,
            "node_ids": node_ids
        }

    def _get_topic_names(self, node_ids):
        """Extract human-readable names from node IDs using a robust multi-strategy approach."""
        if not node_ids:
            return ["General Topic"]
            
        cache_id = node_ids[0].split('_chap_')[0]
        cache_file = f"DATA/cache_{cache_id}.json"
        
        names = []
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cache_data = json.load(f)
                    
                    # Try 1: Parse from toc_tree
                    if isinstance(cache_data, dict):
                        toc_tree = cache_data.get("toc_tree", {})
                        children = toc_tree.get("children", [])
                    elif isinstance(cache_data, list):
                        children = cache_data
                    else:
                        children = []
                        
                    for nid in node_ids:
                        if '_chap_' in nid:
                            try:
                                ui_index = int(nid.split('_chap_')[1])
                                if ui_index < len(children) and "title" in children[ui_index]:
                                    names.append(children[ui_index]["title"])
                                    continue
                            except:
                                pass
                                
                    # Try 2: Extract from database breadcrumbs
                    if len(names) < len(node_ids):
                        try:
                            from engine.db import get_connection
                            conn = get_connection()
                            rows = conn.execute("SELECT DISTINCT breadcrumb FROM textbook_memory WHERE cache_id = ?", (cache_id,)).fetchall()
                            breadcrumbs = [r[0] for r in rows if r[0]]
                            if breadcrumbs:
                                # Just use leaf parts of breadcrumbs
                                for b in breadcrumbs:
                                    leaf = b.split(" > ")[-1].strip()
                                    if leaf and leaf not in names:
                                        names.append(leaf)
                            conn.close()
                        except Exception as e:
                            print(f"[ORCHESTRATOR] DB breadcrumb extraction error: {e}")
                        
                    # Try 3: Fallback to extract_topic_metadata
                    if len(names) < len(node_ids) and isinstance(cache_data, dict):
                        full_text = cache_data.get("full_text", "")
                        if full_text:
                            for nid in node_ids:
                                if '_chap_' in nid:
                                    ui_index = int(nid.split('_chap_')[1])
                                    metadata = extract_topic_metadata(full_text, ui_index)
                                    if metadata.get("full_label") and metadata.get("full_label") != "Unknown Chapter":
                                        names.append(metadata["full_label"])
            except Exception as e:
                print(f"[ORCHESTRATOR] Topic extraction error: {e}")

        if not names:
            # Fallback to simple title extraction if full_text metadata fails
            return [nid.split('_chap_')[1] if '_chap_' in nid else nid for nid in node_ids[:3]]
            
        return list(dict.fromkeys(names))

    def _get_relevant_chunks(self, node_ids):
        """Fetch all chunks belonging to the selected nodes."""
        if not node_ids:
            return []
            
        all_chunks = []
        try:
            from engine.db import get_connection
            conn = get_connection()
            cache_id = node_ids[0].split('_chap_')[0]
            
            # 1. Get chapter names for these node IDs from the cache file
            cache_file = f"DATA/cache_{cache_id}.json"
            chapter_names = []
            if os.path.exists(cache_file):
                with open(cache_file, "r", encoding="utf-8") as f:
                    cache_data = json.load(f)
                    toc_children = cache_data.get("toc_tree", {}).get("children", [])
                    for nid in node_ids:
                        try:
                            idx = int(nid.split('_chap_')[1])
                            if idx < len(toc_children):
                                chapter_names.append(toc_children[idx]["title"])
                        except:
                            pass

            if not chapter_names:
                # Fallback: get all chapters for this cache_id
                rows = conn.execute("SELECT DISTINCT breadcrumb FROM textbook_memory WHERE cache_id = ?", (cache_id,)).fetchall()
                chapter_names = [r[0] for r in rows if r[0]]

            # 2. Fetch all chunks where breadcrumb matches any of the chapter names
            for ch_name in chapter_names:
                rows = conn.execute(
                    "SELECT chunk_id, block_type, breadcrumb, content FROM textbook_memory WHERE cache_id = ? AND breadcrumb LIKE ?",
                    (cache_id, f"%{ch_name}%")
                ).fetchall()
                all_chunks.extend([{"id": r[0], "block_type": r[1], "breadcrumb": r[2], "content": r[3]} for r in rows])
            
            conn.close()
        except Exception as e:
            print(f"[ORCHESTRATOR] Chunk retrieval error: {e}")
            
        return all_chunks

# Singleton
conversational_orchestrator = ConversationalOrchestrator()

