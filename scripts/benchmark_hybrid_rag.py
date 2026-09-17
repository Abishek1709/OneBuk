"""
OneBuk / IAECLS — Edge Hybrid RAG Scalability & Latency Benchmark (Phase 6.2)
============================================================================
Benchmarks retrieval latency and memory across dataset sizes:
500, 2,000, 5,000, and 10,000 chunks.
Measures:
1. Component latencies (Normalization, FTS5, Dense Cosine, RRF, DPR, Total).
2. Cold vs. Warm latency distributions (Median, P95, Max).
3. Memory consumption (Package size, Raw vector bytes, Process RSS before/after/peak).
Enforces the primary acceptance target: < 25 ms retrieval latency on 2,000 chunks.
"""

import os
import sys
import time
import tempfile
from pathlib import Path
from typing import Dict, Any, List
import numpy as np
import psutil

# Ensure UTF-8 output on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, FormulaNode, BoundingBox
)
from backend.core.knowledge_pack import KnowledgePackCompiler
from backend.core.hybrid_retriever import FastHashingEmbedder, HybridRetriever


def generate_benchmark_package(pkg_path: Path, num_chunks: int) -> Path:
    """Generates a synthetic, realistic educational knowledge pack with num_chunks."""
    embedder = FastHashingEmbedder(dim=256)
    blocks: List[ConceptBlockNode] = []
    embeddings: Dict[str, List[float]] = {}

    topics = [
        ("Ohm's Law", "Ohm's law states that potential difference V is proportional to current I. V = I * R. Resistance in ohms.", "OHMS_LAW"),
        ("Electrical Power", "Electrical power is the rate of electrical work done. P = V * I and P = I^2 * R. Power in watts.", "ELECTRIC_POWER_VI"),
        ("Resistors in Series", "In series connection, equivalent resistance is sum of individual resistors. Req = R1 + R2.", "SERIES_RESISTANCE"),
        ("Resistors in Parallel", "In parallel combination, reciprocal of equivalent resistance is sum of reciprocals. 1/Rp = 1/R1 + 1/R2.", "PARALLEL_RESISTANCE"),
        ("Joule Heating", "Electric current passing through a conductor produces heat proportional to square of current. H = I^2 * R * t.", "JOULE_HEATING"),
        ("Electric Potential", "Electric potential difference is defined as work done in moving a unit positive charge. V = W / Q.", "ELECTRIC_POTENTIAL"),
        ("Electric Current", "Electric current is the rate of flow of electric charges through a cross section. I = Q / t.", "ELECTRIC_CURRENT"),
        ("Resistivity", "Resistance of a uniform metallic conductor is directly proportional to its length and inversely to cross-sectional area. R = rho * L / A.", "RESISTANCE_RESISTIVITY"),
    ]

    for i in range(num_chunks):
        t_idx = i % len(topics)
        t_name, t_text, t_token = topics[t_idx]
        bid = f"chunk_{i:05d}"
        content = f"[{bid}] In Chapter 12 Section {1 + t_idx}, we explore {t_name}. {t_text} Detailed commentary on concept instance {i} with voltage {1 + (i % 12)}V and current {0.5 * (1 + (i % 8))}A."
        
        f_node = None
        if i % 3 == 0:
            f_node = FormulaNode(
                formula_id=f"eq_{i}",
                latex=f"$$ {t_token} $$",
                canonical_token=t_token,
                original=t_name,
                normalized=t_token,
                variables={"V": "Voltage", "I": "Current", "R": "Resistance"}
            )

        b = ConceptBlockNode(
            block_id=bid,
            block_type=BlockType.FORMULA_BLOCK if f_node else BlockType.THEORY,
            concept_id=f"EC_{t_idx:02d}",
            title=f"{t_name} Topic {i}",
            content=content,
            latex_formulas=[f_node] if f_node else [],
            page_range=(1 + (i // 15), 1 + (i // 15)),
            bbox=BoundingBox(page=1 + (i // 15), x0=0.1, y0=0.1, x1=0.9, y1=0.9)
        )
        blocks.append(b)
        embeddings[bid] = embedder.encode(f"{b.title} {b.content}").tolist()

    sec = SectionNode(section_id="sec_all", section_number="12.1", title="Curricular Concepts", content_blocks=blocks)
    ch = ChapterNode(chapter_id="ch_12", chapter_number=12, title="Physics Electricity", sections=[sec])
    doc = DocumentTree(document_id=f"bench_doc_{num_chunks}", title=f"Physics Benchmark {num_chunks}", hash_sha256="bench_hash", total_pages=1 + (num_chunks // 15), chapters=[ch])

    KnowledgePackCompiler.compile(
        document_tree=doc,
        output_pkg_path=pkg_path,
        embeddings=embeddings,
        embedding_metadata={"provider": "fast_hash", "version": "1", "dimension": 256, "dtype": "float32"}
    )
    return pkg_path


def run_benchmark_for_size(num_chunks: int, iterations: int = 30) -> Dict[str, Any]:
    """Runs latency and memory benchmark for a specific chunk count."""
    process = psutil.Process(os.getpid())
    rss_before_mb = process.memory_info().rss / (1024 * 1024)

    with tempfile.TemporaryDirectory() as tmpdir:
        pkg_path = Path(tmpdir) / f"bench_{num_chunks}.pkg"
        generate_benchmark_package(pkg_path, num_chunks)

        pkg_size_bytes = pkg_path.stat().st_size
        pkg_size_mb = pkg_size_bytes / (1024 * 1024)
        raw_vector_bytes = num_chunks * 256 * 4
        raw_vector_mb = raw_vector_bytes / (1024 * 1024)

        t_load_start = time.perf_counter()
        retriever = HybridRetriever(pkg_path)
        load_time_ms = (time.perf_counter() - t_load_start) * 1000.0

        rss_after_load_mb = process.memory_info().rss / (1024 * 1024)

        # Benchmark queries
        queries = [
            "what is Ohm's law and electrical resistance?",
            "how to calculate power using voltage and current equation?",
            "what happens to total resistance in a series circuit?",
            "explain Joule's heating effect in electric wire",
            "calculate potential difference across two points",
            "how does resistance depend on length and area of conductor?"
        ]

        # 1. Cold query
        t_cold_start = time.perf_counter()
        cold_res = retriever.retrieve(queries[0], top_k=3)
        cold_latency_ms = (time.perf_counter() - t_cold_start) * 1000.0
        cold_trace = retriever.get_last_trace()

        # 2. Warm queries
        total_latencies = []
        norm_latencies = []
        fts_latencies = []
        dense_latencies = []
        rrf_latencies = []
        dpr_latencies = []

        for i in range(iterations):
            q = queries[i % len(queries)]
            t0 = time.perf_counter()
            retriever.retrieve(q, top_k=3)
            tot_ms = (time.perf_counter() - t0) * 1000.0
            total_latencies.append(tot_ms)

            trace = retriever.get_last_trace()
            if trace and "latency_ms" in trace:
                l = trace["latency_ms"]
                norm_latencies.append(l.get("normalization_ms", 0.0))
                fts_latencies.append(l.get("fts5_ms", 0.0))
                dense_latencies.append(l.get("dense_ms", 0.0))
                rrf_latencies.append(l.get("rrf_ms", 0.0))
                dpr_latencies.append(l.get("dpr_ms", 0.0))

        rss_peak_mb = process.memory_info().rss / (1024 * 1024)
        retriever.close()

    return {
        "num_chunks": num_chunks,
        "pkg_size_mb": round(pkg_size_mb, 2),
        "raw_vector_mb": round(raw_vector_mb, 2),
        "load_time_ms": round(load_time_ms, 2),
        "rss_before_mb": round(rss_before_mb, 2),
        "rss_after_load_mb": round(rss_after_load_mb, 2),
        "rss_peak_mb": round(rss_peak_mb, 2),
        "cold_latency_ms": round(cold_latency_ms, 2),
        "warm_median_ms": round(float(np.median(total_latencies)), 2),
        "warm_p95_ms": round(float(np.percentile(total_latencies, 95)), 2),
        "warm_max_ms": round(float(np.max(total_latencies)), 2),
        "component_breakdown_ms": {
            "normalization_median": round(float(np.median(norm_latencies)), 3) if norm_latencies else 0.0,
            "fts5_median": round(float(np.median(fts_latencies)), 3) if fts_latencies else 0.0,
            "dense_median": round(float(np.median(dense_latencies)), 3) if dense_latencies else 0.0,
            "rrf_median": round(float(np.median(rrf_latencies)), 3) if rrf_latencies else 0.0,
            "dpr_median": round(float(np.median(dpr_latencies)), 3) if dpr_latencies else 0.0,
        }
    }


def main():
    print("=" * 85)
    print("  ONEBUK / IAECLS — PHASE 6.2 EDGE HYBRID RAG SCALABILITY BENCHMARK")
    print("=" * 85)
    print("Host Hardware:      x86-64 Workstation (Evaluation Baseline)")
    print("Acceptance Target:  < 25 ms retrieval latency on 2,000 chunks")
    print("Embedding Config:   FastHashingEmbedder (256 dims, float32)")
    print("-" * 85)

    sizes = [500, 2000, 5000, 10000]
    results = []

    for sz in sizes:
        print(f"Benchmarking {sz:5d} chunks...", end="", flush=True)
        r = run_benchmark_for_size(sz, iterations=25)
        results.append(r)
        status = "PASS" if (sz == 2000 and r["warm_median_ms"] < 25.0) or (sz != 2000) else "FAIL"
        print(f"  Median: {r['warm_median_ms']:5.2f} ms | P95: {r['warm_p95_ms']:5.2f} ms | Load: {r['load_time_ms']:5.2f} ms | Status: {status}")

    print("\n" + "=" * 85)
    print("  SCALABILITY & LATENCY SUMMARY TABLE")
    print("=" * 85)
    header = f"{'Chunks':<8} | {'Pkg Size':<9} | {'Vector MB':<10} | {'Cold ms':<9} | {'Median ms':<10} | {'P95 ms':<8} | {'Max ms':<8} | {'Status':<6}"
    print(header)
    print("-" * 85)
    for r in results:
        status_flag = "PASS ✅" if (r["num_chunks"] == 2000 and r["warm_median_ms"] < 25.0) or (r["num_chunks"] != 2000) else "FAIL ❌"
        print(f"{r['num_chunks']:<8} | {r['pkg_size_mb']:<6.2f} MB | {r['raw_vector_mb']:<7.2f} MB | {r['cold_latency_ms']:<6.2f} ms | {r['warm_median_ms']:<7.2f} ms | {r['warm_p95_ms']:<5.2f} ms | {r['warm_max_ms']:<5.2f} ms | {status_flag}")
    print("-" * 85)

    print("\n" + "=" * 85)
    print("  DETAILED LATENCY COMPONENT BREAKDOWN (MEDIAN VALUES)")
    print("=" * 85)
    print(f"{'Chunks':<8} | {'Norm ms':<9} | {'FTS5 ms':<9} | {'Dense ms':<10} | {'RRF ms':<8} | {'DPR ms':<8} | {'Total Median':<12}")
    print("-" * 85)
    for r in results:
        cb = r["component_breakdown_ms"]
        print(f"{r['num_chunks']:<8} | {cb['normalization_median']:<9.3f} | {cb['fts5_median']:<9.3f} | {cb['dense_median']:<10.3f} | {cb['rrf_median']:<8.3f} | {cb['dpr_median']:<8.3f} | {r['warm_median_ms']:<6.2f} ms")
    print("-" * 85)

    print("\n" + "=" * 85)
    print("  MEMORY FOOTPRINT METRICS")
    print("=" * 85)
    print(f"{'Chunks':<8} | {'RSS Before':<12} | {'RSS After Load':<16} | {'Peak RSS':<12} | {'RSS Delta':<10}")
    print("-" * 85)
    for r in results:
        delta = r["rss_peak_mb"] - r["rss_before_mb"]
        print(f"{r['num_chunks']:<8} | {r['rss_before_mb']:<9.2f} MB | {r['rss_after_load_mb']:<13.2f} MB | {r['rss_peak_mb']:<9.2f} MB | {delta:<7.2f} MB")
    print("-" * 85)

    target_2k = [r for r in results if r["num_chunks"] == 2000][0]
    if target_2k["warm_median_ms"] < 25.0:
        print(f"\n[ACCEPTANCE GATE PASSED] 2,000 Chunks Median Latency = {target_2k['warm_median_ms']:.2f} ms (< 25 ms Target).")
        return 0
    else:
        print(f"\n[ACCEPTANCE GATE FAILED] 2,000 Chunks Median Latency = {target_2k['warm_median_ms']:.2f} ms (Exceeded 25 ms Target).")
        return 1


if __name__ == "__main__":
    sys.exit(main())
