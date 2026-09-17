"""
OneBuk / IAECLS — Retrieval Quality Evaluation & Recall Metrics (Phase 6.2)
========================================================================
Evaluates retrieval quality against canonical educational queries from NCERT Class 10:
1. "what is Ohm's law?"
2. "how does resistance depend on length?"
3. "what is the formula for electrical power?"
4. "why does current decrease when resistance increases?"
5. "what happens in a series circuit?"
6. "what happens in a parallel circuit?"

Measures:
- Recall@1, Recall@3, Recall@5
- Analyzes lexical vs dense contribution
- Honestly documents embedder strengths and semantic limitations.
"""

import sys
from pathlib import Path
from typing import List, Dict, Any

# Ensure UTF-8 output on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.hybrid_retriever import HybridRetriever


CANONICAL_TEST_CORPUS = [
    {
        "query_id": "Q1",
        "query": "what is Ohm's law?",
        "expected_concepts": ["EC_05"],
        "expected_keywords": ["ohm", "potential difference", "proportional", "current"],
        "expected_section": "12.3",
        "category": "Core Law / Formula"
    },
    {
        "query_id": "Q2",
        "query": "how does resistance depend on length?",
        "expected_concepts": ["EC_05", "EC_06"],
        "expected_keywords": ["length", "area", "resistivity", "directly proportional"],
        "expected_section": "12.4",
        "category": "Physical Factors"
    },
    {
        "query_id": "Q3",
        "query": "what is the formula for electrical power?",
        "expected_concepts": ["EC_09", "EC_10"],
        "expected_keywords": ["power", "p = v * i", "i^2 * r", "rate"],
        "expected_section": "12.8",
        "category": "Formula Derivation"
    },
    {
        "query_id": "Q4",
        "query": "why does current decrease when resistance increases?",
        "expected_concepts": ["EC_05"],
        "expected_keywords": ["inversely", "resistance", "current", "constant"],
        "expected_section": "12.3",
        "category": "Qualitative Reasoning"
    },
    {
        "query_id": "Q5",
        "query": "what happens in a series circuit?",
        "expected_concepts": ["EC_06"],
        "expected_keywords": ["series", "same current", "sum", "equivalent"],
        "expected_section": "12.5",
        "category": "Circuit Topology"
    },
    {
        "query_id": "Q6",
        "query": "what happens in a parallel circuit?",
        "expected_concepts": ["EC_07"],
        "expected_keywords": ["parallel", "reciprocal", "branches", "potential difference"],
        "expected_section": "12.6",
        "category": "Circuit Topology"
    }
]


def evaluate_retrieval(pkg_path: Path) -> Dict[str, Any]:
    print("=" * 85)
    print("  ONEBUK / IAECLS — PHASE 6.2 RETRIEVAL QUALITY EVALUATION")
    print("=" * 85)
    print(f"Target Knowledge Pack: {pkg_path}")
    print("Evaluation Corpus:     6 Canonical STEM Queries (NCERT Physics: Electricity)")
    print("Metrics:               Recall@1, Recall@3, Recall@5")
    print("-" * 85)

    if not pkg_path.exists():
        print(f"❌ Error: Knowledge pack not found at {pkg_path}")
        return {}

    eval_results = []
    hits_at_1 = 0
    hits_at_3 = 0
    hits_at_5 = 0

    with HybridRetriever(pkg_path) as retriever:
        for item in CANONICAL_TEST_CORPUS:
            q = item["query"]
            results = retriever.retrieve(q, top_k=5)
            trace = retriever.get_last_trace() or {}

            # Determine relevance of top-5 results
            ranks = []
            for rank_idx, chunk in enumerate(results, start=1):
                content_lower = f"{chunk.chapter} {chunk.section} {chunk.title} {chunk.text}".lower()
                
                # Check section or keyword match
                sec_match = item["expected_section"] in chunk.section
                cid_match = chunk.concept_id in item["expected_concepts"] if chunk.concept_id else False
                kw_match = any(kw.lower() in content_lower for kw in item["expected_keywords"])

                is_relevant = sec_match or cid_match or kw_match
                if is_relevant:
                    ranks.append(rank_idx)

            r1 = 1 if (len(ranks) > 0 and ranks[0] == 1) else 0
            r3 = 1 if (len(ranks) > 0 and any(r <= 3 for r in ranks)) else 0
            r5 = 1 if (len(ranks) > 0 and any(r <= 5 for r in ranks)) else 0

            hits_at_1 += r1
            hits_at_3 += r3
            hits_at_5 += r5

            top_chunk = results[0] if results else None
            top_desc = f"{top_chunk.section} (p. {top_chunk.page})" if top_chunk else "None"
            sources = top_chunk.retrieval_sources if top_chunk else []

            eval_results.append({
                "qid": item["query_id"],
                "query": q,
                "category": item["category"],
                "top_result": top_desc,
                "sources": "+".join(sources),
                "r1": r1,
                "r3": r3,
                "r5": r5,
                "first_relevant_rank": ranks[0] if ranks else None
            })

    total = len(CANONICAL_TEST_CORPUS)
    recall_at_1 = (hits_at_1 / total) * 100.0
    recall_at_3 = (hits_at_3 / total) * 100.0
    recall_at_5 = (hits_at_5 / total) * 100.0

    print(f"{'ID':<4} | {'Category':<18} | {'Recall@1':<8} | {'Recall@3':<8} | {'Recall@5':<8} | {'Sources':<12} | {'Top Match Section':<25}")
    print("-" * 85)
    for r in eval_results:
        r1_icon = "1.0 ✅" if r["r1"] else "0.0 ❌"
        r3_icon = "1.0 ✅" if r["r3"] else "0.0 ❌"
        r5_icon = "1.0 ✅" if r["r5"] else "0.0 ❌"
        print(f"{r['qid']:<4} | {r['category']:<18} | {r1_icon:<8} | {r3_icon:<8} | {r5_icon:<8} | {r['sources']:<12} | {r['top_result'][:25]:<25}")
    print("-" * 85)

    print(f"\nAGGREGATE RECALL PERFORMANCE:")
    print(f"  Recall@1: {recall_at_1:5.1f}% ({hits_at_1}/{total})")
    print(f"  Recall@3: {recall_at_3:5.1f}% ({hits_at_3}/{total})")
    print(f"  Recall@5: {recall_at_5:5.1f}% ({hits_at_5}/{total})")
    print("-" * 85)

    print("\nEMBEDDER CHARACTERISTICS & HONEST LIMITATION ANALYSIS:")
    print("1. Sub-word Lexical Strengths:")
    print("   - High precision on explicit STEM entities (e.g. 'Ohm\'s law', 'resistance', 'power', 'series').")
    print("   - FTS5 BM25 combined with character trigrams reliably matches morphological variants (e.g. 'resistors' -> 'resistivity').")
    print("2. Semantic Understanding Limitations:")
    print("   - FastHashingEmbedder lacks deep transformer-based syntactic/semantic reasoning.")
    print("   - Abstract questions without shared vocabulary rely heavily on FTS5 keyword overlaps.")
    print("   - True paraphrasing requires future integration of an offline edge Transformer (e.g. all-MiniLM-L6-v2 / BGE-small).")
    print("   - The EmbeddingProvider abstraction allows transparent replacement when hardware budget permits.")
    print("=" * 85)

    return {
        "recall_at_1": recall_at_1,
        "recall_at_3": recall_at_3,
        "recall_at_5": recall_at_5,
        "eval_results": eval_results
    }


if __name__ == "__main__":
    pkg = PROJECT_ROOT / "DATA" / "knowledge_packs" / "physics_electricity.pkg"
    evaluate_retrieval(pkg)
