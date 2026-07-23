"""
Universal interface for generating and storing text embeddings.
Uses sentence-transformers (MiniLM-L6-v2) for local CPU-efficient vectors.
Dimensions: 384.
"""

import numpy as np
import logging
from typing import List, Optional
import struct

logger = logging.getLogger("onebuk.embedding")

_model_instance = None

def get_embedding_model():
    """Singleton loader for the embedding model."""
    global _model_instance
    if _model_instance is None:
        try:
            from sentence_transformers import SentenceTransformer
            # Small, fast model perfect for 8GB RAM (Raspberry Pi/Laptop)
            _model_instance = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("SentenceTransformer (all-MiniLM-L6-v2) loaded.")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
    return _model_instance

def embed_texts(texts: List[str]) -> np.ndarray:
    """Returns an array of embeddings (N, 384)."""
    model = get_embedding_model()
    if not model:
        return np.zeros((len(texts), 384), dtype=np.float32)
    # L2 normalise for cosine similarity via dot product
    embeddings = model.encode(texts, normalize_embeddings=True)
    return embeddings

def embedding_to_blob(vec: np.ndarray) -> bytes:
    """Converts numpy array to binary blob for SQLite."""
    return vec.astype(np.float32).tobytes()

def blob_to_embedding(blob: bytes) -> np.ndarray:
    """Converts binary blob from SQLite back to numpy array."""
    return np.frombuffer(blob, dtype=np.float32)


class EmbeddingEngine:
    """Manages semantic search and deduplication across multiple books."""
    
    EMBED_BATCH_SIZE = 16

    async def find_duplicate_concepts(
        self,
        new_concept_label: str,
        new_concept_emb: np.ndarray,
        db,
        threshold: float = 0.88,
    ) -> Optional[str]:
        """
        Check if a concept with similar embedding already exists in dynamic_nodes.
        Returns existing concept_id if duplicate found, else None.
        """
        cursor = await db.execute(
            "SELECT concept_id, label, embedding FROM dynamic_nodes WHERE embedding IS NOT NULL"
        )
        rows = await cursor.fetchall()
        if not rows:
            return None

        # Build matrix from DB blobs
        embs = [blob_to_embedding(r["embedding"]) for r in rows]
        matrix = np.vstack(embs)
        
        # Dot product because vectors are L2-normalised
        scores = matrix @ new_concept_emb
        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])

        if best_score >= threshold:
            return rows[best_idx]["concept_id"]
        return None
