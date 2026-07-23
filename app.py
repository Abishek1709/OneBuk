import sys
import codecs

# Force stdout to replace unmappable characters to prevent UnicodeEncodeError in Windows terminals
try:
    sys.stdout.reconfigure(errors='replace')
except AttributeError:
    sys.stdout = codecs.getwriter(sys.stdout.encoding)(sys.stdout.detach(), errors='replace')

from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import os
import json
import time
import sqlite3
from datetime import datetime
from werkzeug.utils import secure_filename

# Import engines
from engine.db import get_connection
from engine.student_initializer import create_student, initialize_student_nodes
from engine.global_memory_queue import get_next_learning_node
from engine.session_planner import plan_learning_session
from engine.adaptive_selector import select_next_question
from engine.update_mastery import update_student_mastery
from engine.unlock_logic import check_and_unlock_dependencies
from engine.student_model import StudentBrainModel
from engine.hardware_bridge import bridge
from engine.simulation_schema import SIMULATION_TASKS
from engine.companion_model import CompanionBrain
from engine.observer_service import observer
from engine.llm_engine import llm_engine

# V2 Engine Imports
from engine.question_framework import question_framework
from engine.activity_engine import activity_engine
from engine.evaluation_engine import evaluation_engine

from MLKgraph.graph_engine.graph_engine import MultiLayerGraph
from MLKgraph.misconceptions.misconception_engine import MisconceptionEngine
from MLKgraph.teaching.teaching_engine import TeachingEngine
from engine.diagnostic_engine import diagnostic_engine
from engine.stimulation_engine.orchestrator import StimulationEngine as NeuralStimulationEngine
from engine.stimulation_engine.schemas import ControllerType, NeuronModelType
from engine.session_memory import SessionMemory

# SS Agent Imports
from ss_agent.ss_agent import SSAgent, DocumentContext
from ss_agent.llm_client import LLMClient
ss_llm_client = LLMClient()

app = Flask(__name__)
app.secret_key = "iaecls_secret_key_offline"
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload
CORS(app)

UPLOAD_FOLDER = "ai_learning_engine/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Global Graph & Engines
graph = MultiLayerGraph()
try:
    # Try loading dynamic graph first (from PDF upload), then fallback to static
    if os.path.exists("DATA/dynamic_graph.json"):
        graph.concepts = json.load(open("DATA/dynamic_graph.json", encoding="utf-8"))
    else:
        graph.concepts = json.load(open("DATA/electric_circuits_graph.json", encoding="utf-8"))
except Exception as e:
    print(f"Warning: Graph load error: {e}")
    try:
        graph.concepts = json.load(open("DATA/electric_circuits_graph.json", encoding="utf-8"))
    except:
        graph.concepts = {}

misconception_engine = MisconceptionEngine(graph)
teaching_engine = TeachingEngine()

# Neural Stimulation Engine (lazy singleton — initialized on first API call)
_stim_engine = None
def get_stim_engine():
    global _stim_engine
    if _stim_engine is None:
        _stim_engine = NeuralStimulationEngine()
    return _stim_engine

# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────

def get_node_data(node_id):
    for subject in graph.concepts:
        for chapter in graph.concepts[subject]:
            for node in graph.concepts[subject][chapter]:
                if node["id"] == node_id:
                    return node
    return None

def reload_graph():
    """Reload graph after PDF processing."""
    global graph, misconception_engine
    try:
        if os.path.exists("DATA/dynamic_graph.json"):
            graph.concepts = json.load(open("DATA/dynamic_graph.json", encoding="utf-8"))
        else:
            graph.concepts = json.load(open("DATA/electric_circuits_graph.json", encoding="utf-8"))
        misconception_engine = MisconceptionEngine(graph)
    except Exception as e:
        print(f"Graph reload error: {e}")

# ─────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

# ─────────────────────────────────────────
# SS AGENT ROUTES
# ─────────────────────────────────────────

@app.route('/ss_agent')
def ss_agent_ui():
    return render_template('ss_agent_index.html')

@app.route('/ss_agent/health')
def ss_agent_health():
    llm_online = ss_llm_client.check_health()
    return jsonify({
        "status": "online",
        "llm_server": "reachable" if llm_online else "offline"
    })

@app.route('/ss_agent/classify', methods=['POST'])
def ss_agent_classify():
    import uuid
    data = request.json
    session_id = data.get('session_id')
    class_level = int(data.get('class_level', 0))
    raw_input = data.get('raw_input', '')
    force_llm = data.get('force_llm', False)

    if not session_id:
        session_id = str(uuid.uuid4())

    doc_data = data.get('doc_context', {})
    doc_context = DocumentContext(
        document_name=doc_data.get('document_name', ''),
        subject=doc_data.get('subject', 'Unknown'),
        chapter=doc_data.get('chapter', ''),
        class_level=int(doc_data.get('class_level', 0)),
        key_topics=doc_data.get('key_topics', [])
    )

    agent = SSAgent(session_id, class_level, context=doc_context)
    result = agent.classify(raw_input, force_llm=force_llm)
    return jsonify(result)

@app.route('/ss_agent/history/<session_id>')
def ss_agent_history(session_id):
    agent = SSAgent(session_id)
    return jsonify(agent.get_session_history())

@app.route('/api/students', methods=['GET'])
def list_students():
    conn = get_connection()
    rows = conn.execute("SELECT student_id, name, total_score, created_at FROM students ORDER BY total_score DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/students/<student_id>', methods=['DELETE'])
def delete_student(student_id):
    try:
        conn = get_connection()
        # Delete from all relevant tables
        conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.execute("DELETE FROM student_node_state WHERE student_id = ?", (student_id,))
        try:
            conn.execute("DELETE FROM session_history WHERE student_id = ?", (student_id,))
        except:
            pass
        # Companion state is in a different DB 
        try:
            k_conn = sqlite3.connect('ai_learning_engine/data/student.db')
            k_conn.execute("DELETE FROM ai_companion_state WHERE student_id = ?", (student_id,))
            k_conn.commit()
            k_conn.close()
        except:
            pass

        conn.commit()
        conn.close()
        
        # Close active session if it matches
        if session.get('student_id') == student_id:
            session.clear()
            
        return jsonify({"status": "success", "message": f"Student {student_id} deleted."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    student_id = data.get('student_id')
    name = data.get('name')

    if not student_id:
        student_id = create_student(name, age=14)
        initialize_student_nodes(student_id)
        check_and_unlock_dependencies(student_id)
    
    session['student_id'] = student_id
    session['name'] = name
    return jsonify({"status": "success", "student_id": student_id, "name": name})

# ─────────────────────────────────────────
# PDF UPLOAD
# ─────────────────────────────────────────

@app.route('/api/upload_pdf', methods=['POST'])
def upload_pdf():
    """Handle PDF textbook upload and trigger the full LLM pipeline."""
    if 'pdf' not in request.files:
        return jsonify({"error": "No PDF file provided"}), 400

    file = request.files['pdf']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith('.pdf'):
        return jsonify({"error": "Only PDF files are accepted"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    try:
        from ai_learning_engine.main import process_upload
        student_id = session.get('student_id')
        result = process_upload(filepath, student_id=student_id)

        if "error" in result:
            return jsonify(result), 400

        # Reload the graph with new data
        reload_graph()

        return jsonify({
            "status": "success",
            "message": f"Extracted {len(result['nodes'])} topics! Ready for planning.",
            "nodes": result["nodes"]
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────
# CACHED BOOKS (Already Processed)
# ─────────────────────────────────────────

@app.route('/api/processed_books', methods=['GET'])
def get_processed_books():
    import glob, json, os
    books = []
    for fp in glob.glob('DATA/cache_*.json'):
        try:
            with open(fp, 'r', encoding='utf-8') as f:
                data = json.load(f)
                cache_id = os.path.basename(fp).replace('cache_', '').replace('.json', '')
                books.append({
                    "id": cache_id,
                    "title": data[0]['title'] if data else "Unknown Document",
                    "chapter_count": len(data)
                })
        except:
            pass
    return jsonify({"status": "success", "books": books})

@app.route('/api/processed_books/<cache_id>', methods=['DELETE'])
def delete_processed_book(cache_id):
    import os
    fp = f"DATA/cache_{cache_id}.json"
    if os.path.exists(fp):
        os.remove(fp)
    return jsonify({"status": "success"})

@app.route('/api/processed_books/<cache_id>', methods=['GET'])
def load_processed_book(cache_id):
    import os, json
    fp = f"DATA/cache_{cache_id}.json"
    if not os.path.exists(fp):
        return jsonify({"error": "Cache not found"}), 404
        
    with open(fp, 'r', encoding='utf-8') as f:
        chapters = json.load(f)
        
    nodes = []
    for i, ch in enumerate(chapters):
        nodes.append({
            "id": f"{cache_id}_chap_{i}",
            "name": ch["title"],
            "chapter": ch["title"],
            "subject": "General",
            "cache_id": cache_id
        })
    return jsonify({"status": "success", "nodes": nodes})

# ═══════════════════════════════════════════
# V2: 5-PHASE LEARNING FLOW
# ═══════════════════════════════════════════

# ─────────────────────────────────────────
# PHASE 1: DISCOVERY DIALOGUE
# ─────────────────────────────────────────

# ─────────────────────────────────────────
# PHASE 1: DISCOVERY DIALOGUE (Upgraded)
# ─────────────────────────────────────────

from engine.conversational_orchestrator import conversational_orchestrator

@app.route('/api/discovery/start', methods=['POST'])
def discovery_start():
    """Begin the adaptive conversational discovery (Phase 1)."""
    data = request.json
    node_ids = data.get('nodes', [])
    
    result = conversational_orchestrator.start_interaction(node_ids)
    
    # Store state in session
    session['discovery_state'] = {
        'node_ids': node_ids,
        'state': result['state'],
        'history': [result['message']],
    }
    
    return jsonify(result)

def check_state_drift(server_bkt: dict, client_bkt: dict) -> bool:
    """
    Returns True if the frontend and backend are out of sync.
    Drift tolerance: 0.05 per node.
    """
    if not client_bkt: return False
    for node in server_bkt:
        server_score = server_bkt.get(node, 0)
        client_score = client_bkt.get(node, 0)
        if abs(server_score - client_score) > 0.05:
            return True
    return False

@app.route('/api/discovery/respond', methods=['POST'])
def discovery_respond():
    """Process student response in adaptive dialogue with Brain Map Sync."""
    data = request.json
    student_answer = data.get('answer', '')
    
    state_meta = session.get('discovery_state', {})
    node_ids = state_meta.get('node_ids', [])
    state_dict = state_meta.get('state', {})
    
    result = conversational_orchestrator.process_step(
        student_answer, state_dict, node_ids,
        concept_graph=graph.concepts
    )
    
    # Update session
    session['discovery_state'] = {
        'node_ids': node_ids,
        'state': result['state'],
        'history': state_meta.get('history', []) + [student_answer, result['message']],
    }
    
    return jsonify({
        "question": result["message"],
        "message": result["message"], # Legacy support
        "active_node": result.get("active_node"),
        "bkt_scores": result.get("bkt_scores"),
        "student_state": result.get("student_state"),
        "connections_to_activate": result.get("connections_to_activate"),
        "phase": result["phase"],
        "state": result["state"],
        "ready": result.get("ready", False),
        "brain_map_update": True
    })

@app.route('/api/brain_map_data', methods=['GET'])
def get_brain_map_data():
    """Returns dynamic node and edge data for the Brain Map D3 visualization, plus TG-NKT enhancements."""
    nodes = []
    edges = []
    
    student_id = session.get('student_id')
    state_meta = session.get('discovery_state', {})
    state_dict = state_meta.get('state', {})
    concept_scores = state_dict.get('concept_scores', {})
    active_concept = state_dict.get('active_concept', '')
    
    # Try fetching real database mastery scores if student is logged in
    db_masteries = {}
    if student_id:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT node_id, M_t, mastery_score, status, lambda_v FROM student_node_state WHERE student_id = ?", (student_id,))
        for r in cursor.fetchall():
            m_t = r["M_t"] if r["M_t"] is not None else (r["mastery_score"] or 20.0)
            db_masteries[r["node_id"]] = {
                "score": m_t / 100.0,
                "status": r["status"],
                "lambda_v": r["lambda_v"] or 0.05
            }
        conn.close()

    # Load dynamic or static concepts
    for subject, chapters in graph.concepts.items():
        for chapter, c_nodes in chapters.items():
            for n in c_nodes:
                nid = n.get("id", n.get("name", "unknown"))
                name = n.get("name", nid)
                
                # Fetch mastery score
                db_data = db_masteries.get(nid, {})
                score = db_data.get("score", concept_scores.get(name, 20.0) / 100.0 if name in concept_scores else 0.2)
                status = db_data.get("status", "LOCKED")
                lambda_v = db_data.get("lambda_v", 0.05)
                
                nodes.append({
                    "id": nid,
                    "name": name,
                    "chapter": chapter,
                    "difficulty": n.get("difficulty", n.get("core_principle", {}).get("difficulty", 3)),
                    "estimated_time": n.get("estimated_time", n.get("core_principle", {}).get("estimated_time", 15)),
                    "bkt_score": score,
                    "status": status,
                    "lambda_v": lambda_v,
                    "importance": n.get("importance", 0.5),
                    "definition": n.get("description", n.get("core_principle", {}).get("scientific_definition", f"Concept from {chapter}")),
                    "is_active": (nid == active_concept or name == active_concept)
                })
                
                # Dependencies
                deps = n.get("dependencies", [])
                if isinstance(deps, list):
                    for dep in deps:
                        edges.append({
                            "source": dep,
                            "target": nid
                        })
                        
    # Run ACSE Alerts
    acse_alerts = []
    if student_id:
        from engine.acse import run_acse
        try:
            alerts = run_acse(student_id)
            acse_alerts = [{
                "concept": a.concept,
                "risk_score": a.risk_score,
                "recommended_action": a.recommended_action
            } for a in alerts]
        except Exception as e:
            print(f"ACSE alerts calculation error: {e}")

    # Generate Linear Path ("My Path")
    # Preserve the natural chapter-by-chapter and node-by-node order instead of alphabetical sort
    my_path = list(nodes)

    # What's Next (top 5 recommended / unlocked nodes)
    whats_next = [n for n in nodes if n["status"] in ("READY", "UNLOCKED", "ACTIVE")][:5]
    if not whats_next:
        whats_next = [n for n in nodes if n["bkt_score"] < 0.8][:5]

    mastered = sum(1 for n in nodes if n["bkt_score"] >= 0.8)
    progress_pct = int((mastered / len(nodes) * 100)) if nodes else 0

    return jsonify({
        "nodes": nodes,
        "edges": edges,
        "session_stats": {
            "mastered": mastered,
            "total": len(nodes),
            "progress_pct": progress_pct,
            "streak": 4, # Mock streak or calculated
            "active_concept": active_concept
        },
        "acse_alerts": acse_alerts,
        "my_path": my_path,
        "whats_next": whats_next
    })

@app.route('/api/discovery/trigger_graph', methods=['POST'])
def trigger_graph():
    """Trigger Phase 2: Dynamic Knowledge Graph Generation."""
    state_meta = session.get('discovery_state', {})
    node_ids = state_meta.get('node_ids', [])
    state_dict = state_meta.get('state', {})
    
    if not node_ids:
        return jsonify({"error": "No topics selected."}), 400
        
    result = conversational_orchestrator.run_graph_pipeline(node_ids, state_dict)
    
    if "error" in result:
        return jsonify(result), 400
        
    # Inject into live graph
    graph.inject_dynamic_data(result['graph'])
    
    # Sync structural memory (reload misconceptions etc)
    reload_graph()
    
    return jsonify({
        "status": "success",
        "message": f"Successfully generated a multi-layer graph for {len(node_ids)} topics.",
        "graph_summary": {
            "concepts": len(result['graph'].get('concepts', {}).get('Dynamic_Subject', {}).get(f"Chapter_{node_ids[0].split('_chap_')[0]}", [])),
            "formulas": len(result['graph'].get('formulas', {})),
            "dependencies": len(result['graph'].get('dependencies', {}))
        }
    })

# ─────────────────────────────────────────
# PHASE 2: KNOWLEDGE PROBE
# ─────────────────────────────────────────

@app.route('/api/probe/generate', methods=['POST'])
def probe_generate():
    """Generate knowledge probe questions (Phase 2)."""
    data = request.json
    node_ids = data.get('nodes', [])
    intent_profile = data.get('profile', {})
    
    questions = question_framework.generate_probe_questions(
        node_ids, intent_profile, count=4
    )
    
    session['probe_state'] = {
        'questions': questions,
        'current_index': 0,
        'results': []
    }
    
    return jsonify({
        "status": "success",
        "questions": questions,
        "total": len(questions)
    })

@app.route('/api/probe/evaluate', methods=['POST'])
def probe_evaluate():
    """Evaluate a probe answer (MCQ or free-text)."""
    data = request.json
    question = data.get('question', {})
    student_answer = data.get('answer', '')
    node_ids = data.get('nodes', [])
    
    q_type = question.get('type', 'FREE_TEXT')
    
    if q_type == 'MCQ':
        # MCQ evaluation
        correct_option = question.get('correct', 'A')
        is_correct = student_answer == correct_option
        result = {
            "score": 100 if is_correct else 20,
            "feedback": question.get('expected_answer', 'Correct!') if is_correct else f"The correct answer was {correct_option}.",
            "mastery_signal": "solid" if is_correct else "weak",
            "key_gaps": [] if is_correct else ["needs_review"],
            "bloom_level": question.get('bloom_level', 'RECALL'),
            "mastery_dimension": question.get('mastery_dimension', 'theory'),
            "correct": is_correct
        }
    else:
        # Free-text evaluation
        topic_context = ""
        try:
            cache_id = node_ids[0].split('_chap_')[0]
            from engine.rag_engine import rag_engine
            conn = get_connection()
            rows = conn.execute(
                "SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?",
                (cache_id,)
            ).fetchall()
            chapter_names = [r[0] for r in rows]
            conn.close()
            if chapter_names:
                chunks = rag_engine.get_topic_summary(cache_id, chapter_names, limit_per_chapter=1)
                topic_context = " ".join([c['chunk_text'][:200] for c in chunks[:2]])
        except:
            pass
            
        result = question_framework.evaluate_free_text(question, student_answer, topic_context)
    
    # Store result in session
    probe_state = session.get('probe_state', {'results': []})
    probe_state['results'].append(result)
    session['probe_state'] = probe_state
    
    return jsonify({"status": "success", "evaluation": result})

# ─────────────────────────────────────────
# PHASE 3: ACTIVITY GENERATION
# ─────────────────────────────────────────

@app.route('/api/activity/generate', methods=['POST'])
def activity_generate():
    """Generate an interactive activity (Phase 3)."""
    data = request.json
    node_ids = data.get('nodes', [])
    intent_profile = data.get('profile', {})
    
    # Get topic names for selection
    topic_names = []
    try:
        cache_id = node_ids[0].split('_chap_')[0]
        conn = get_connection()
        rows = conn.execute(
            "SELECT DISTINCT chapter_name FROM textbook_chunks WHERE cache_id = ?",
            (cache_id,)
        ).fetchall()
        topic_names = [r[0] for r in rows]
        conn.close()
    except:
        topic_names = ["General Topic"]
    
    # Select best activity type
    activity_type = activity_engine.select_activity_type(intent_profile, topic_names)
    
    # Generate the activity
    activity = activity_engine.generate_activity(activity_type, node_ids, intent_profile)
    
    session['current_activity'] = {
        'activity_type': activity_type,
        'expected': activity.get('expected', []),
        'validation_type': activity.get('validation_type', 'selection')
    }
    
    return jsonify({
        "status": "success",
        "activity": activity,
        "activity_type": activity_type
    })

@app.route('/api/activity/submit', methods=['POST'])
def activity_submit():
    """Validate an activity submission (Phase 3)."""
    data = request.json
    submission = data.get('submission', {})
    
    current = session.get('current_activity', {})
    activity_type = current.get('activity_type', 'MYSTERY')
    expected = current.get('expected', [])
    
    # Validate
    is_correct, score, feedback, details = activity_engine.validate_submission(
        activity_type, submission, expected
    )
    
    # Update mastery
    student_id = session.get('student_id')
    node_ids = data.get('nodes', [])
    if student_id and node_ids:
        try:
            # Use the first node for mastery update
            for nid in node_ids:
                update_student_mastery(
                    student_id=student_id,
                    node_id=nid,
                    correct=is_correct,
                    response_time=30.0,
                    difficulty='L3_ACTIVITY',
                    confidence_val=0.7,
                    error_type=None if is_correct else 'activity_incomplete'
                )
        except Exception as e:
            print(f"Activity mastery update error: {e}")
    
    # Sync companion
    try:
        if student_id:
            companion = CompanionBrain(student_id)
            for nid in node_ids[:2]:
                companion.sync_growth(nid, student_correct=is_correct)
    except:
        pass
    
    return jsonify({
        "status": "success",
        "correct": is_correct,
        "score": score,
        "feedback": feedback,
        "details": details
    })

# ─────────────────────────────────────────
# PHASE 5: MASTERY EVALUATION
# ─────────────────────────────────────────

@app.route('/api/evaluate/generate', methods=['POST'])
def evaluate_generate():
    """Generate post-activity evaluation questions (Phase 5)."""
    data = request.json
    node_ids = data.get('nodes', [])
    intent_profile = data.get('profile', {})
    activity_results = data.get('activity_results', None)
    
    result = evaluation_engine.generate_evaluation(
        node_ids, intent_profile, activity_results
    )
    
    session['eval_state'] = {
        'questions': result['questions'],
        'current_index': 0,
        'results': [],
        'node_ids': node_ids,
        'profile': intent_profile
    }
    
    return jsonify(result)

@app.route('/api/evaluate/submit', methods=['POST'])
def evaluate_submit():
    """Submit an evaluation answer and get scoring."""
    data = request.json
    question = data.get('question', {})
    student_answer = data.get('answer', '')
    
    eval_state = session.get('eval_state', {})
    node_ids = eval_state.get('node_ids', [])
    
    # Evaluate the answer
    result = evaluation_engine.evaluate_answer(question, student_answer, node_ids)
    
    # Store result
    eval_state['results'].append(result)
    eval_state['current_index'] = eval_state.get('current_index', 0) + 1
    session['eval_state'] = eval_state
    
    # Check if all questions answered
    total_questions = len(eval_state.get('questions', []))
    is_complete = eval_state['current_index'] >= total_questions
    
    response = {
        "status": "success",
        "evaluation": result,
        "is_complete": is_complete,
        "progress": f"{eval_state['current_index']}/{total_questions}"
    }
    
    if is_complete:
        # Generate final report
        mastery_deltas = evaluation_engine.compute_session_mastery(eval_state['results'])
        intent_profile = eval_state.get('profile', {})
        report = evaluation_engine.generate_report(
            eval_state['results'], mastery_deltas, intent_profile
        )
        response['report'] = report
        response['mastery_deltas'] = mastery_deltas
        
        # Update student mastery in DB
        student_id = session.get('student_id')
        if student_id:
            try:
                overall_delta = mastery_deltas.get('overall', 0)
                is_positive = overall_delta > 0
                for nid in node_ids:
                    update_student_mastery(
                        student_id=student_id,
                        node_id=nid,
                        correct=is_positive,
                        response_time=20.0,
                        difficulty='L3_EVAL',
                        confidence_val=0.6 + (overall_delta / 100),
                        error_type=None if is_positive else 'evaluation_gaps'
                    )
            except Exception as e:
                print(f"Evaluation mastery update error: {e}")
    
    return jsonify(response)

# ─────────────────────────────────────────
# LEGACY: BUILD PATH (still used for graph generation)
# ─────────────────────────────────────────

@app.route('/api/build_path', methods=['POST'])
def build_path():
    """Takes selected topics from UI, calls LLM, and builds learning session."""
    data = request.json
    selected_nodes = data.get('nodes', [])
    alignment_context = data.get('alignment_context', [])
    student_id = session.get('student_id')
    
    if not selected_nodes:
        return jsonify({"error": "No topics selected"}), 400
        
    try:
        from ai_learning_engine.main import generate_learning_plan
        result = generate_learning_plan(selected_nodes, student_id=student_id, alignment_context=alignment_context)
        if "error" in result:
            return jsonify(result), 400
            
        # Re-initialize dependencies to unlock first nodes
        from engine.unlock_logic import check_and_unlock_dependencies
        check_and_unlock_dependencies(student_id)
        
        # Sync structural memory
        reload_graph()
        
        return jsonify({
            "status": "success",
            "message": f"Architected a {result['nodes_processed']}-topic path for your goal: {alignment_context[0] if alignment_context else 'General Mastery'}.",
            "requires_diagnostic": True
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────
# LEGACY: ALIGNMENT (kept for backward compat)
# ─────────────────────────────────────────

@app.route('/api/align_student', methods=['POST'])
def align_student():
    """Generates the next question in the alignment dialogue."""
    data = request.json
    turn = data.get('turn', 1)
    context = data.get('context', [])
    node_ids = data.get('nodes', [])
    
    from engine.alignment_engine import alignment_engine
    question = alignment_engine.generate_next_question(turn, context, node_ids)
    return jsonify({"question": question})

# ─────────────────────────────────────────
# LEGACY: DIAGNOSTIC (kept for backward compat)
# ─────────────────────────────────────────

@app.route('/api/diagnostic_questions', methods=['POST'])
def get_diagnostic_questions():
    """Generates 2 conceptual questions to evaluate current state."""
    data = request.json
    node_ids = data.get('nodes', [])
    alignment_context = data.get('alignment_context', [])
    
    questions = diagnostic_engine.generate_diagnostic_questions(node_ids, alignment_context)
    return jsonify({"status": "success", "questions": questions})

@app.route('/api/submit_diagnostic', methods=['POST'])
def submit_diagnostic():
    """Evaluate diagnostic answers and update initial mastery scores."""
    data = request.json
    answers = data.get('answers', [])
    student_id = session.get('student_id')
    
    conn = get_connection()
    conn.execute("""
        UPDATE student_node_state 
        SET mastery_score = mastery_score + 10.0 
        WHERE student_id = ? AND mastery_score < 20.0
    """, (student_id,))
    conn.commit()
    conn.close()
    
    return jsonify({"status": "success", "message": "Diagnostic Sync Complete. Knowledge baselines established."})

@app.route('/api/reset_lab', methods=['POST'])
def reset_lab():
    """Wipes the current laboratory context (dynamic graph + student progress)."""
    student_id = session.get('student_id')
    if not student_id:
        return jsonify({"error": "No active explorer"}), 401
    
    try:
        # 1. Clear JSON Graph
        if os.path.exists("DATA/dynamic_graph.json"):
            os.remove("DATA/dynamic_graph.json")
            
        # 2. Clear Student Progress from DB
        conn = get_connection()
        conn.execute("DELETE FROM student_node_state WHERE student_id = ?", (student_id,))
        conn.commit()
        conn.close()
        
        # 3. Reload Graph (Sync memory)
        reload_graph()
        
        return jsonify({"status": "success", "message": "Laboratory context purged. You can now start fresh."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─────────────────────────────────────────
# LLM STATUS
# ─────────────────────────────────────────

@app.route('/api/llm_status', methods=['GET'])
def llm_status():
    """Check if the LLM model is available."""
    return jsonify({
        "available": llm_engine.is_available(),
        "model": "Gemma 3 1B"
    })

# ─────────────────────────────────────────
# MASTERY & SESSION
# ─────────────────────────────────────────

@app.route('/api/mastery', methods=['GET'])
def get_mastery():
    student_id = session.get('student_id')
    if not student_id:
        return jsonify({"error": "Unauthorized"}), 401

    # Only show nodes from the currently active graph
    current_node_ids = set()
    if hasattr(graph, 'concepts'):
        for subject in graph.concepts:
            for chapter in graph.concepts[subject]:
                for node in graph.concepts[subject][chapter]:
                    current_node_ids.add(node["id"])

    conn = get_connection()
    rows = conn.execute("""
        SELECT sns.node_id, n.name, sns.mastery_score, sns.status, sns.attempts
        FROM student_node_state sns
        JOIN nodes n ON sns.node_id = n.node_id
        WHERE sns.student_id = ?
        ORDER BY sns.node_id
    """, (student_id,)).fetchall()
    
    student_info = conn.execute("SELECT total_score FROM students WHERE student_id = ?", (student_id,)).fetchone()
    conn.close()
    
    filtered_rows = [dict(r) for r in rows if not current_node_ids or dict(r)['node_id'] in current_node_ids]
    
    return jsonify({
        "mastery": filtered_rows,
        "total_score": student_info["total_score"] if student_info else 0
    })

@app.route('/api/start_session', methods=['POST'])
def start_session():
    try:
        student_id = session.get('student_id')
        if not student_id:
            return jsonify({"error": "Unauthorized"}), 401
        
        check_and_unlock_dependencies(student_id)
        plan = plan_learning_session(student_id)
        
        enriched_plan = []
        for step in plan:
            node_id = step["node"]
            data = get_node_data(node_id)
            enriched_plan.append({
                "node_id": node_id,
                "name": data["name"] if data else node_id,
                "type": step["type"],
                "data": data
            })
        
        session['current_session'] = enriched_plan
        session['session_index'] = 0
        session['used_questions'] = []
        
        return jsonify(enriched_plan)
    except Exception as e:
        print("🔥 START SESSION ERROR:", e)
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/next_step', methods=['GET'])
def next_step():
    session_plan = session.get('current_session')
    index = session.get('session_index', 0)
    student_id = session.get('student_id')

    if not session_plan or index >= len(session_plan):
        return jsonify({"status": "complete"})

    step = session_plan[index]
    node_id = step["node_id"]
    task_type = step.get("type", "PRACTICE")

    # Get student mastery for this node
    conn = get_connection()
    mastery_row = conn.execute("SELECT mastery_score FROM student_node_state WHERE student_id = ? AND node_id = ?", (student_id, node_id)).fetchone()
    conn.close()
    
    mastery = mastery_row["mastery_score"] if mastery_row else 0

    # Check for simulation task
    if mastery >= 85 or task_type in ["MASTERED", "CHALLENGE"]:
        sim_task = _get_simulation_task(node_id)
        if sim_task:
            session['session_index'] = index + 1
            return jsonify({
                "status": "active",
                "step": {**step, "type": "SIMULATION_TASK"},
                "simulation": sim_task,
                "index": index,
                "total": len(session_plan)
            })

    # MCQ mode: Fetch question
    k_conn = sqlite3.connect('ai_learning_engine/data/knowledge.db')
    k_conn.row_factory = sqlite3.Row
    
    used = session.get('used_questions', [])
    used_str = ",".join([str(i) for i in used]) if used else "0"
    
    q_row = k_conn.execute(f"""
        SELECT id, question_text, option_a, option_b, option_c, option_d, correct_option, 
               mistake_a, mistake_b, mistake_c, mistake_d, answer_desc, difficulty
        FROM questions 
        WHERE node_id = ? AND id NOT IN ({used_str})
        ORDER BY RANDOM() LIMIT 1
    """, (node_id,)).fetchone()

    k_conn.close()

    if not q_row:
        # No more questions, skip to next step
        session['session_index'] = index + 1
        return next_step()

    question = {
        "question_id": q_row["id"],
        "question_text": q_row["question_text"],
        "options": {
            "A": q_row["option_a"],
            "B": q_row["option_b"],
            "C": q_row["option_c"],
            "D": q_row["option_d"]
        },
        "mistakes": {
            "A": q_row["mistake_a"],
            "B": q_row["mistake_b"],
            "C": q_row["mistake_c"],
            "D": q_row["mistake_d"]
        },
        "correct_option": q_row["correct_option"],
        "answer_explanation": q_row["answer_desc"],
        "difficulty": q_row["difficulty"],
        "node_id": node_id
    }
    
    session['session_index'] = index + 1
    
    used = session.get('used_questions', [])
    used.append(q_row["id"])
    session['used_questions'] = used

    # Get node concept data for explanation
    node_data = get_node_data(node_id)
    concept_info = None
    if node_data:
        concept_info = {
            "name": node_data.get("name", ""),
            "definition": node_data.get("core_principle", {}).get("scientific_definition", ""),
            "formula": node_data.get("formula", {}).get("primary", ""),
            "why_it_matters": node_data.get("core_principle", {}).get("why_it_matters", "")
        }

    return jsonify({
        "status": "active",
        "step": step,
        "question": question,
        "concept": concept_info,
        "index": index,
        "total": len(session_plan)
    })


def _get_simulation_task(node_id):
    """Get simulation task from DB or hardcoded schema."""
    # Try dynamic DB first
    try:
        k_conn = sqlite3.connect('ai_learning_engine/data/knowledge.db')
        k_conn.row_factory = sqlite3.Row
        row = k_conn.execute("SELECT * FROM simulation_tasks WHERE node_id = ? LIMIT 1", (node_id,)).fetchone()
        k_conn.close()
        if row:
            return {
                "type": "SIMULATION",
                "node_id": node_id,
                "description": row["description"],
                "simulation_type": row["simulation_type"],
                "target_label": row["target_label"],
                "target_value": row["target_value"],
                "tolerance": row["tolerance"],
                "components": json.loads(row["components_json"]) if row["components_json"] else [],
                "hint": row["hint"]
            }
    except Exception:
        pass

    # Fallback to hardcoded
    sim_task = SIMULATION_TASKS.get(node_id)
    if sim_task:
        import dataclasses
        return dataclasses.asdict(sim_task)

    # Generic fallback
    return {
        "type": "SIMULATION",
        "node_id": node_id,
        "description": f"Experiment: Explore and verify the concept of {node_id}.",
        "simulation_type": "PARAMETER_LAB",
        "target_label": "Target Value",
        "target_value": 1.0,
        "tolerance": 0.1,
        "components": [
            {"id": "C1", "type": "Variable", "label": "Parameter A", "value": 5.0, "unit": "", "icon": "🔧"},
            {"id": "C2", "type": "Variable", "label": "Parameter B", "value": 10.0, "unit": "", "icon": "📊"}
        ],
        "hint": "Try adjusting the parameters to reach the target."
    }


# ─────────────────────────────────────────
# ANSWER SUBMISSION
# ─────────────────────────────────────────

@app.route('/api/submit_answer', methods=['POST'])
def submit_answer():
    data = request.json
    student_id = session.get('student_id')
    node_id = data.get('node_id')
    selected_option = data.get('selected_option')
    correct_option = data.get('correct_option')
    difficulty = data.get('difficulty', 'L1')
    specific_mistake = data.get('specific_mistake', 'concept_confusion')
    
    correct = (selected_option == correct_option)
    
    node_data = get_node_data(node_id)
    node_name = node_data["name"] if node_data else node_id
    
    student_answer_hint = specific_mistake if not correct else "Correct"

    analysis = misconception_engine.analyze(
        student_id=str(student_id),
        concept=node_name,
        student_answer=student_answer_hint, 
        is_correct=correct,
        specific_mistake=specific_mistake if not correct else None
    )
    
    analysis["response_time"] = 10.0
    response_data = teaching_engine.generate_response(analysis, str(student_id))
    feedback_text = response_data.get("text", "")
    
    # Student Brain Model Integration
    brain = StudentBrainModel(student_id)
    traversal_jump = None
    
    if not correct and specific_mistake:
        brain.update_micro_skill(node_id, specific_mistake)
        traversal_jump = brain.check_for_traversal_jump(node_id, specific_mistake)
        
    if traversal_jump:
        target_node = traversal_jump["target_node"]
        reason = traversal_jump["reason"]
        
        current_session = session.get('current_session', [])
        idx = session.get('session_index', 0)
        
        target_data = get_node_data(target_node)
        new_step = {
            "node_id": target_node,
            "name": target_data["name"] if target_data else target_node,
            "type": "ERROR_DRIVEN_MICRO_LESSON",
            "data": target_data
        }
        
        current_session.insert(idx, new_step)
        session['current_session'] = current_session
        
        feedback_text = f"🛑 AI GUIDANCE: {reason}\n\n{feedback_text}\n\nLet's pivot and review {new_step['name']} before continuing."

    # Update Mastery
    score_change = update_student_mastery(
        student_id=student_id,
        node_id=node_id,
        correct=correct,
        response_time=10.0,
        difficulty=difficulty,
        confidence_val=0.6,
        error_type=specific_mistake if not correct else None
    )
    
    # Sync companion growth
    try:
        companion = CompanionBrain(student_id)
        companion.sync_growth(node_id, student_correct=correct, doubt_resolved=False)
    except Exception:
        pass
    
    return jsonify({
        "correct": correct,
        "score_change": score_change,
        "feedback": feedback_text,
        "analysis": analysis,
        "traversal": traversal_jump
    })

# ─────────────────────────────────────────
# SIMULATION SUBMISSION
# ─────────────────────────────────────────

@app.route('/api/submit_simulation', methods=['POST'])
def submit_simulation():
    """Handles experiment submission."""
    data = request.json
    student_id = session.get('student_id')
    node_id = data.get('node_id')
    target_value = float(data.get('target_value', 0.5))
    components = data.get('components', [])
    prediction = data.get('prediction', 0)
    
    from engine.simulation_engine import SimulationEngine
    from engine.simulation_diagnostics import SimulationDiagnostics
    
    sim_engine = SimulationEngine()
    diag_engine = SimulationDiagnostics()
    
    results = sim_engine.compute_circuit(components)
    diag_data = diag_engine.diagnose(results, target_value)
    correct = diag_data["is_correct"]
    error_tag = diag_data["error_tag"]
    feedback_text = diag_data["feedback"]

    score_change = update_student_mastery(
        student_id=student_id,
        node_id=node_id,
        correct=correct,
        response_time=45.0,
        difficulty='L4_SIMULATION',
        confidence_val=0.9,
        error_type=error_tag if not correct else None
    )
    
    try:
        companion = CompanionBrain(student_id)
        companion.sync_growth(node_id, student_correct=correct, doubt_resolved=False)
    except Exception:
        pass

    return jsonify({
        "correct": correct,
        "score_change": score_change,
        "feedback": feedback_text,
        "actual_value": results.get('current', 0),
        "target_value": target_value
    })

# ─────────────────────────────────────────
# COMPANION & HARDWARE
# ─────────────────────────────────────────

@app.route('/api/hardware_status', methods=['GET'])
def hardware_status():
    return jsonify({
        "mode": bridge.mode,
        "is_rpi": bridge.mode == "PHYSICAL"
    })

@app.route('/api/clarify_doubt', methods=['POST'])
def clarify_doubt():
    """AI companion co-learner discussion — uses LLM if available."""
    data = request.json
    student_id = session.get('student_id')
    node_id = data.get('node_id', 'GLOBAL')
    student_query = data.get('query', '')
    
    # Get node context
    node_data = get_node_data(node_id)
    topic_name = node_data["name"] if node_data else node_id
    definition = node_data.get("core_principle", {}).get("scientific_definition", "") if node_data else ""
    
    # Get companion mastery
    companion = CompanionBrain(student_id)
    mastery = companion.get_ai_mastery_for_node(node_id)
    mastery_pct = int(mastery * 100)
    
    # Try LLM response
    response_text = None
    if llm_engine.is_available():
        response_text = llm_engine.discuss_as_companion(topic_name, definition, mastery_pct, student_query)
    
    if not response_text:
        # Fallback
        response_text = f"Hmm, I'm still learning about {topic_name} too! I think the key idea is about {definition[:100]}... What do you think? Should we try an experiment to test our understanding?"
    
    companion.sync_growth(node_id, student_correct=False, doubt_resolved=True)
    
    mood = "🤔 Co-Explorer" if mastery_pct < 50 else "🤝 Learning Partner"
    
    return jsonify({
        "text": response_text,
        "mood": mood
    })

@app.route('/api/ai_reflect', methods=['GET'])
def ai_reflect():
    student_id = session.get('student_id')
    node_id = request.args.get('node_id', 'GLOBAL')
    
    if not student_id:
        return jsonify({"error": "Unauthorized"}), 401

    companion = CompanionBrain(student_id)
    mastery = companion.get_ai_mastery_for_node(node_id)
    
    events = observer.get_events()
    thought = "I'm still processing what we've learned. Let's keep exploring together!"
    mood = companion.get_companion_mood()
    
    if events:
        last_event = events[-1]
        thought = f"I just noticed something! {last_event['msg']}. Let me think about how this connects to our studies."
        mood = "⚡ Alert & curious"

    return jsonify({
        "mastery": mastery,
        "mood": mood,
        "thought": thought
    })
@app.route('/knowledge_inspector')
def knowledge_inspector():
    """
    Knowledge Synthesis Inspector.
    Visualizes the consolidated, canonical knowledge graph and dynamic misconceptions.
    """
    return render_template('knowledge_inspector.html')

@app.route('/api/dynamic_graph')
def get_dynamic_graph():
    """Returns the full synthesized knowledge structure for visualization."""
    # Concepts from MultiLayerGraph (including dynamic injections)
    concepts = graph.concepts
    
    # Dependencies and Formulas
    dependencies = graph.dependencies
    formulas = graph.formulas
    
    # Dynamic Misconceptions (Learned from student history)
    dynamic_misconceptions = {}
    if os.path.exists("DATA/dynamic_misconceptions.json"):
        try:
            with open("DATA/dynamic_misconceptions.json", "r", encoding="utf-8") as f:
                dynamic_misconceptions = json.load(f)
        except:
            pass
            
    return jsonify({
        "concepts": concepts,
        "dependencies": dependencies,
        "formulas": formulas,
        "dynamic_misconceptions": dynamic_misconceptions
    })

@app.route('/brain_map')
def brain_map():
    """Live Concept Brain Map visualization."""
    return render_template('brain_map.html')

# ─────────────────────────────────────────
# NEURAL STIMULATION ENGINE API
# ─────────────────────────────────────────

@app.route('/api/stimulation/models', methods=['GET'])
def stimulation_models():
    """List available neural models and controllers for the UI."""
    return jsonify({
        "models": [m.value for m in NeuronModelType],
        "controllers": [c.value for c in ControllerType],
        "defaults": {
            "model": NeuronModelType.IZHIKEVICH.value,
            "controller": ControllerType.PID.value,
            "duration_ms": 500.0,
            "dt_ms": 0.05,
            "baseline_current": 10.0,
            "target_setpoint": 0.5,
        }
    })

@app.route('/api/stimulation/run', methods=['POST'])
def stimulation_run():
    """Run a neural stimulation simulation on demand."""
    data = request.json or {}
    model_type = data.get('model', NeuronModelType.IZHIKEVICH.value)
    controller_type = data.get('controller', ControllerType.PID.value)
    duration_ms = float(data.get('duration_ms', 500))
    dt_ms = float(data.get('dt_ms', 0.05))
    baseline_current = float(data.get('baseline_current', 10.0))
    target_setpoint = float(data.get('target_setpoint', 0.5))
    concept_name = data.get('concept', '')  # which brain-map concept triggered this

    # Clamp duration for safety (max 5 seconds of sim time)
    duration_ms = min(duration_ms, 5000.0)
    dt_ms = max(dt_ms, 0.01)

    try:
        engine = get_stim_engine()
        results = engine.run_simulation(
            duration_ms=duration_ms,
            dt_ms=dt_ms,
            controller_type=controller_type,
            model_type=model_type,
            target_setpoint=target_setpoint,
            baseline_current=baseline_current,
        )

        # Downsample voltage trace for JSON (max 2000 points)
        t_arr = results['t'].tolist()
        v_arr = results['V'].tolist()
        u_arr = results['u'].tolist()
        total = len(t_arr)
        stride = max(1, total // 2000)
        t_down = t_arr[::stride]
        v_down = v_arr[::stride]
        u_down = u_arr[::stride]

        return jsonify({
            "status": "success",
            "concept": concept_name,
            "trace": {
                "t": t_down,
                "V": v_down,
                "u": u_down,
            },
            "spike_count": results['spike_count'],
            "duration_ms": results['duration_ms'],
            "model": results['model_type'],
            "controller": results['controller_type'],
            "final_biomarkers": results['final_biomarkers'],
            "biomarker_history": results['biomarker_history'][:100],  # cap for payload size
            "safety": {
                "total_events": results['safety_events'],
                "failures": results['safety_failures'],
            },
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/api/stimulation/status', methods=['GET'])
def stimulation_status():
    """Get current stimulation engine state and safety status."""
    try:
        engine = get_stim_engine()
        state = engine.get_state()
        safety = engine.get_safety_status()
        return jsonify({
            "system_state": state.system_state.value,
            "biomarkers": state.biomarkers,
            "safety_flags": state.safety_flags,
            "safety_status": safety,
            "streams": engine.get_stream_names(),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/bkt_scores')
def get_bkt_scores():
    """Returns real-time BKT scores for the brain map."""
    student_id = request.args.get('student_id') or session.get('student_id')
    if not student_id:
        return jsonify({})
        
    conn = get_connection()
    cursor = conn.cursor()
    
    # We fetch effective mastery (p_learned * memory_stability)
    cursor.execute("""
        SELECT node_id, p_learned, memory_stability 
        FROM student_node_state 
        WHERE student_id = ?
    """, (student_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    scores = {}
    for node_id, p_learned, memory_stability in rows:
        # Effective mastery 0.0 - 1.0
        scores[node_id] = p_learned * (memory_stability or 1.0)
        
    return jsonify(scores)

if __name__ == '__main__':
    observer.start()
    app.run(debug=True, port=5000)
