"""
OneBuk / IAECLS — Knowledge Pack Compiler CLI (Phase 6.1)
======================================================
Compiles educational text, Markdown, or PDF textbooks into standalone
SQLite .pkg bundles for offline edge and workstation deployment.
Usage:
    python scripts/compile_knowledge_pack.py --input <path_to_doc> --output DATA/knowledge_packs/physics_electricity.pkg
"""

import argparse
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.pdf_extractor import LayoutAwarePDFExtractor
from backend.core.knowledge_pack import KnowledgePackCompiler, KnowledgePack
from backend.core.knowledge_graph import KnowledgeGraph
from backend.core.hybrid_retriever import FastHashingEmbedder


def compile_package(input_path: Path, output_path: Path, title: str = "Class 10 Physics: Electricity") -> Path:
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    extractor = LayoutAwarePDFExtractor()

    if input_path.suffix.lower() == ".pdf":
        doc_tree = extractor.extract_from_pdf(input_path)
    else:
        with open(input_path, "r", encoding="utf-8") as f:
            content = f.read()
        doc_tree = extractor.parse_text_or_markdown(content, title=title, source_filename=input_path.name)

    # Attach concept graph nodes and edges from KnowledgeGraph
    kg = KnowledgeGraph()
    concept_nodes = []
    for cid in kg.get_all_concepts():
        cinfo = kg.concepts_data.get(cid, {})
        concept_nodes.append({
            "node_id": cid,
            "concept_id": cid,
            "label": cinfo.get("name", cid),
            "description": cinfo.get("description", ""),
            "node_type": "CONCEPT"
        })

    concept_edges = []
    for u, v, data in kg.graph.edges(data=True):
        concept_edges.append({
            "edge_id": f"{u}_{v}",
            "source_id": u,
            "target_id": v,
            "relation_type": "PREREQUISITE_OF",
            "weight": 1.0
        })

    # Compute deterministic dense embeddings for all blocks
    embedder = FastHashingEmbedder()
    embeddings = {}
    for item in doc_tree.get_all_blocks():
        blk = item[2] if isinstance(item, tuple) else item
        block_text = f"{blk.title or ''} {blk.content or blk.text or ''}".strip()
        vec = embedder.encode(block_text)
        embeddings[blk.block_id] = vec.tolist()

    compiled_path = KnowledgePackCompiler.compile(
        document_tree=doc_tree,
        output_pkg_path=output_path,
        embeddings=embeddings,
        concept_nodes=concept_nodes,
        concept_edges=concept_edges,
        embedding_metadata={
            "provider": embedder.provider_name,
            "version": embedder.version,
            "dimension": embedder.dimension,
            "dtype": embedder.dtype
        }
    )

    # Integrity and content validation
    with KnowledgePack(compiled_path) as pack:
        meta = pack.get_metadata()
        blocks = pack.get_all_blocks()
        formulas = pack.get_formulas()
        tables = pack.get_tables()
        figures = pack.get_figures()
        integrity_ok = pack.check_integrity()

        validation_str = "PASS" if integrity_ok and len(blocks) > 0 else "FAIL"

        print(f"Document: {meta.get('title', title)}")
        print(f"Pages: {meta.get('total_pages', '1')}")
        print(f"Chapters: {len(doc_tree.chapters)}")
        print(f"Sections: {sum(len(c.sections) for c in doc_tree.chapters)}")
        print(f"Blocks: {len(blocks)}")
        print(f"Formulas: {len(formulas)}")
        print(f"Tables: {len(tables)}")
        print(f"Figures: {len(figures)}")
        print(f"Chunks: {len(blocks)}")
        print(f"Source SHA256: {meta.get('source_document_hash', doc_tree.source_hash)}")
        print(f"Package: {compiled_path}")
        print(f"Validation: {validation_str}")

    return compiled_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compile educational documents to .pkg Knowledge Packs")
    parser.add_argument("--input", "-i", type=str, required=True, help="Path to input text, markdown, or PDF file")
    parser.add_argument("--output", "-o", type=str, default="DATA/knowledge_packs/physics_electricity.pkg", help="Path to output .pkg file")
    parser.add_argument("--title", "-t", type=str, default="Class 10 Physics: Electricity", help="Document title")

    args = parser.parse_args()
    compile_package(Path(args.input), Path(args.output), title=args.title)
