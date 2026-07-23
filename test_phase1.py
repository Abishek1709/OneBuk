"""Phase 1 test — writes results to a file for inspection."""
import sys, os, json
sys.path.append(os.path.dirname(__file__))

from ai_learning_engine.core.multimodal_ingestor import extract_book_memory

PDF_PATH = "ai_learning_engine/uploads/book.pdf"

if not os.path.exists(PDF_PATH):
    print(f"No test PDF at {PDF_PATH}")
    sys.exit(1)

result = extract_book_memory(PDF_PATH)

report = []
report.append("=" * 60)
report.append("  PHASE 1 TEST RESULTS")
report.append("=" * 60)
report.append(f"Status: {result['status']}")
report.append(f"Pages: {result['total_pages']}")
report.append(f"Blocks: {result['total_blocks']}")

report.append("\n--- BOOK PROFILE ---")
for t, pct in sorted(result['book_profile'].items(), key=lambda x: -x[1]):
    report.append(f"  {t:25s}: {pct*100:5.1f}%")

report.append("\n--- TOC TREE (flat) ---")
from ai_learning_engine.core.hierarchy_builder import flatten_toc
for line in flatten_toc(result['toc_tree']):
    report.append(f"  {line}")

report.append("\n--- FIRST 40 BLOCKS ---")
for b in result['blocks'][:40]:
    content = b.get('content', '')[:70].replace('\n', ' ')
    extras = ""
    if b['type'] == 'IMAGE':
        extras = f" | caption={b.get('caption','?')[:40]}"
    elif b['type'] == 'HEADING':
        extras = f" | subtype={b.get('heading_subtype','')}"
    report.append(f"  seq={b['sequence_id']:3d} [{b['type']:22s}] p{b['page']:2d} | {content}{extras}")

report.append("\n--- IMAGES ---")
images = [b for b in result['blocks'] if b['type'] == 'IMAGE']
report.append(f"  Total images: {len(images)}")
for img in images[:10]:
    report.append(f"  p{img['page']}: caption={img.get('caption','?')[:60]}")
    report.append(f"         referenced_by={img.get('referenced_by', [])}")

with open("test_phase1_output.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(report))

print(f"Done. Results written to test_phase1_output.txt ({len(report)} lines)")
