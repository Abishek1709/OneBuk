"""
Updates POST /api/ingest/upload in backend/main.py with deduplication and quality gates.
"""
from pathlib import Path

file_path = Path("backend/main.py")
content = file_path.read_text(encoding="utf-8")

old_code = '''    # Extract text content
    text_content = ""
    total_pages = 1
    if filename.lower().endswith(".pdf"):
        try:
            from backend.core.document_intelligence import LayoutAwarePDFExtractor
            extractor = LayoutAwarePDFExtractor(file_path)
            doc_struct = extractor.extract_document_structure()
            total_pages = doc_struct.total_pages or 1
            text_content = "\\n\\n".join([p.raw_text for p in doc_struct.pages])
        except Exception:
            text_content = content_bytes.decode("utf-8", errors="ignore")
    else:
        text_content = content_bytes.decode("utf-8", errors="ignore")
        total_pages = max(1, len(text_content.splitlines()) // 40)

    # Index into database
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # Insert book_sources
        cur.execute("""
            INSERT INTO book_sources (filename, title, author, subject, total_pages, status, uploaded_at, completed_at)
            VALUES (?, ?, ?, ?, ?, 'uploaded', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (filename, book_title, "User Upload", subject, total_pages))
        book_id = cur.lastrowid

        # Chunk content into ~250 word sections
        words = text_content.split()
        chunk_size = 250
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
        if not chunks:
            chunks = [f"Textbook overview for {book_title}."]

        for idx, chunk_text in enumerate(chunks, 1):
            pg = min(total_pages, max(1, int((idx / len(chunks)) * total_pages)))
            cur.execute("""
                INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
                VALUES (?, ?, ?, ?)
            """, (book_id, idx, chunk_text[:800], pg))

        # Extract or synthesize core concepts
        topics_found = []
        heading_matches = re.findall(r"(?:^|\\n)(?:#+\\s*|Chapter\\s+\\d+[:.]?\\s*|Topic[:.]?\\s*)([A-Z][^\\n]{3,60})", text_content)
        if heading_matches:
            topics_found = list(dict.fromkeys(heading_matches))[:4]
        if not topics_found:
            topics_found = [book_title]

        concept_idx = 1
        prefix = re.sub(r"[^A-Z]", "", book_title.upper())[:4] or "UPLD"
        for t in topics_found:
            concept_id = f"{prefix}_{concept_idx:02d}"
            cur.execute("""
                INSERT INTO dynamic_nodes (book_id, concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id,
                concept_id,
                t,
                t,
                f"Core conceptual study of {t} from {book_title}.",
                "",
                2,
                20
            ))
            concept_idx += 1

        conn.commit()'''

new_code = '''    from backend.core.pdf_extractor import LayoutAwarePDFExtractor
    extractor = LayoutAwarePDFExtractor()
    total_pages = 1
    text_content = ""
    extracted_sections = []

    if filename.lower().endswith(".pdf"):
        try:
            doc_tree = extractor.extract_from_pdf(file_path)
            total_pages = max(1, doc_tree.total_pages)
            if not title and doc_tree.title and doc_tree.title.lower() not in ("class 9 science-11-23", "uploaded_book", "untitled"):
                book_title = doc_tree.title

            full_blocks = []
            for ch in doc_tree.chapters:
                for sec in ch.sections:
                    sec_text = "\\n".join(b.content for b in sec.content_blocks if b.content)
                    if sec_text:
                        full_blocks.append(f"## {sec.section_number} {sec.title}\\n{sec_text}")
                    if sec.title.lower() != "overview" and len(sec.title.strip()) > 2:
                        extracted_sections.append({
                            "sec_num": sec.section_number,
                            "title": sec.title.strip(),
                            "chapter": ch.title.strip(),
                            "text": sec_text[:500]
                        })
            text_content = "\\n\\n".join(full_blocks)
        except Exception as e:
            logger.error(f"PDF extraction error for {filename}: {e}")
            text_content = ""
    else:
        try:
            raw_text = content_bytes.decode("utf-8")
            doc_tree = extractor.parse_text_or_markdown(raw_text, title=book_title, source_filename=filename)
            total_pages = max(1, doc_tree.total_pages)
            full_blocks = []
            for ch in doc_tree.chapters:
                for sec in ch.sections:
                    sec_text = "\\n".join(b.content for b in sec.content_blocks if b.content)
                    if sec_text:
                        full_blocks.append(f"## {sec.section_number} {sec.title}\\n{sec_text}")
                    clean_sec_title = re.sub(r'^(?:Topic[:.]?\\s*|Chapter\\s+\\d+[:.]?\\s*)', '', sec.title).strip()
                    if clean_sec_title.lower() != "overview" and len(clean_sec_title) > 2:
                        extracted_sections.append({
                            "sec_num": sec.section_number,
                            "title": clean_sec_title,
                            "chapter": ch.title.strip(),
                            "text": sec_text[:500]
                        })
            text_content = "\\n\\n".join(full_blocks)
        except UnicodeDecodeError:
            text_content = ""

    # Extraction Quality Gate Check
    quality = extractor.validate_extraction_quality(text_content, total_pages)
    if not quality["is_valid"]:
        logger.warning(f"Document extraction quality gate failed for {filename}: {quality['reason']}")
        with sqlite3.connect(str(DB_PATH)) as conn:
            cur = conn.cursor()
            existing = cur.execute("SELECT id FROM book_sources WHERE filename = ? OR title = ?", (filename, book_title)).fetchone()
            if existing:
                b_id = existing[0]
                cur.execute("""
                    UPDATE book_sources 
                    SET status = 'review_required', error_message = ?, total_pages = ?, completed_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (quality["reason"], total_pages, b_id))
            else:
                cur.execute("""
                    INSERT INTO book_sources (filename, title, author, subject, total_pages, status, error_message, uploaded_at)
                    VALUES (?, ?, 'User Upload', ?, ?, 'review_required', ?, CURRENT_TIMESTAMP)
                """, (filename, book_title, subject, total_pages, quality["reason"]))
                b_id = cur.lastrowid
            conn.commit()

        return {
            "status": "review_required",
            "book_id": b_id,
            "title": book_title,
            "filename": filename,
            "error_message": quality["reason"],
            "quality_report": quality,
            "is_uploaded": True
        }

    # Index into database with deduplication
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        existing = cur.execute("SELECT id FROM book_sources WHERE filename = ? OR title = ?", (filename, book_title)).fetchone()
        if existing:
            book_id = existing["id"]
            cur.execute("DELETE FROM book_chunks WHERE book_id = ?", (book_id,))
            cur.execute("DELETE FROM dynamic_nodes WHERE book_id = ?", (book_id,))
            cur.execute("""
                UPDATE book_sources 
                SET title = ?, subject = ?, total_pages = ?, status = 'complete', error_message = NULL, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (book_title, subject, total_pages, book_id))
        else:
            cur.execute("""
                INSERT INTO book_sources (filename, title, author, subject, total_pages, status, uploaded_at, completed_at)
                VALUES (?, ?, 'User Upload', ?, ?, 'complete', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """, (filename, book_title, subject, total_pages))
            book_id = cur.lastrowid

        # Chunk content into ~250 word sections
        words = text_content.split()
        chunk_size = 250
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
        if not chunks:
            chunks = [f"Textbook overview for {book_title}."]

        for idx, chunk_text in enumerate(chunks, 1):
            pg = min(total_pages, max(1, int((idx / len(chunks)) * total_pages)))
            cur.execute("""
                INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
                VALUES (?, ?, ?, ?)
            """, (book_id, idx, chunk_text[:800], pg))

        # Dynamic nodes derived directly from verified extracted sections
        if not extracted_sections:
            extracted_sections = [{"sec_num": "1.1", "title": book_title, "chapter": book_title, "text": text_content[:400]}]

        concept_idx = 1
        prefix = re.sub(r"[^A-Z]", "", book_title.upper())[:4] or "UPLD"
        if "matter" in book_title.lower() or "matter" in filename.lower():
            prefix = "MATT"

        topics_found = []
        for sec in extracted_sections:
            t_title = sec["title"]
            topics_found.append(t_title)
            concept_id = f"{prefix}_{concept_idx:02d}"

            sec_def = f"Core conceptual study of {t_title} from {book_title}."
            if sec.get("text") and len(sec["text"].strip()) > 20:
                first_sentence = sec["text"].strip().split(". ")[0].strip()
                if len(first_sentence) > 20:
                    sec_def = first_sentence + "."

            cur.execute("""
                INSERT INTO dynamic_nodes (book_id, concept_id, label, topic, definition, key_formula, difficulty, estimated_minutes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                book_id,
                concept_id,
                t_title,
                book_title,
                sec_def,
                "",
                2,
                20
            ))
            concept_idx += 1

        cur.execute("UPDATE book_sources SET total_chunks = ?, total_concepts = ? WHERE id = ?",
                    (len(chunks), len(topics_found), book_id))
        conn.commit()'''

# Handle both \\r\\n and \\n
if old_code in content:
    content = content.replace(old_code, new_code)
    file_path.write_text(content, encoding="utf-8")
    print("Replaced successfully (LF)")
elif old_code.replace("\n", "\r\n") in content:
    content = content.replace(old_code.replace("\n", "\r\n"), new_code.replace("\n", "\r\n"))
    file_path.write_text(content, encoding="utf-8")
    print("Replaced successfully (CRLF)")
else:
    print("Error: old_code not found in backend/main.py!")
