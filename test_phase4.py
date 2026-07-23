"""Quick Phase 4 test: Test the Dimensional RAG logic."""
import sys, os, json
sys.path.append(os.path.dirname(__file__))

from engine.rag_engine import rag_engine

CACHE_FILE = "DATA/cache_TEST_DOC.json"

if not os.path.exists("DATA"):
    os.makedirs("DATA")

# Mock the book memory with chunks generated from earlier
# Let's load the actual chunks from Phase 3 test by just running the generator directly
from ai_learning_engine.core.multimodal_ingestor import extract_book_memory
from ai_learning_engine.core.noise_filter import filter_noise
from ai_learning_engine.core.pedagogical_chunker import generate_chunks

print("Simulating Phase 1-3 ingestion...")
result = extract_book_memory("ai_learning_engine/uploads/book.pdf")
blocks, _, _ = filter_noise(result["blocks"])
chunks = generate_chunks(blocks, cached_id="TEST_DOC")
result["chunks"] = chunks
result["book_id"] = "TEST_DOC"

print("\nRunning Phase 4: Indexing Dimensional Memory...")
rag_engine.index_book_memory(result)

with open("test_phase4_output.txt", "w", encoding="utf-8") as out:
    out.write("="*60 + "\n")
    out.write("  PHASE 4 TEST RESULTS\n")
    out.write("="*60 + "\n\n")

    def run_query(q):
        print(f"Querying: {q}")
        out.write(f"QUERY: {q}\n")
        out.write("-" * 40 + "\n")
        results = rag_engine.retrieve(q, cache_id="TEST_DOC", limit=3)
        for r in results:
            content = r['content'].replace('\n', ' ')
            if len(content) > 120: content = content[:117] + "..."
            out.write(f"[{r['weighted_score']:.3f}] {r['block_type']} - "
                      f"{r['breadcrumb']} -> {content}\n")
        out.write("\n")

    run_query("Show me the formula for Ohm's Law.")
    run_query("I need an example of calculating electrical power.")
    run_query("What is resistivity?")
    run_query("Please explain how resistors are connected in a series circuit.")

print("Done. Check test_phase4_output.txt")
