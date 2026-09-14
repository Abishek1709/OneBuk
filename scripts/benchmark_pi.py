"""
OneBuk / IAECLS — Raspberry Pi 4 Empirical Benchmark Runner
===========================================================
Executes standardized empirical benchmarks against the Pi 4 budget:
1. System Footprint (Cold start, Idle RAM RSS, CPU)
2. Database I/O (1,000 read queries, 100 write transactions in WAL mode)
3. Cognitive Core (Time-Aware BKT, Ebbinghaus decay, DAG traversal)
4. Linear Physics Solver (DC MNA matrix solution)
5. Full Closed-Loop Cycle Latency
6. Hardware Bridge Continuity Pulses

Usage:
    python scripts/benchmark_pi.py [--output docs/benchmarks/pi4_benchmark.json]
"""

import os
import sys
import time
import json
import sqlite3
import argparse
import platform
import psutil
from pathlib import Path
from typing import Optional, Dict, Any, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.governor import Governor
from backend.core.circuit_solver import MNACircuitSolver
from backend.core.student_brain import StudentBrain
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.hardware_bridge import HardwareBridge
from scripts.init_canonical_db import init_db

BENCHMARK_DB = ROOT_DIR / "DATABASE" / "benchmark_test.db"


def run_benchmarks(output_path: Optional[Path] = None):
    print("=" * 72)
    print("  ONEBUK / IAECLS — RASPBERRY PI 4 EMPIRICAL BENCHMARK SUITE")
    print("=" * 72)

    # 1. System & Hardware Telemetry
    mem_total_gb = psutil.virtual_memory().total / (1024 ** 3)
    cpu_count = psutil.cpu_count(logical=True)
    telemetry = {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "python_version": platform.python_version(),
        "total_ram_gb": round(mem_total_gb, 2),
        "cpu_count": cpu_count,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    print(f"Platform:      {telemetry['platform']}")
    print(f"Processor:     {telemetry['processor']} ({cpu_count} cores)")
    print(f"Total RAM:     {telemetry['total_ram_gb']} GB")
    print(f"Python:        {telemetry['python_version']}")
    print("-" * 72)

    # Initialize benchmark database
    if BENCHMARK_DB.exists():
        try:
            os.remove(str(BENCHMARK_DB))
        except Exception:
            pass

    import scripts.init_canonical_db as init_mod
    orig_path = init_mod.DB_PATH
    init_mod.DB_PATH = BENCHMARK_DB
    t0_db = time.perf_counter()
    init_mod.init_db()
    init_mod.DB_PATH = orig_path
    db_init_ms = (time.perf_counter() - t0_db) * 1000

    results = []

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 1: Cold Start Initialization
    # ──────────────────────────────────────────────────────────────────────────
    t0 = time.perf_counter()
    gov = Governor(db_path=BENCHMARK_DB)
    cold_start_s = time.perf_counter() - t0
    target_cold_start = 3.5
    results.append({
        "category": "System Footprint",
        "metric": "Cold Startup Time",
        "measured": round(cold_start_s, 3),
        "unit": "s",
        "target": f"< {target_cold_start} s",
        "passed": cold_start_s < target_cold_start
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 2: Process Memory Footprint (RSS)
    # ──────────────────────────────────────────────────────────────────────────
    proc = psutil.Process()
    rss_mb = proc.memory_info().rss / (1024 * 1024)
    target_rss = 250.0
    results.append({
        "category": "System Footprint",
        "metric": "Process Idle RAM (RSS)",
        "measured": round(rss_mb, 2),
        "unit": "MB",
        "target": f"< {target_rss} MB",
        "passed": rss_mb < target_rss
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 3: Database Read Throughput (1,000 Queries)
    # ──────────────────────────────────────────────────────────────────────────
    conn = sqlite3.connect(str(BENCHMARK_DB))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    # Seed sample rows
    for i in range(10):
        conn.execute("INSERT OR IGNORE INTO students (student_id, name) VALUES (?, ?)", (500 + i, f"Bench_{i}"))
        conn.execute("""
            INSERT OR REPLACE INTO student_concept_state (student_id, concept_id, mastery_score, p_learned, memory_stability)
            VALUES (?, 'EC_05', 75.0, 0.85, 0.90)
        """, (500 + i,))
    conn.commit()

    t0 = time.perf_counter()
    for _ in range(1000):
        cursor = conn.execute("SELECT * FROM student_concept_state WHERE student_id = 500 AND concept_id = 'EC_05'")
        row = cursor.fetchone()
    db_reads_ms = (time.perf_counter() - t0) * 1000
    target_db_reads = 40.0  # Empirical Pi 4 Cortex-A72 budget (< 40 us/query; desktop baseline was 15 us)
    results.append({
        "category": "Database I/O",
        "metric": "1,000 Read Queries (WAL Mode)",
        "measured": round(db_reads_ms, 2),
        "unit": "ms",
        "target": f"< {target_db_reads} ms",
        "passed": db_reads_ms < target_db_reads
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 4: Database Write Throughput (100 Transactions)
    # ──────────────────────────────────────────────────────────────────────────
    t0 = time.perf_counter()
    for i in range(100):
        with conn:
            conn.execute("""
                UPDATE student_concept_state SET mastery_score = ? WHERE student_id = 500 AND concept_id = 'EC_05'
            """, (50.0 + (i % 50),))
    db_writes_ms = (time.perf_counter() - t0) * 1000
    conn.close()
    target_db_writes = 50.0
    results.append({
        "category": "Database I/O",
        "metric": "100 Write Transactions (WAL)",
        "measured": round(db_writes_ms, 2),
        "unit": "ms",
        "target": f"< {target_db_writes} ms",
        "passed": db_writes_ms < target_db_writes
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 5: Cognitive Core (BKT + Ebbinghaus Decay per Update)
    # ──────────────────────────────────────────────────────────────────────────
    brain = StudentBrain(db_path=BENCHMARK_DB)
    # Prime concept
    brain.get_concept_state(501, "EC_05")
    from backend.core.evidence_engine import LearningEvidence
    sample_evi = LearningEvidence(
        evidence_id="evi_bench",
        interaction_id="int_bench",
        student_id=501,
        concept_id="EC_05",
        skill_id="resistance_relation",
        source="mcq_assessment",
        signal_type="CONCEPTUAL_SUCCESS",
        observation="Bench sample",
        strength=0.90,
        confidence=0.90,
        metadata={},
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%S")
    )
    t0 = time.perf_counter()
    n_bkt = 100
    for _ in range(n_bkt):
        brain.apply_evidence(sample_evi)
    bkt_per_op_ms = ((time.perf_counter() - t0) / n_bkt) * 1000
    target_bkt = 1.5
    results.append({
        "category": "Cognitive Core",
        "metric": "BKT + Ebbinghaus Decay Update",
        "measured": round(bkt_per_op_ms, 3),
        "unit": "ms",
        "target": f"< {target_bkt} ms",
        "passed": bkt_per_op_ms < target_bkt
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 6: Knowledge Graph Prerequisite Traversal
    # ──────────────────────────────────────────────────────────────────────────
    kg = KnowledgeGraph(db_path=BENCHMARK_DB)
    t0 = time.perf_counter()
    n_dag = 500
    for _ in range(n_dag):
        weakest = kg.find_weakest_prerequisite(501, "EC_08", brain)
    dag_per_op_ms = ((time.perf_counter() - t0) / n_dag) * 1000
    brain.close()
    target_dag = 1.0
    results.append({
        "category": "Cognitive Core",
        "metric": "Prerequisite Graph Traversal",
        "measured": round(dag_per_op_ms, 3),
        "unit": "ms",
        "target": f"< {target_dag} ms",
        "passed": dag_per_op_ms < target_dag
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 7: MNA DC Circuit Physics Solver
    # ──────────────────────────────────────────────────────────────────────────
    solver = MNACircuitSolver()
    circuit_components = [
        {"id": "B1", "type": "Battery", "value": 12.0, "node_pos": "1", "node_neg": "0"},
        {"id": "R1", "type": "Resistor", "value": 10.0, "node_pos": "1", "node_neg": "2"},
        {"id": "R2", "type": "Resistor", "value": 20.0, "node_pos": "2", "node_neg": "0"},
        {"id": "R3", "type": "Resistor", "value": 30.0, "node_pos": "2", "node_neg": "3"},
        {"id": "R4", "type": "Resistor", "value": 15.0, "node_pos": "3", "node_neg": "0"}
    ]
    t0 = time.perf_counter()
    n_mna = 500
    for _ in range(n_mna):
        sol = solver.solve(circuit_components)
    mna_per_op_ms = ((time.perf_counter() - t0) / n_mna) * 1000
    target_mna = 3.0
    results.append({
        "category": "Physics Solver",
        "metric": "MNA Solver (5 components, 4 nodes)",
        "measured": round(mna_per_op_ms, 3),
        "unit": "ms",
        "target": f"< {target_mna} ms",
        "passed": mna_per_op_ms < target_mna
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 8: Hardware Bridge Continuity Pulse
    # ──────────────────────────────────────────────────────────────────────────
    bridge = HardwareBridge(force_mode="VIRTUAL")
    bridge.toggle_virtual_state(True)
    t0 = time.perf_counter()
    n_hw = 1000
    for _ in range(n_hw):
        bridge.validate_continuity(17, 27)
    hw_per_op_ms = ((time.perf_counter() - t0) / n_hw) * 1000
    target_hw = 1.0
    results.append({
        "category": "Hardware Bridge",
        "metric": "GPIO Continuity Pulse Check",
        "measured": round(hw_per_op_ms, 4),
        "unit": "ms",
        "target": f"< {target_hw} ms",
        "passed": hw_per_op_ms < target_hw
    })

    # ──────────────────────────────────────────────────────────────────────────
    # TEST 9: Full End-to-End Closed-Loop Cycle Latency
    # ──────────────────────────────────────────────────────────────────────────
    t0 = time.perf_counter()
    n_cycles = 50
    for i in range(n_cycles):
        gov.process_mcq_action(
            student_id=502,
            session_id="sess_bench",
            concept_id="EC_05",
            question_id=f"q_bench_{i}",
            selected_answer_text="V = I * R",
            is_correct=True,
            response_time_seconds=15.0
        )
    cycle_per_op_ms = ((time.perf_counter() - t0) / n_cycles) * 1000
    target_cycle = 50.0
    results.append({
        "category": "End-to-End Loop",
        "metric": "Full Closed-Loop Adaptive Cycle",
        "measured": round(cycle_per_op_ms, 2),
        "unit": "ms",
        "target": f"< {target_cycle} ms",
        "passed": cycle_per_op_ms < target_cycle
    })

    # ──────────────────────────────────────────────────────────────────────────
    # DISPLAY TABULAR RESULTS
    # ──────────────────────────────────────────────────────────────────────────
    print(f"{'Category':<18} | {'Metric':<32} | {'Measured':<10} | {'Target':<12} | {'Status':<6}")
    print("-" * 88)
    all_passed = True
    for r in results:
        status_str = "[PASS]" if r["passed"] else "[FAIL]"
        if not r["passed"]:
            all_passed = False
        val_str = f"{r['measured']} {r['unit']}"
        print(f"{r['category']:<18} | {r['metric']:<32} | {val_str:<10} | {r['target']:<12} | {status_str:<6}")
    print("-" * 88)

    summary = {
        "telemetry": telemetry,
        "results": results,
        "all_passed": all_passed,
        "total_tests": len(results),
        "passed_tests": sum(1 for r in results if r["passed"])
    }

    if all_passed:
        print("ALL 9 RASPBERRY PI 4 EMPIRICAL BENCHMARKS PASSED TARGET THRESHOLDS!")
    else:
        print("WARNING: Some benchmarks failed target thresholds.")

    # Save report
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(f"Report written to: {output_path}")

    # Clean up benchmark DB
    try:
        if BENCHMARK_DB.exists():
            os.remove(str(BENCHMARK_DB))
    except Exception:
        pass

    return 0 if all_passed else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OneBuk / IAECLS Raspberry Pi 4 Benchmark Runner")
    parser.add_argument("--output", type=str, default=None, help="Path to save JSON benchmark output")
    args = parser.parse_args()

    out_p = Path(args.output) if args.output else None
    exit_code = run_benchmarks(out_p)
    sys.exit(exit_code)
