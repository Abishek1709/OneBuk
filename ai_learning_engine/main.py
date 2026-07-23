"""
IAECLS — AI Learning Engine Pipeline (Upgraded)
────────────────────────────────────────────────
Full pipeline: PDF → LLM Analysis → Graph → Questions → Simulations → DB Seeding
Callable from both CLI and web API.
"""

import sys
import os
import json
import sqlite3

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_learning_engine.core.pdf_extractor import extract_text, extract_chapters
from ai_learning_engine.core.multimodal_ingestor import extract_book_memory
from ai_learning_engine.core.text_cleaner import clean_text
from ai_learning_engine.core.concept_detector import detect_concepts
from ai_learning_engine.core.primitive_builder import build_primitives


GRAPH_JSON = "DATA/dynamic_graph.json"
KNOWLEDGE_DB = "ai_learning_engine/data/knowledge.db"
# Phase 2 Imports
from ai_learning_engine.core.noise_filter import filter_noise, get_noise_report
from ai_learning_engine.core.reference_parser import build_reference_graph, enrich_blocks_with_references, get_reference_report
from ai_learning_engine.core.table_normalizer import process_tables

# Phase 3 Imports
from ai_learning_engine.core.pedagogical_chunker import generate_chunks, get_chunker_report

def save_to_rag_data():
    """Consolidates current brain state into RAG_DATA folder for easy inspection/deletion."""
    os.makedirs("RAG_DATA", exist_ok=True)
    data_dump = {
        "rag_chunks": [],
        "synthesized_graph": {},
        "learned_misconceptions": {}
    }
    # 1. RAG Chunks
    if os.path.exists(KNOWLEDGE_DB):
        try:
            conn = sqlite3.connect(KNOWLEDGE_DB)
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT chunk_id, block_type, breadcrumb, content FROM textbook_memory").fetchall()
            data_dump["rag_chunks"] = [dict(r) for r in rows]
            conn.close()
        except: pass
    # 2. Graph
    if os.path.exists(GRAPH_JSON):
        try:
            with open(GRAPH_JSON, "r", encoding="utf-8") as f:
                data_dump["synthesized_graph"] = json.load(f)
        except: pass
    # 3. Misconceptions
    mis_path = "DATA/dynamic_misconceptions.json"
    if os.path.exists(mis_path):
        try:
            with open(mis_path, "r", encoding="utf-8") as f:
                data_dump["learned_misconceptions"] = json.load(f)
        except: pass
        
    with open("RAG_DATA/knowledge_output.json", "w", encoding="utf-8") as f:
        json.dump(data_dump, f, indent=2, ensure_ascii=False)
    print("   [SYNC] Brain state synchronized to RAG_DATA/knowledge_output.json")

def process_upload(pdf_path, student_id=None):
    """
    V5 Pipeline: Structural Ingestion + Intelligent Data Parsing + Pedagogical Chunking.
    """
    print("=" * 50)
    print("  IAECLS — Book Memory Pipeline (V5)")
    print("=" * 50)

    print("\n📖 Step 1: Full structural extraction...")
    memory_result = extract_book_memory(pdf_path)

    if memory_result.get("status") != "success" or not memory_result.get("blocks"):
        return {"error": "Could not extract any content from PDF"}

    blocks = memory_result["blocks"]

    print("\n🧠 Step 2: Intelligent Data Parsing...")
    
    # 2.1 Noise Filter
    blocks, removed_count, noise_patterns = filter_noise(blocks)
    print(f"   🧹 Removed {removed_count} noise blocks.")
    if noise_patterns:
        print(get_noise_report(noise_patterns))

    # 2.2 Table Normalizer
    tables_processed = process_tables(blocks)
    print(f"   📊 Normalized {tables_processed} tables/lists into Markdown.")

    # 2.3 Cross-Reference Extraction
    ref_graph = build_reference_graph(blocks)
    enrich_blocks_with_references(blocks, ref_graph)
    print("   🔗 Built cross-reference graph.")
    print(get_reference_report(ref_graph))

    # Update memory result
    memory_result["blocks"] = blocks
    memory_result["reference_graph"] = ref_graph
    
    # Recalculate blocks
    memory_result["total_blocks"] = len(blocks)

    print("\n📦 Step 3: Pedagogical Chunking...")
    
    # 3.1 Flow-Aware Chunking (Layer 3)
    # We will pass the cache_id once we generate it, let's generate it now
    import uuid
    cache_id = str(uuid.uuid4())
    
    chunks = generate_chunks(blocks, cached_id=cache_id)
    print("   🧱 Chunking completed.")
    print(get_chunker_report(chunks))

    memory_result["chunks"] = chunks
    memory_result["total_chunks"] = len(chunks)
    
    # Bug 1 Fix: Save full text for later metadata extraction
    memory_result["full_text"] = extract_text(pdf_path)

    # Save the full book memory to a cache file
    cache_file = f"DATA/cache_{cache_id}.json"
    os.makedirs("DATA", exist_ok=True)
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(memory_result, f, indent=2, ensure_ascii=False)

    print("\n🌌 Step 4: Dimensional Embedding...")
    from engine.rag_engine import rag_engine
    rag_engine.index_book_memory(memory_result)

    # Build chapter nodes from TOC tree for the UI
    toc_tree = memory_result.get("toc_tree", {})
    nodes = _build_nodes_from_toc(cache_id, toc_tree)

    # Fallback: if TOC tree has no children, create a single node
    if not nodes:
        nodes = [{
            "id": f"{cache_id}_chap_0",
            "name": "Full Document",
            "chapter": "General",
            "subject": "General",
            "cache_id": cache_id
        }]

    print("\n" + "=" * 50)
    print(f"  ✅ Ingestion + Parsing Complete!")
    print(f"     Book Memory Cached: {cache_id}")
    print(f"     {memory_result['total_blocks']} clean blocks, {len(nodes)} chapter nodes")
    print("=" * 50)

    save_to_rag_data()
    return {"nodes": nodes}


def _build_nodes_from_toc(cache_id, toc_tree):
    """Extract top-level section nodes from the TOC tree for the UI."""
    nodes = []
    children = toc_tree.get("children", [])
    for i, child in enumerate(children):
        # Only pick CHAPTER and SECTION level headings for the UI
        if child.get("type") in ("CHAPTER", "SECTION", "SUBSECTION"):
            nodes.append({
                "id": f"{cache_id}_chap_{i}",
                "name": child["title"],
                "chapter": child["title"],
                "subject": "General",
                "cache_id": cache_id,
                "page_start": child.get("page_start"),
                "page_end": child.get("page_end"),
                "child_count": len(child.get("children", []))
            })
    return nodes


def generate_learning_plan(selected_node_ids, student_id=None, alignment_context=None):
    """
    On-Demand Generation: Generate concepts, questions, simulations 
    ONLY for the text belonging to the selected chapters.
    """
    print("=" * 50)
    print("  IAECLS — Generating Learning Plan")
    print(f"  Target nodes: {selected_node_ids}")
    print("=" * 50)

    if not selected_node_ids:
        return {"error": "No nodes selected."}

    cache_id = selected_node_ids[0].split('_chap_')[0]
    cache_file = f"DATA/cache_{cache_id}.json"
    
    if not os.path.exists(cache_file):
        return {"error": "Expired or invalid textbook cache."}
        
    all_chapters = json.load(open(cache_file, encoding="utf-8"))
    
    # We now fetch concepts off the target chapters
    # Since V5, target_chapters might be directly chunks if needed
    target_chapters = []
    for n_id in selected_node_ids:
        parts = n_id.split('_chap_')
        if len(parts) == 2:
            idx = int(parts[1])
            # We assume all_chapters is handling V4 structure, but for V5 we should adapt
            # In V5, we actually need the TOC nodes to find the page ranges
            toc_tree = all_chapters.get("toc_tree", {})
            children = toc_tree.get("children", [])
            if idx < len(children):
                target_chapters.append(children[idx])

    if not target_chapters:
        return {"error": "No valid chapters found for the selected IDs."}

    # ─── Step 0: Dynamic Knowledge Synthesis (On-Demand) ───
    print("\n🧠 Step 0: Synthesizing Dynamic Knowledge Graph...")
    graph_data = generate_on_demand(cache_id, target_chapters)
    
    if not graph_data or not graph_data.get("concepts"):
         return {"error": "Failed to synthesize knowledge from the selected chapters."}

    # Inject into the global graph engine
    from app import graph
    graph.inject_dynamic_data(graph_data)

    # ─── Step 1: Detect Concepts ───
def generate_on_demand(cache_id, target_nodes):
    """
    Orchestrates the Dynamic Extraction -> Aggregation -> Consolidation pipeline.
    """
    cache_file = f"DATA/cache_{cache_id}.json"
    if not os.path.exists(cache_file):
        return None
        
    memory_result = json.load(open(cache_file, encoding="utf-8"))
    all_chunks = memory_result.get("chunks", [])
    
    # 1. Filter chunks relevant to selected TOC nodes
    relevant_chunks = []
    for node in target_nodes:
        p_start = node.get("page_start", 0)
        p_end = node.get("page_end", 9999)
        
        for chunk in all_chunks:
            # Check if chunk overlaps with node page range
            envelope = chunk.get("envelope", {})
            c_start = envelope.get("page_start", 0)
            c_end = envelope.get("page_end", 0)
            
            if (c_start >= p_start and c_start <= p_end) or (c_end >= p_start and c_end <= p_end):
                relevant_chunks.append(chunk)

    if not relevant_chunks:
        print("⚠️ No relevant chunks found for the selected range.")
        return None

    # 2. Dynamic Extraction
    from engine.llm_engine import llm_engine
    print(f"   📡 Extracting knowledge candidates from {len(relevant_chunks)} chunks...")
    
    extracted_candidates = []
    # Limit to first few chunks if testing to save CPU/time, or use a sample
    # For production, we'd process all, but here we might sample to be efficient
    max_process = 5 
    for i, chunk in enumerate(relevant_chunks[:max_process]):
        print(f"      [{i+1}/{min(len(relevant_chunks), max_process)}] Extracting: {chunk['chunk_id']}...")
        candidates = llm_engine.extract_knowledge_candidates(chunk['content'], chunk['chunk_id'])
        if candidates:
            extracted_candidates.append(candidates)

    # 3. Global Aggregation
    from ai_learning_engine.core.knowledge_aggregator import cluster_similar_concepts
    print("   🔗 Aggregating similar concepts...")
    aggregated_data = cluster_similar_concepts(extracted_candidates)

    # 4. Knowledge Consolidation
    from ai_learning_engine.core.knowledge_consolidator import KnowledgeConsolidator
    print("   💎 Consolidating into canonical graph...")
    consolidator = KnowledgeConsolidator()
    graph_data = consolidator.build_global_concept_map(aggregated_data, cache_id=cache_id)

    # Save to dynamic_graph.json for persistence
    with open(GRAPH_JSON, "w", encoding="utf-8") as f:
        json.dump(graph_data["concepts"], f, indent=2, ensure_ascii=False)
    
    save_to_rag_data()
    return graph_data

    raw_concepts = detect_concepts(target_chapters)

    if not raw_concepts:
        return {"error": "No specific concepts could be found in the selected lessons."}

    # ─── Step 2: Build Structured Nodes ───
    print("\n🧱 Step 2: Building knowledge primitives...")
    primitives = build_primitives(raw_concepts)
    
    # ─── Step 3: Save Graph JSON ───
    print("\n💾 Step 3: Refreshing knowledge graph...")
    graph_data = _build_graph_json(primitives)
    # For V3 we just overwrite the dynamic graph with the current plan's items
    with open(GRAPH_JSON, "w", encoding="utf-8") as f:
        json.dump(graph_data, f, indent=2, ensure_ascii=False)

    # Generate only for selected primitives
    print("\n❓ Step 4: Generating personalized questions...")
    questions_count = _generate_all_questions(primitives, alignment_context)

    print("\n🔬 Step 5: Generating generative simulation tasks...")
    sim_count = _generate_all_simulations(primitives, alignment_context)

    print("\n🗄️  Step 6: Seeding learning database...")
    _seed_learning_db(primitives)

    if student_id:
        print(f"\n👤 Step 7: Initializing nodes for student {student_id}...")
        _init_student_nodes(student_id, primitives)

    print("\n✅ Plan Generation Complete!")
    return {
        "status": "success",
        "nodes_processed": len(primitives),
        "questions_generated": questions_count,
        "simulations_generated": sim_count
    }


def _build_graph_json(primitives):
    """Convert primitives into the graph JSON format used by MultiLayerGraph."""
    # Group by subject → chapter
    graph = {}
    for p in primitives:
        subj = p.get("subject", "General")
        chap = p.get("chapter", "Auto-Detected")
        if subj not in graph:
            graph[subj] = {}
        if chap not in graph[subj]:
            graph[subj][chap] = []
        graph[subj][chap].append(p)
    return graph


def _generate_all_questions(primitives, alignment_context=None):
    """Generate MCQ questions for all nodes and insert into knowledge.db."""
    from engine.llm_engine import llm_engine

    conn = sqlite3.connect(KNOWLEDGE_DB)
    cursor = conn.cursor()

    # Ensure table exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id       TEXT NOT NULL,
            question_text TEXT NOT NULL,
            option_a      TEXT NOT NULL,
            option_b      TEXT NOT NULL,
            option_c      TEXT NOT NULL,
            option_d      TEXT NOT NULL,
            correct_option CHAR(1) NOT NULL,
            mistake_a     TEXT,
            mistake_b     TEXT,
            mistake_c     TEXT,
            mistake_d     TEXT,
            answer_desc   TEXT,
            difficulty    TEXT DEFAULT 'L1'
        )
    """)

    total_questions = 0

    for p in primitives:
        node_id = p["id"]
        
        # Try LLM generation first
        node_data = {
            "name": p["name"],
            "definition": p["core_principle"]["scientific_definition"],
            "formula": p.get("formula", {}).get("primary", ""),
            "misconception": p["misconceptions"][0]["belief"] if p["misconceptions"] else "",
            "difficulty": p["difficulty"]
        }

        questions = None
        if llm_engine.is_available():
            questions = llm_engine.generate_mcq_questions(node_data, count=4, alignment_context=alignment_context)

        if questions:
            for q in questions:
                try:
                    cursor.execute("""
                        INSERT INTO questions 
                        (node_id, question_text, option_a, option_b, option_c, option_d, 
                         correct_option, mistake_a, mistake_b, mistake_c, mistake_d, answer_desc, difficulty)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        node_id, q["q"], q["a"], q["b"], q["c"], q["d"],
                        q["cor"], q.get("m_a", ""), q.get("m_b", ""), 
                        q.get("m_c", ""), q.get("m_d", ""),
                        q.get("desc", ""), q.get("diff", "L1")
                    ))
                    total_questions += 1
                except Exception as e:
                    print(f"   ⚠️ Question insert error for {node_id}: {e}")
        else:
            # Fallback: template questions
            _insert_template_questions(cursor, node_id, p["name"])
            total_questions += 4

    conn.commit()
    conn.close()
    print(f"   ✅ {total_questions} questions generated")
    return total_questions


def _insert_template_questions(cursor, node_id, name):
    """Insert basic template questions when LLM is unavailable."""
    templates = [
        ("L1", f"What is the basic definition of {name}?",
         f"The core concept of {name}", f"An unrelated concept", f"A different field entirely", f"None of the above",
         "A", "Correct", "concept_confusion", "concept_confusion", "random_guessing",
         f"The correct answer relates to the fundamental definition of {name}."),
        ("L2", f"Which of the following best describes {name}?",
         f"A property or process in this field", f"A measurement instrument", f"A historical event", f"An unrelated theory",
         "A", "Correct", "instrument_confusion", "concept_confusion", "random_guessing",
         f"{name} is a fundamental concept in its field."),
        ("L3", f"How does {name} relate to its prerequisite concepts?",
         f"It builds upon foundational principles", f"It is completely independent", f"It contradicts earlier concepts", f"It replaces earlier concepts",
         "A", "Correct", "independence_misconception", "contradiction_error", "replacement_error",
         f"{name} builds upon previously learned foundations."),
        ("L4", f"What is a common misconception about {name}?",
         f"That it is simpler than it actually is", f"That experts never study it", f"That it has no practical applications", f"That it cannot be measured",
         "A", "Correct", "expert_misconception", "application_error", "measurement_error",
         f"Students often oversimplify {name}.")
    ]
    for diff, q, a, b, c, d, cor, ma, mb, mc, md, desc in templates:
        cursor.execute("""
            INSERT INTO questions 
            (node_id, question_text, option_a, option_b, option_c, option_d, 
             correct_option, mistake_a, mistake_b, mistake_c, mistake_d, answer_desc, difficulty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (node_id, q, a, b, c, d, cor, ma, mb, mc, md, desc, diff))


def _generate_all_simulations(primitives, alignment_context=None):
    """Generate simulation tasks for applicable nodes."""
    from engine.llm_engine import llm_engine

    conn = sqlite3.connect(KNOWLEDGE_DB)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS simulation_tasks (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id         TEXT NOT NULL,
            description     TEXT NOT NULL,
            simulation_type TEXT DEFAULT 'PARAMETER_LAB',
            target_label    TEXT,
            target_value    REAL,
            tolerance       REAL DEFAULT 0.05,
            components_json TEXT,
            hint            TEXT
        )
    """)

    sim_count = 0

    for p in primitives:
        # Only generate simulations for nodes with formulas or practical application
        has_formula = bool(p.get("formula", {}).get("primary", ""))
        if not has_formula and p["difficulty"] < 3:
            continue

        node_data = {
            "name": p["name"],
            "definition": p["core_principle"]["scientific_definition"],
            "formula": p.get("formula", {}).get("primary", ""),
            "subject": p["subject"]
        }

        sim_task = None
        if llm_engine.is_available():
            sim_task = llm_engine.generate_simulation_task(node_data, alignment_context=alignment_context)

        if sim_task:
            try:
                cursor.execute("""
                    INSERT INTO simulation_tasks
                    (node_id, description, simulation_type, target_label, target_value, tolerance, components_json, hint)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    p["id"],
                    sim_task.get("description", ""),
                    sim_task.get("simulation_type", "PARAMETER_LAB"),
                    sim_task.get("target_label", "Target Value"),
                    sim_task.get("target_value", 1.0),
                    sim_task.get("tolerance", 0.05),
                    json.dumps(sim_task.get("components", [])),
                    sim_task.get("hint", "")
                ))
                sim_count += 1
            except Exception as e:
                print(f"   ⚠️ Simulation insert error for {p['id']}: {e}")

    conn.commit()
    conn.close()
    print(f"   ✅ {sim_count} simulation tasks generated")
    return sim_count


def _seed_learning_db(primitives):
    """Insert nodes and dependencies into learning.db."""
    conn = sqlite3.connect(LEARNING_DB)
    cursor = conn.cursor()

    for p in primitives:
        # Insert node (ignore if exists)
        cursor.execute("""
            INSERT OR IGNORE INTO nodes (node_id, name, difficulty)
            VALUES (?, ?, ?)
        """, (p["id"], p["name"], p["difficulty"]))

        # Insert dependencies
        for dep in p.get("dependencies", []):
            cursor.execute("""
                INSERT OR IGNORE INTO node_dependencies (node_id, depends_on_node_id)
                VALUES (?, ?)
            """, (p["id"], dep))

    conn.commit()
    conn.close()
    print(f"   ✅ {len(primitives)} nodes seeded in learning.db")


def _init_student_nodes(student_id, primitives):
    """Initialize student_node_state for a student with the new nodes."""
    conn = sqlite3.connect(LEARNING_DB)
    cursor = conn.cursor()

    for i, p in enumerate(primitives):
        # First node with no dependencies starts UNLOCKED
        status = "UNLOCKED" if not p["dependencies"] else "LOCKED"
        cursor.execute("""
            INSERT OR IGNORE INTO student_node_state 
            (student_id, node_id, status, mastery_score, p_learned, memory_stability, confidence)
            VALUES (?, ?, ?, 0, 0.2, 0.5, 0.2)
        """, (student_id, p["id"], status))

    conn.commit()
    conn.close()
    print(f"   ✅ Node states initialized for student {student_id}")


# ─────────────────────────────────────────
# CLI ENTRY POINT
# ─────────────────────────────────────────

def run_extraction():
    """Legacy CLI entry point."""
    pdf_path = "ai_learning_engine/uploads/book.pdf"
    if not os.path.exists(pdf_path):
        print(f"❌ PDF not found: {pdf_path}")
        print("   Place your textbook PDF at the path above and retry.")
        return
    
    result = process_upload(pdf_path)
    print("\nResult:", json.dumps(result, indent=2))


if __name__ == "__main__":
    run_extraction()