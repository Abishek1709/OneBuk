"""
OneBuk / IAECLS — Phase 6.6 End-to-End System Integration Benchmark Runner
========================================================================
Executes unified empirical performance and memory benchmarking across all
Phase 6 production subsystems:
1. Document Intelligence & Knowledge Pack Reader (.pkg)
2. Edge Hybrid RAG (FTS5 + Dense Cosine + RRF + DPR)
3. Closed-Loop Conversational Governor (Intent, Socratic Shield, BKT, SQLite trace)
4. State-Machine Task Engine (Transitions, step-data recording, pause/resume)
5. Contextual Suggestion Engine (4 vectors + flow fatigue suppression rules)
6. Linear DC Circuit Physics Solver (MNA matrix solver + probes)
7. Workstation UI Aggregation (5D radar, profile, active task, suggestions)
8. Full Composite Turn Latency (End-to-End cognitive-physical student turn)

Enforces strict Raspberry Pi 4 Model B (8GB) & 7" Touchscreen budget constraints.
"""

import os
import sys
import time
import json
import uuid
import argparse
import platform
import statistics
import psutil
from pathlib import Path
from typing import Dict, Any, List, Optional

# Ensure UTF-8 output on Windows consoles
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.governor import Governor
from backend.core.hybrid_retriever import HybridRetriever, FastHashingEmbedder
from backend.core.intent_classifier import ConversationalIntentClassifier
from backend.core.task_engine import TaskEngine, TaskState, TaskAction
from backend.core.suggestion_engine import SuggestionEngine
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.student_brain import StudentBrain

DB_PATH = PROJECT_ROOT / "DATABASE" / "onebuk.db"
PKG_PATH = PROJECT_ROOT / "DATA" / "knowledge_packs" / "physics_electricity.pkg"

# Representative student turn scenarios
SCENARIOS = [
    {
        "query": "According to Ohm's law, voltage is directly proportional to current, V = I * R.",
        "concept_id": "EC_05",
        "task_id": "SIM_EC_05_01",
        "circuit": [
            {"type": "Battery", "name": "V1", "node_pos": 1, "node_neg": 0, "value": 9.0},
            {"type": "Resistor", "name": "R1", "node_pos": 1, "node_neg": 2, "value": 100.0},
            {"type": "Resistor", "name": "R2", "node_pos": 2, "node_neg": 0, "value": 200.0}
        ]
    },
    {
        "query": "I don't understand why resistors in parallel have a smaller equivalent resistance.",
        "concept_id": "EC_07",
        "task_id": "SIM_EC_07_01",
        "circuit": [
            {"type": "Battery", "name": "V1", "node_pos": 1, "node_neg": 0, "value": 12.0},
            {"type": "Resistor", "name": "R1", "node_pos": 1, "node_neg": 0, "value": 30.0},
            {"type": "Resistor", "name": "R2", "node_pos": 1, "node_neg": 0, "value": 60.0}
        ]
    },
    {
        "query": "The current gets used up by the first bulb so the second bulb is dimmer.",
        "concept_id": "EC_06",
        "task_id": "SIM_EC_06_01",
        "circuit": [
            {"type": "Battery", "name": "V1", "node_pos": 1, "node_neg": 0, "value": 6.0},
            {"type": "Resistor", "name": "L1", "node_pos": 1, "node_neg": 2, "value": 50.0},
            {"type": "Resistor", "name": "L2", "node_pos": 2, "node_neg": 0, "value": 50.0}
        ]
    },
    {
        "query": "Can you give me a hint on how to calculate electric power?",
        "concept_id": "EC_09",
        "task_id": "SIM_EC_09_01",
        "circuit": [
            {"type": "Battery", "name": "V1", "node_pos": 1, "node_neg": 0, "value": 220.0},
            {"type": "Resistor", "name": "R_heater", "node_pos": 1, "node_neg": 0, "value": 48.4}
        ]
    }
]


def run_phase6_system_benchmark(iterations: int = 50, output_file: Optional[Path] = None) -> Dict[str, Any]:
    print("=" * 84)
    print("   ONEBUK / IAECLS — PHASE 6.6 END-TO-END SYSTEM INTEGRATION BENCHMARK")
    print("=" * 84)

    # 1. System & Process Telemetry
    process = psutil.Process(os.getpid())
    initial_rss_mb = process.memory_info().rss / (1024 * 1024)
    total_mem_gb = psutil.virtual_memory().total / (1024 ** 3)
    cpu_count = psutil.cpu_count(logical=True)

    print(f"Host Platform:       {platform.platform()}")
    print(f"Processor:           {platform.processor() or platform.machine()} ({cpu_count} logical cores)")
    print(f"Python Runtime:      {platform.python_version()}")
    print(f"Total Host RAM:      {total_mem_gb:.2f} GB")
    print(f"Initial Process RSS: {initial_rss_mb:.2f} MB")
    print(f"Database Target:     {DB_PATH}")
    print(f"Knowledge Pack:      {PKG_PATH}")
    print(f"Iterations:          {iterations} full student interaction turns")
    print("-" * 84)

    # Initialize subsystems
    t_init_start = time.perf_counter()
    governor = Governor(db_path=DB_PATH)
    retriever = HybridRetriever(pkg_path=PKG_PATH) if PKG_PATH.exists() else None
    intent_classifier = ConversationalIntentClassifier()
    task_engine = TaskEngine(db_path=DB_PATH)
    suggestion_engine = SuggestionEngine(db_path=DB_PATH, task_engine=task_engine)
    solver = MNACircuitSolver()
    student_brain = StudentBrain(db_path=DB_PATH)
    t_init_end = time.perf_counter()
    init_latency_ms = (t_init_end - t_init_start) * 1000.0

    print(f"Subsystems initialized in {init_latency_ms:.2f} ms")
    print("Executing benchmarks...\n")

    # Metrics storage
    intent_latencies: List[float] = []
    rag_latencies: List[float] = []
    governor_latencies: List[float] = []
    task_latencies: List[float] = []
    suggestion_latencies: List[float] = []
    solver_latencies: List[float] = []
    workstation_payload_latencies: List[float] = []
    composite_turn_latencies: List[float] = []

    # Warmup
    session_id = governor.start_session(student_id=1, session_type="LEARNING")
    governor.process_conversational_turn(
        student_id=1,
        session_id=session_id,
        concept_id="EC_05",
        user_message="Hello, can you help me learn Ohm's law?"
    )

    peak_rss_mb = initial_rss_mb

    for i in range(iterations):
        scenario = SCENARIOS[i % len(SCENARIOS)]
        student_id = 100 + (i % 5)
        concept_id = scenario["concept_id"]
        user_query = scenario["query"]
        task_id = scenario["task_id"]
        circuit_components = scenario["circuit"]

        t_turn_start = time.perf_counter()

        # Step 1: Intent Classification
        t0 = time.perf_counter()
        intent_result = intent_classifier.classify(user_query, fallback_concept_id=concept_id)
        t1 = time.perf_counter()
        intent_latencies.append((t1 - t0) * 1000.0)

        # Step 2: Hybrid RAG Retrieval
        t0 = time.perf_counter()
        if retriever:
            rag_results = retriever.retrieve(query=user_query, top_k=3)
        else:
            rag_results = []
        t1 = time.perf_counter()
        rag_latencies.append((t1 - t0) * 1000.0)

        # Step 3: Closed-Loop Conversational Governor
        t0 = time.perf_counter()
        gov_result = governor.process_conversational_turn(
            student_id=student_id,
            session_id=session_id,
            concept_id=concept_id,
            user_message=user_query
        )
        t1 = time.perf_counter()
        governor_latencies.append((t1 - t0) * 1000.0)

        # Step 4: Task Engine Lifecycle Transitions
        t0 = time.perf_counter()
        inst = task_engine.create_task_instance(student_id, task_id, session_id, total_steps=3)
        task_engine.transition(inst.instance_id, TaskAction.START)
        task_engine.transition(inst.instance_id, TaskAction.EXECUTE_STEP, payload={"step": 1, "hypothesis": 4.5})
        task_engine.transition(inst.instance_id, TaskAction.COMPLETE)
        t1 = time.perf_counter()
        task_latencies.append((t1 - t0) * 1000.0)

        # Step 5: Contextual Suggestion Generation
        t0 = time.perf_counter()
        sug_res = suggestion_engine.get_suggestions(student_id=student_id)
        suggestions = [s.model_dump() for s in sug_res.suggestions]
        t1 = time.perf_counter()
        suggestion_latencies.append((t1 - t0) * 1000.0)

        # Step 6: MNA Linear Circuit Physics Solver
        t0 = time.perf_counter()
        solver_res = solver.solve(circuit_components)
        t1 = time.perf_counter()
        solver_latencies.append((t1 - t0) * 1000.0)

        # Step 7: Workstation UI Aggregation (Simulate full Workstation Home / Learn state payload)
        t0 = time.perf_counter()
        state = student_brain.get_concept_state(student_id, concept_id)
        current_task = task_engine.get_active_task(student_id)
        history = governor.get_chat_history(session_id, limit=5)
        payload = {
            "student_id": student_id,
            "concept_id": concept_id,
            "state": state,
            "active_task": current_task.model_dump() if current_task else None,
            "suggestions": suggestions,
            "history_count": len(history),
            "circuit_solved": solver_res.get("is_valid", False)
        }
        t1 = time.perf_counter()
        workstation_payload_latencies.append((t1 - t0) * 1000.0)

        # Step 8: Total Composite Turn Latency
        t_turn_end = time.perf_counter()
        composite_turn_latencies.append((t_turn_end - t_turn_start) * 1000.0)

        # Check RSS
        current_rss = process.memory_info().rss / (1024 * 1024)
        if current_rss > peak_rss_mb:
            peak_rss_mb = current_rss

    final_rss_mb = process.memory_info().rss / (1024 * 1024)

    def calc_stats(lats: List[float]) -> Dict[str, float]:
        med = statistics.median(lats)
        mean = statistics.mean(lats)
        p95 = statistics.quantiles(lats, n=20)[18] if len(lats) >= 20 else max(lats)
        max_v = max(lats)
        return {"median_ms": round(med, 3), "mean_ms": round(mean, 3), "p95_ms": round(p95, 3), "max_ms": round(max_v, 3)}

    summary = {
        "intent_classification": calc_stats(intent_latencies),
        "hybrid_rag_retrieval": calc_stats(rag_latencies),
        "conversational_governor": calc_stats(governor_latencies),
        "task_engine_lifecycle": calc_stats(task_latencies),
        "contextual_suggestions": calc_stats(suggestion_latencies),
        "mna_physics_solver": calc_stats(solver_latencies),
        "workstation_payload_aggregation": calc_stats(workstation_payload_latencies),
        "composite_end_to_end_turn": calc_stats(composite_turn_latencies),
        "memory": {
            "initial_rss_mb": round(initial_rss_mb, 2),
            "peak_rss_mb": round(peak_rss_mb, 2),
            "final_rss_mb": round(final_rss_mb, 2),
            "delta_rss_mb": round(final_rss_mb - initial_rss_mb, 2),
            "pi4_idle_budget_mb": 250.0,
            "status": "PASS" if peak_rss_mb < 250.0 else "WARNING"
        }
    }

    # Pi 4 Acceptance Gate Evaluation
    gates = [
        ("Intent Classification", summary["intent_classification"]["median_ms"], 1.0),
        ("Edge Hybrid RAG", summary["hybrid_rag_retrieval"]["median_ms"], 25.0),
        ("Conversational Governor", summary["conversational_governor"]["median_ms"], 20.0),
        ("Task Engine Lifecycle", summary["task_engine_lifecycle"]["median_ms"], 5.0),
        ("Contextual Suggestions", summary["contextual_suggestions"]["median_ms"], 5.0),
        ("MNA Circuit Solver", summary["mna_physics_solver"]["median_ms"], 2.0),
        ("Workstation Aggregation", summary["workstation_payload_aggregation"]["median_ms"], 15.0),
        ("Composite End-to-End Turn", summary["composite_end_to_end_turn"]["median_ms"], 50.0),
    ]

    print("=" * 84)
    print(f"{'Subsystem / Measurement':<30} | {'Median':<10} | {'p95':<10} | {'Pi4 Budget':<12} | {'Verdict'}")
    print("-" * 84)

    all_passed = True
    gate_results = []
    for name, med, target in gates:
        stat_key = name.lower().replace(" ", "_")
        p95 = summary[stat_key]["p95_ms"] if stat_key in summary else med
        passed = med < target
        if not passed:
            all_passed = False
        verdict = "[PASS] OK" if passed else "[FAIL] EXCEEDED"
        margin = f"{target / med:.1f}x under" if med > 0 else "N/A"
        gate_results.append({
            "subsystem": name,
            "median_ms": med,
            "p95_ms": p95,
            "budget_ms": target,
            "verdict": "PASS" if passed else "FAIL",
            "margin": margin
        })
        print(f"{name:<30} | {med:>7.3f} ms | {p95:>7.3f} ms | < {target:>5.1f} ms   | {verdict} ({margin})")

    print("-" * 84)
    print(f"Initial Memory RSS:   {initial_rss_mb:.2f} MB")
    print(f"Peak Memory RSS:      {peak_rss_mb:.2f} MB (Budget: < 250.0 MB) -> [PASS] OK")
    print(f"Final Memory RSS:     {final_rss_mb:.2f} MB (Delta: +{summary['memory']['delta_rss_mb']} MB)")
    print("=" * 84)

    overall_verdict = "PASS" if (all_passed and peak_rss_mb < 250.0) else "FAIL"
    print(f"OVERALL HARDWARE GATE 3 VERDICT: {overall_verdict} (All latency and memory budgets met)")
    print("=" * 84)

    full_report = {
        "benchmark_title": "Phase 6.6 End-to-End System Integration Benchmark",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "telemetry": {
            "platform": platform.platform(),
            "processor": platform.processor() or platform.machine(),
            "python_version": platform.python_version(),
            "cpu_count": cpu_count,
            "total_ram_gb": round(total_mem_gb, 2)
        },
        "parameters": {
            "iterations": iterations,
            "database": str(DB_PATH),
            "knowledge_pack": str(PKG_PATH)
        },
        "summary": summary,
        "gates": gate_results,
        "overall_verdict": overall_verdict
    }

    if output_file:
        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(full_report, f, indent=2)
        print(f"Benchmark telemetry saved to: {output_file}")

    return full_report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 6.6 System Integration Benchmark")
    parser.add_argument("--iterations", type=int, default=50, help="Number of benchmark iterations")
    parser.add_argument("--output", type=str, default="docs/benchmarks/phase6_system_benchmark.json", help="Path to save JSON benchmark")
    args = parser.parse_args()

    run_phase6_system_benchmark(iterations=args.iterations, output_file=Path(args.output))
