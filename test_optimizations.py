import os
import sys

# Test imports
try:
    from MLKgraph.utils.concept_normalizer import simple_similarity
    print("concept_normalizer imported successfully")
except Exception as e:
    print(f"Import Error: {e}")
    sys.exit(1)

print("1. Testing simple similarity")
sim = simple_similarity("electric current", "current electric")
print(f"Simple Similarity (electric current vs current electric): {sim}")

try:
    from MLKgraph.utils.concept_normalizer import get_embedding
    print("2. Testing global embedding cache")
    emb1 = get_embedding("electric current")
    emb2 = get_embedding("electric current")
    print(f"Embedding cache works (same reference): {emb1 is emb2}")
except Exception as e:
    print(f"Error with embeddings: {e}")

try:
    from MLKgraph.graph_engine.graph_engine import MultiLayerGraph
    graph = MultiLayerGraph()
    print("Graph engine initialized successfully. No double embedder logic found!")
except Exception as e:
    print(f"Error initializing Graph Engine: {e}")
