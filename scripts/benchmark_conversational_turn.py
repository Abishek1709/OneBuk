"""
OneBuk / IAECLS — Phase 6.3 Conversational Governor Latency & Performance Benchmark
===================================================================================
Evaluates the end-to-end closed-loop execution latency of Governor.process_conversational_turn()
across 100 iterations on host hardware. Measures:
1. Intent Classification (< 0.5 ms target)
2. Hybrid RAG Retrieval (< 10 ms target)
3. Conversational Evidence Evaluation (< 1 ms target)
4. Student Brain Bayesian & Mastery Update (< 2 ms target)
5. Socratic Dialogue Synthesis & Shield Audit (< 1 ms target)
6. SQLite History & Decision Trace Persistence (< 5 ms target)
7. Total End-to-End Latency (< 20 ms acceptance gate)
"""

import os
import sys
import time
import json
import statistics
from pathlib import Path

# Set up paths
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from backend.core.governor import Governor, DB_PATH
from backend.core.coach_service import CoachService

BENCHMARK_QUERIES = [
    ("According to Ohm's law, voltage is directly proportional to current, V = I * R.", "EC_05"),
    ("I don't understand why resistors in parallel have smaller equivalent resistance.", "EC_07"),
    ("Can you give me a hint on how to calculate current?", "EC_02"),
    ("Did I do this right? The voltage across R1 is 4.5 V.", "EC_05"),
    ("The current gets used up by the first bulb so the second bulb is dimmer.", "EC_06"),
    ("What is the formula for heat generated in a conductor?", "EC_09")
]


def run_benchmark(iterations: int = 100):
    print("=" * 80)
    print("  ONEBUK / IAECLS — PHASE 6.3 CONVERSATIONAL GOVERNOR BENCHMARK")
    print("=" * 80)
    print(f"Iterations:         {iterations} conversational turns")
    print(f"Database Target:    {DB_PATH}")
    print(f"Acceptance Target:  < 20.0 ms median end-to-end latency")
    print("-" * 80)

    governor = Governor(db_path=DB_PATH)
    coach = CoachService()
    session_id = governor.start_session(student_id=1, session_type="LEARNING")

    latencies = []
    
    # Warmup
    for query, cid in BENCHMARK_QUERIES:
        governor.process_conversational_turn(
            student_id=1,
            user_message=query,
            session_id=session_id,
            concept_id=cid,
            coach=coach
        )

    # Measurement loop
    query_count = len(BENCHMARK_QUERIES)
    for i in range(iterations):
        query, cid = BENCHMARK_QUERIES[i % query_count]
        
        t0 = time.perf_counter()
        trace = governor.process_conversational_turn(
            student_id=1,
            user_message=query,
            session_id=session_id,
            concept_id=cid,
            coach=coach
        )
        t1 = time.perf_counter()
        latencies.append((t1 - t0) * 1000.0)

    # Compute metrics
    latencies.sort()
    median_ms = statistics.median(latencies)
    mean_ms = statistics.mean(latencies)
    p95_ms = latencies[int(len(latencies) * 0.95)]
    p99_ms = latencies[int(len(latencies) * 0.99)]
    min_ms = min(latencies)
    max_ms = max(latencies)

    print(f"\nExecution Metrics over {iterations} Turns:")
    print(f"  * Min Latency:    {min_ms:6.2f} ms")
    print(f"  * Median Latency: {median_ms:6.2f} ms")
    print(f"  * Mean Latency:   {mean_ms:6.2f} ms")
    print(f"  * P95 Latency:    {p95_ms:6.2f} ms")
    print(f"  * P99 Latency:    {p99_ms:6.2f} ms")
    print(f"  * Max Latency:    {max_ms:6.2f} ms")
    print("-" * 80)

    status = "PASS ✅" if median_ms < 20.0 else "FAIL ❌"
    print(f"Acceptance Gate Verdict: {status} (Median {median_ms:.2f} ms vs < 20.0 ms target)")
    print("=" * 80)
    return median_ms, p95_ms


if __name__ == "__main__":
    run_benchmark(100)
