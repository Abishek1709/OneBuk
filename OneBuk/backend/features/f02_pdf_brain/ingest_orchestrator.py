import asyncio
import logging
import aiosqlite
from config import settings
from features.f02_pdf_brain.pdf_processor import PDFProcessor
from features.f02_pdf_brain.concept_extractor import ConceptExtractor
from features.f02_pdf_brain.graph_builder import GraphBuilder
from features.f02_pdf_brain.relationship_synthesizer import RelationshipSynthesizer

logger = logging.getLogger("onebuk.ingest")

class IngestOrchestrator:
    def __init__(self):
        self.concept_extractor = ConceptExtractor()
        self.graph_builder = GraphBuilder()
        self.relationship_synthesizer = RelationshipSynthesizer()

    async def run(self, book_id: int, pdf_path: str, job_id: int):
        async with aiosqlite.connect(settings.DATABASE_PATH) as db:
            db.row_factory = aiosqlite.Row
            
            async def update_progress(pct: float, step: str):
                await db.execute("""
                    UPDATE ingest_jobs
                    SET progress_pct = ?, current_step = ?, status = 'running',
                        started_at = COALESCE(started_at, datetime('now'))
                    WHERE id = ?
                """, (pct, step, job_id))
                await db.commit()

            try:
                # 1. PDF Extraction
                await update_progress(5, "Reading PDF...")
                processor = PDFProcessor(pdf_path)
                chunks, metadata = await asyncio.to_thread(processor.extract)
                processor.close()

                await db.execute("""
                    UPDATE book_sources SET title = ?, author = ?, total_pages = ?, total_chunks = ?
                    WHERE id = ?
                """, (metadata["title"], metadata["author"], metadata["total_pages"], len(chunks), book_id))
                
                # Store chunks
                await update_progress(20, "Storing chunks...")
                for i, chunk in enumerate(chunks):
                    await db.execute("""
                        INSERT OR IGNORE INTO book_chunks (book_id, chunk_index, content, page_number)
                        VALUES (?, ?, ?, ?)
                    """, (book_id, chunk.chunk_index, chunk.content, chunk.page_number))
                await db.commit()

                # 2. LLM Extraction (Smart Graph) — chunk-by-chunk
                await update_progress(40, "Extracting concepts...")
                sample_chunks = chunks[::max(1, len(chunks)//15)] 
                
                subject = await self.concept_extractor.subject_detector.detect(chunks[0].content)

                for i, chunk in enumerate(sample_chunks):
                    await update_progress(40 + (i/len(sample_chunks)*35), f"Analyzing chunk {i+1}/{len(sample_chunks)}...")
                    res = await self.concept_extractor.process_chunk(chunk.content, subject)
                    
                    # Build Graph (Incremental) — inserts nodes + chunk-level edges
                    if res.concepts:
                        from features.f02_pdf_brain.concept_extractor import ExtractionResult
                        partial_res = ExtractionResult(
                            concepts=res.concepts,
                            misconceptions=res.misconceptions,
                            challenges=res.challenges,
                            edges=res.edges
                        )
                        await self.graph_builder.build(book_id, partial_res, db)
                
                # 3. Relationship Synthesis — POST-EXTRACTION global pass
                await update_progress(80, "Building concept connections...")
                
                # Gather all extracted concepts from the database
                cursor = await db.execute(
                    "SELECT concept_id, label, topic, difficulty, definition FROM dynamic_nodes WHERE book_id = ?",
                    (book_id,)
                )
                all_concepts = [
                    {
                        "concept_id": r["concept_id"],
                        "label": r["label"],
                        "topic": r["topic"] or "general",
                        "difficulty": r["difficulty"] or 3,
                        "definition": r["definition"] or "",
                    }
                    for r in await cursor.fetchall()
                ]
                
                # Gather existing edges to avoid duplicates
                cursor = await db.execute(
                    "SELECT from_id, to_id FROM dynamic_edges WHERE book_id = ?",
                    (book_id,)
                )
                existing_edges = [(r["from_id"], r["to_id"]) for r in await cursor.fetchall()]
                
                logger.info(f"Synthesis input: {len(all_concepts)} concepts, {len(existing_edges)} existing edges")
                
                if len(all_concepts) >= 2:
                    synthesized_edges = await self.relationship_synthesizer.synthesize(
                        concepts=all_concepts,
                        subject=subject,
                        existing_edges=existing_edges,
                        progress_callback=update_progress,
                    )
                    
                    # Insert synthesized edges
                    for edge in synthesized_edges:
                        await db.execute("""
                            INSERT OR IGNORE INTO dynamic_edges (book_id, from_id, to_id, edge_type, confidence)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            book_id,
                            edge["from_id"],
                            edge["to_id"],
                            edge.get("edge_type", "prerequisite"),
                            edge.get("confidence", 0.7)
                        ))
                    
                    await db.commit()
                    logger.info(f"Synthesized {len(synthesized_edges)} new edges for book {book_id}")
                
                # 4. Update concept count
                cursor = await db.execute(
                    "SELECT COUNT(*) as n FROM dynamic_nodes WHERE book_id = ?", (book_id,)
                )
                concept_count = (await cursor.fetchone())["n"]
                
                cursor = await db.execute(
                    "SELECT COUNT(*) as n FROM dynamic_edges WHERE book_id = ?", (book_id,)
                )
                edge_count = (await cursor.fetchone())["n"]
                
                await db.execute(
                    "UPDATE book_sources SET total_concepts = ? WHERE id = ?",
                    (concept_count, book_id)
                )
                
                # 5. Finish
                await db.execute("""
                    UPDATE ingest_jobs SET status = 'completed', progress_pct = 100, completed_at = datetime('now')
                    WHERE id = ?
                """, (job_id,))
                await db.execute("UPDATE book_sources SET status = 'complete' WHERE id = ?", (book_id,))
                await db.commit()
                
                logger.info(f"Ingestion complete for book {book_id}: {concept_count} concepts, {edge_count} edges")

            except Exception as e:
                import traceback
                error_trace = traceback.format_exc()
                logger.error(f"Ingestion failed: {e}\n{error_trace}")
                with open("ingest_error.log", "w") as f:
                    f.write(error_trace)
                    
                try:
                    await db.execute("""
                        UPDATE ingest_jobs SET status = 'failed', error = ? WHERE id = ?
                    """, (str(e), job_id))
                    await db.execute("UPDATE book_sources SET status = 'failed', error_message = ? WHERE id = ?", (str(e), book_id))
                    await db.commit()
                except Exception as db_e:
                    logger.error(f"Failed to update DB with error state: {db_e}")
                    with open("ingest_error.log", "a") as f:
                        f.write(f"\nDB Update Error: {db_e}")
