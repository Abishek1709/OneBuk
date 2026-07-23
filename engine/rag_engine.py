"""
IAECLS — Dimensional RAG Engine (Phase 4)
─────────────────────────────────────────────
Indexes and retrieves textbook chunks using real embeddings,
content-aware prefixing, and importance-weighted retrieval.
"""

import os
import json
import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer

KNOWLEDGE_DB = "ai_learning_engine/data/knowledge.db"

# ─── WEIGHTING & EMBEDDING STRATEGY ───

PREFIX_MAP = {
    "THEORY":           "Scientific explanation: ",
    "FORMULA_BLOCK":    "Mathematical formula: ",
    "SOLVED_EXAMPLE":   "Worked example with solution: ",
    "ACTIVITY":         "Hands-on experiment instructions: ",
    "EXERCISE_QUESTIONS":"Practice questions: ",
    "TABLE":            "Data table: ",
    "SUMMARY":          "Chapter summary: ",
    "FIGURE_CAPTION":   "Diagram description: ",
    "IMAGE_PLACEHOLDER":"Visual diagram context: "
}

IMPORTANCE_WEIGHTS = {
    "FORMULA_BLOCK":     1.4,
    "SOLVED_EXAMPLE":    1.3,
    "THEORY":            1.0,
    "ACTIVITY":          1.2,
    "TABLE":             1.1,
    "SUMMARY":           0.9,
    "EXERCISE_QUESTIONS":0.8,
    "FIGURE_CAPTION":    0.7,
    "IMAGE_PLACEHOLDER": 0.7,
    "FOOTNOTE":          0.3,
}

class RAGEngine:
    def __init__(self):
        self.db_path = KNOWLEDGE_DB
        self.model = None  # Lazy load to save memory
        self._ensure_tables()

    def _get_model(self):
        """Lazy load the sentence transformer model."""
        if self.model is None:
            print("⏳ Loading embedding model...")
            self.model = SentenceTransformer("local_model")
            print("✅ Embedding model loaded.")
        return self.model

    def _ensure_tables(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # We need a new table structure for the dimensional chunks
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS textbook_memory (
                chunk_id      TEXT PRIMARY KEY,
                cache_id      TEXT NOT NULL,
                block_type    TEXT NOT NULL,
                chunk_layer   INTEGER NOT NULL,
                breadcrumb    TEXT,
                content       TEXT NOT NULL,
                envelope_json TEXT,
                neighbors_json TEXT,
                embedding     BLOB
            )
        """)
        
        # Create an index for faster caching lookups
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_cache_id ON textbook_memory(cache_id)")
        
        conn.commit()
        conn.close()

    def index_book_memory(self, memory_data):
        """
        Embeds and indexes all chunks from a Book Memory object.
        Applies prefix injection for better semantic clustering.
        """
        cache_id = memory_data.get("book_id", memory_data.get("chunks", [{}])[0].get("chunk_id", "unknown").split("_")[0])
        chunks = memory_data.get("chunks", [])
        
        if not chunks:
            print("⚠️ No chunks found to index.")
            return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if already indexed
        cursor.execute("SELECT COUNT(*) FROM textbook_memory WHERE cache_id = ?", (cache_id,))
        if cursor.fetchone()[0] > 0:
            print(f"✅ Memory {cache_id} is already indexed. Skipping.")
            conn.close()
            return
            
        print(f"🧠 Indexing {len(chunks)} chunks into Dimensional Memory...")
        model = self._get_model()

        for chunk in chunks:
            chunk_id = chunk["chunk_id"]
            block_type = chunk.get("block_type", "THEORY")
            layer = chunk.get("chunk_layer", 3)
            content = chunk.get("content", "")
            
            envelope = chunk.get("envelope", {})
            breadcrumb = envelope.get("breadcrumb", "")
            
            neighbors = chunk.get("neighbors", {})

            # ─── PREFIX INJECTION ───
            # Give the embedding model proper context of WHAT this chunk is
            prefix = PREFIX_MAP.get(block_type, "")
            embed_text = f"{prefix}{breadcrumb}: {content[:500]}"
            
            # Generate embedding
            vector = model.encode(embed_text)
            vector_blob = vector.astype(np.float32).tobytes()

            cursor.execute("""
                INSERT INTO textbook_memory (
                    chunk_id, cache_id, block_type, chunk_layer, breadcrumb, 
                    content, envelope_json, neighbors_json, embedding
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                chunk_id, cache_id, block_type, layer, breadcrumb, 
                content, json.dumps(envelope), json.dumps(neighbors), vector_blob
            ))

        conn.commit()
        conn.close()
        print(f"✅ Successfully embedded and saved {len(chunks)} chunks.")

    def cosine_similarity(self, v1, v2):
        return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

    def retrieve(self, query, cache_id=None, limit=5, layer=3):
        """
        Retrieves the most semantically relevant chunks for a query.
        Applies Importance Weighting to the raw cosine scores.
        """
        model = self._get_model()
        query_vector = model.encode(query).astype(np.float32)

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # If cache_id is provided, limit search to that book
        if cache_id:
            cursor.execute("""
                SELECT chunk_id, block_type, breadcrumb, content, envelope_json, neighbors_json, embedding 
                FROM textbook_memory 
                WHERE cache_id = ? AND chunk_layer = ?
            """, (cache_id, layer))
        else:
            cursor.execute("""
                SELECT chunk_id, block_type, breadcrumb, content, envelope_json, neighbors_json, embedding 
                FROM textbook_memory
                WHERE chunk_layer = ?
            """, (layer,))
            
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            chunk_vector = np.frombuffer(row["embedding"], dtype=np.float32)
            score = self.cosine_similarity(query_vector, chunk_vector)
            
            b_type = row["block_type"]
            weight = IMPORTANCE_WEIGHTS.get(b_type, 1.0)
            weighted_score = score * weight
            
            results.append({
                "chunk_id": row["chunk_id"],
                "block_type": b_type,
                "breadcrumb": row["breadcrumb"],
                "content": row["content"],
                "envelope": json.loads(row["envelope_json"]),
                "neighbors": json.loads(row["neighbors_json"]),
                "raw_score": float(score),
                "weighted_score": float(weighted_score)
            })

        # Sort by weighted score descending
        results.sort(key=lambda x: x["weighted_score"], reverse=True)
        return results[:limit]

    def get_topic_summary(self, cache_id, chapter_names, limit_per_chapter=2):
        """
        Fallback compatibility method for retrieving context by chapter name.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        summaries = []
        for ch_name in chapter_names:
            cursor.execute("""
                SELECT content as chunk_text 
                FROM textbook_memory 
                WHERE cache_id = ? AND breadcrumb LIKE ? 
                LIMIT ?
            """, (cache_id, f"%{ch_name}%", limit_per_chapter))
            rows = cursor.fetchall()
            summaries.extend([dict(r) for r in rows])
            
        conn.close()
        return summaries

rag_engine = RAGEngine()
