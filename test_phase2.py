"""Quick Phase 2 test: Run the intelligent parser on the test PDF."""
import sys, os, json
sys.path.append(os.path.dirname(__file__))

from ai_learning_engine.core.multimodal_ingestor import extract_book_memory
from ai_learning_engine.core.noise_filter import filter_noise, get_noise_report
from ai_learning_engine.core.reference_parser import build_reference_graph, enrich_blocks_with_references, get_reference_report
from ai_learning_engine.core.table_normalizer import process_tables

PDF_PATH = "ai_learning_engine/uploads/book.pdf"

if not os.path.exists(PDF_PATH):
    print(f"❌ No test PDF found at {PDF_PATH}")
    sys.exit(1)

print("Running Phase 1 Extraction...")
result = extract_book_memory(PDF_PATH)
blocks = result["blocks"]

print("\nRunning Phase 2 Parsing...")
blocks, removed, noise = filter_noise(blocks)
tables_processed = process_tables(blocks)
ref_graph = build_reference_graph(blocks)
enrich_blocks_with_references(blocks, ref_graph)

with open("test_phase2_output.txt", "w", encoding="utf-8") as out:
    out.write("="*60 + "\n")
    out.write("  PHASE 2 TEST RESULTS\n")
    out.write("="*60 + "\n\n")
    
    out.write("--- NOISE FILTER ---\n")
    out.write(get_noise_report(noise) + "\n")
    out.write(f"  Total blocks removed: {removed}\n\n")
    
    out.write("--- TABLE NORMALIZER ---\n")
    out.write(f"  Tables processed: {tables_processed}\n\n")
    
    out.write("--- REFERENCE PARSER ---\n")
    out.write(get_reference_report(ref_graph) + "\n\n")
    
    out.write("--- BLOCKS WITH REFERENCES ---\n")
    for b in blocks:
        if b.get("references_out"):
            content = b.get("content", "").replace("\n", " ")[:60]
            out.write(f"seq={b['sequence_id']:3d} | out: {b['references_out']} | {content}...\n")
        if b.get("referenced_by"):
            content = b.get("content", "").replace("\n", " ")[:60]
            out.write(f"seq={b['sequence_id']:3d} | in : {b['referenced_by']} | {content}...\n")

print("Done. Check test_phase2_output.txt")
