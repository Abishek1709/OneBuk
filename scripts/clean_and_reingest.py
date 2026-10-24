"""
Clean and re-ingest corrupted/duplicate records in DATABASE/onebuk.db.
"""

import sys
import sqlite3
import hashlib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.core.pdf_extractor import LayoutAwarePDFExtractor
DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"

def main():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Clean duplicate Ecology_Fundamentals.md rows (keep row 18)
    cur.execute("SELECT id FROM book_sources WHERE filename = 'Ecology_Fundamentals.md' AND id != 18")
    dupe_ids = [r[0] for r in cur.fetchall()]
    if dupe_ids:
        print(f"Deleting duplicate Ecology book IDs: {dupe_ids}")
        cur.execute(f"DELETE FROM dynamic_nodes WHERE book_id IN ({','.join('?' for _ in dupe_ids)})", dupe_ids)
        cur.execute(f"DELETE FROM book_chunks WHERE book_id IN ({','.join('?' for _ in dupe_ids)})", dupe_ids)
        cur.execute(f"DELETE FROM book_sources WHERE id IN ({','.join('?' for _ in dupe_ids)})", dupe_ids)

    # 2. Delete corrupted row 37 (class 9 science with binary garbage)
    cur.execute("SELECT id FROM book_sources WHERE id = 37 OR filename = 'class 9 science-11-23.pdf'")
    bad_rows = [r[0] for r in cur.fetchall()]
    if bad_rows:
        print(f"Deleting corrupted Class 9 Science book IDs: {bad_rows}")
        cur.execute(f"DELETE FROM dynamic_nodes WHERE book_id IN ({','.join('?' for _ in bad_rows)})", bad_rows)
        cur.execute(f"DELETE FROM book_chunks WHERE book_id IN ({','.join('?' for _ in bad_rows)})", bad_rows)
        cur.execute(f"DELETE FROM book_sources WHERE id IN ({','.join('?' for _ in bad_rows)})", bad_rows)

    conn.commit()

    # 3. Re-ingest class 9 science-11-23.pdf properly
    pdf_path = ROOT_DIR / "DATA" / "books" / "class 9 science-11-23.pdf"
    if pdf_path.exists():
        print(f"Extracting structured content from {pdf_path}...")
        extractor = LayoutAwarePDFExtractor()
        doc_tree = extractor.extract_from_pdf(pdf_path)

        book_title = "Matter in Our Surroundings"
        total_pages = doc_tree.total_pages or 13

        # Insert clean book_sources record
        cur.execute("""
            INSERT INTO book_sources (filename, title, author, subject, total_pages, status, uploaded_at, completed_at)
            VALUES (?, ?, 'NCERT', 'Science', ?, 'complete', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (pdf_path.name, book_title, total_pages))
        book_id = cur.lastrowid
        print(f"Created new clean book_sources row id={book_id}")

        # Collect sections
        sections = []
        for ch in doc_tree.chapters:
            for sec in ch.sections:
                if sec.title.lower() != "overview" and len(sec.title.strip()) > 2:
                    sec_text = "\n".join(b.content for b in sec.content_blocks if b.content)
                    sections.append({
                        "sec_num": sec.section_number,
                        "title": sec.title.strip(),
                        "chapter": ch.title.strip(),
                        "text": sec_text
                    })

        # Insert chunks
        full_text = "\n\n".join(sec["text"] for sec in sections)
        words = full_text.split()
        chunk_size = 250
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
        for idx, chunk_text in enumerate(chunks, 1):
            pg = min(total_pages, max(1, int((idx / len(chunks)) * total_pages)))
            cur.execute("""
                INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
                VALUES (?, ?, ?, ?)
            """, (book_id, idx, chunk_text[:800], pg))

        # Insert dynamic nodes
        concept_idx = 1
        for sec in sections:
            cid = f"MATT_{concept_idx:02d}"
            # Extract first sentence for clean definition
            first_sentence = sec["text"].strip().split(". ")[0].strip() if sec["text"] else ""
            definition = f"{first_sentence}." if len(first_sentence) > 20 else f"Core conceptual study of {sec['title']} in Matter in Our Surroundings."
            cur.execute("""
                INSERT INTO dynamic_nodes (book_id, concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes)
                VALUES (?, ?, ?, ?, ?, '', 2, 20)
            """, (book_id, cid, sec["title"], "Matter in Our Surroundings", definition))
            print(f"  Dynamic node: {cid} -> {sec['title']}")
            concept_idx += 1

        cur.execute("UPDATE book_sources SET total_chunks = ?, total_concepts = ? WHERE id = ?",
                    (len(chunks), len(sections), book_id))
        conn.commit()
        print("Re-ingestion successful!")

    conn.close()

if __name__ == "__main__":
    main()
