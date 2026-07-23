"""Quick Phase 3 test: Run the pedagogical chunker on the test PDF."""
import sys, os, json
sys.path.append(os.path.dirname(__file__))

from ai_learning_engine.core.multimodal_ingestor import extract_book_memory
from ai_learning_engine.core.noise_filter import filter_noise
from ai_learning_engine.core.reference_parser import build_reference_graph, enrich_blocks_with_references
from ai_learning_engine.core.table_normalizer import process_tables
from ai_learning_engine.core.pedagogical_chunker import generate_chunks, get_chunker_report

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

print("\nRunning Phase 3 Semantic Chunking...")
chunks = generate_chunks(blocks, cached_id="TEST_DOC")

with open("test_phase3_output.txt", "w", encoding="utf-8") as out:
    out.write("="*60 + "\n")
    out.write("  PHASE 3 TEST RESULTS\n")
    out.write("="*60 + "\n\n")
    
    out.write("--- CHUNKING REPORT ---\n")
    out.write(get_chunker_report(chunks) + "\n\n")
    
    out.write("--- FIRST 40 CHUNKS ---\n")
    for i, chunk in enumerate(chunks[:40]):
        out.write(f"\nChunk ID: {chunk['chunk_id']} | Type: {chunk['block_type']}\n")
        out.write(f"Breadcrumb: {chunk['envelope'].get('breadcrumb', '')}\n")
        
        # Display references briefly
        num_refs = len(chunk.get("references", []))
        if num_refs > 0:
            out.write(f"References Out: {num_refs} (e.g. {chunk['references'][0]['match_text']})\n")
            
        content = chunk.get("content", "").replace("\n", " ")
        if len(content) > 100:
            content = content[:90] + "..."
        out.write("Content: " + content + "\n")
        
        out.write("Neighbors:\n")
        out.write(f"  Prev: {chunk['neighbors'].get('prev_type', 'None')}\n")
        out.write(f"  Next: {chunk['neighbors'].get('next_type', 'None')}\n")
        
    out.write("\n--- FIND EXAMPLES AND ACTIVITIES (To verify atomic chunking) ---\n")
    for chunk in chunks:
        if chunk["block_type"] in ("SOLVED_EXAMPLE", "ACTIVITY"):
            content_len = len(chunk["content"])
            paragraphs = len(chunk["content"].split("\n"))
            out.write(f"\n[{chunk['block_type']}] {chunk['envelope'].get('breadcrumb')}\n")
            out.write(f"Length: {content_len} chars across {paragraphs} lines. \n")
            out.write(f"Preview: {chunk['content'].replace(chr(10), ' ')[:100]}...\n")

print("Done. Check test_phase3_output.txt")
