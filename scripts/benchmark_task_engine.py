"""
OneBuk / IAECLS — Task Engine & Suggestion Engine Performance Benchmark (Phase 6.4)
==================================================================================
Measures latency across:
1. Task creation and SQLite initialization.
2. State machine transitions (START, EXECUTE_STEP, BLOCK, UNBLOCK, PAUSE, RESUME, COMPLETE).
3. Flow suppression rule evaluation (3 rules, DB scans).
4. Contextual suggestion generation (4 recommendation types).
5. End-to-end task cycle throughput.

Enforces < 5.0 ms latency gate for embedded Raspberry Pi 4 and edge workstations.
"""

import sys
import time
import uuid
import statistics
from pathlib import Path

# Ensure UTF-8 on Windows consoles
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.task_engine import TaskEngine, TaskState, TaskAction
from backend.core.suggestion_engine import SuggestionEngine

DB_PATH = PROJECT_ROOT / "DATABASE" / "onebuk.db"


def run_benchmarks(iterations: int = 50):
    print("=" * 80)
    print(" ONEBUK / IAECLS — PHASE 6.4 TASK ENGINE & SUGGESTION BENCHMARK")
    print("=" * 80)
    print(f"Target Database: {DB_PATH}")
    print(f"Benchmark Iterations: {iterations}")
    print("-" * 80)

    task_engine = TaskEngine(db_path=DB_PATH)
    suggestion_engine = SuggestionEngine(db_path=DB_PATH, task_engine=task_engine)

    # 1. Task Creation Benchmark
    creation_latencies = []
    created_instances = []
    for i in range(iterations):
        student_id = 8000 + i
        session_id = f"bench_sess_{uuid.uuid4().hex[:8]}"
        t0 = time.perf_counter()
        inst = task_engine.create_task_instance(student_id, "SIM_EC_05_01", session_id, total_steps=4)
        t1 = time.perf_counter()
        creation_latencies.append((t1 - t0) * 1000.0)
        created_instances.append(inst)

    med_create = statistics.median(creation_latencies)
    p95_create = statistics.quantiles(creation_latencies, n=20)[18] if len(creation_latencies) >= 20 else max(creation_latencies)

    # 2. State Machine Transitions Benchmark
    transition_latencies = []
    for inst in created_instances:
        # START
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.START)
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # EXECUTE_STEP 1
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.EXECUTE_STEP, payload={"step_number": 1, "result": {"v": 10}})
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # BLOCK
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.BLOCK, payload={"reason": "Benchmark block"})
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # UNBLOCK
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.UNBLOCK)
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # PAUSE
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.PAUSE)
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # RESUME
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.RESUME)
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

        # COMPLETE
        t0 = time.perf_counter()
        task_engine.transition(inst.instance_id, TaskAction.COMPLETE)
        t1 = time.perf_counter()
        transition_latencies.append((t1 - t0) * 1000.0)

    med_trans = statistics.median(transition_latencies)
    p95_trans = statistics.quantiles(transition_latencies, n=20)[18] if len(transition_latencies) >= 20 else max(transition_latencies)

    # 3. Flow Suppression Evaluation Benchmark
    suppression_latencies = []
    for i in range(iterations):
        student_id = 8000 + i
        t0 = time.perf_counter()
        suggestion_engine.evaluate_flow_suppression(student_id)
        t1 = time.perf_counter()
        suppression_latencies.append((t1 - t0) * 1000.0)

    med_supp = statistics.median(suppression_latencies)
    p95_supp = statistics.quantiles(suppression_latencies, n=20)[18] if len(suppression_latencies) >= 20 else max(suppression_latencies)

    # 4. Suggestion Generation Benchmark
    suggestion_latencies = []
    for i in range(iterations):
        student_id = (i % 5) + 1  # Query seeded students 1-5
        t0 = time.perf_counter()
        suggestion_engine.get_suggestions(student_id, force_unsuppressed=True)
        t1 = time.perf_counter()
        suggestion_latencies.append((t1 - t0) * 1000.0)

    med_sug = statistics.median(suggestion_latencies)
    p95_sug = statistics.quantiles(suggestion_latencies, n=20)[18] if len(suggestion_latencies) >= 20 else max(suggestion_latencies)

    # Clean up benchmark task instances
    with task_engine._get_connection() as conn:
        conn.execute("DELETE FROM task_instances WHERE session_id LIKE 'bench_sess_%'")
        conn.execute("DELETE FROM students WHERE student_id >= 8000")
        conn.commit()

    print(f"{'Operation':<35} | {'Median (ms)':<12} | {'p95 (ms)':<12} | {'Gate':<10} | {'Status'}")
    print("-" * 80)
    print(f"{'Task Creation & DB Insert':<35} | {med_create:<12.2f} | {p95_create:<12.2f} | {'< 5.0 ms':<10} | {'PASS' if med_create < 5.0 else 'FAIL'}")
    print(f"{'FSM State Transitions':<35} | {med_trans:<12.2f} | {p95_trans:<12.2f} | {'< 5.0 ms':<10} | {'PASS' if med_trans < 5.0 else 'FAIL'}")
    print(f"{'Flow Suppression Evaluation':<35} | {med_supp:<12.2f} | {p95_supp:<12.2f} | {'< 5.0 ms':<10} | {'PASS' if med_supp < 5.0 else 'FAIL'}")
    print(f"{'Contextual Suggestion Generation':<35} | {med_sug:<12.2f} | {p95_sug:<12.2f} | {'< 5.0 ms':<10} | {'PASS' if med_sug < 5.0 else 'FAIL'}")
    print("-" * 80)

    overall_pass = all([
        med_create < 5.0,
        med_trans < 5.0,
        med_supp < 5.0,
        med_sug < 5.0
    ])

    if overall_pass:
        print("✅ ALL PHASE 6.4 PERFORMANCE GATES PASSED (< 5.0 ms)!")
    else:
        print("⚠️ Some performance benchmarks exceeded target thresholds.")

    return {
        "median_create_ms": med_create,
        "p95_create_ms": p95_create,
        "median_transition_ms": med_trans,
        "p95_transition_ms": p95_trans,
        "median_suppression_ms": med_supp,
        "p95_suppression_ms": p95_supp,
        "median_suggestion_ms": med_sug,
        "p95_suggestion_ms": p95_sug,
        "overall_pass": overall_pass
    }


if __name__ == "__main__":
    run_benchmarks(iterations=50)
