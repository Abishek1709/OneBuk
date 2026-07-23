"""
IAECLS — Global Aggregation Layer (Phase 2)
─────────────────────────────────────────────
Collects noisy LLM extractions from multiple chunks and groups them
by semantic similarity before submitting to the Consolidator.
"""

import json
from collections import defaultdict
import re

def normalize_text(text):
    """Basic text normalization for fuzzy matching."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', '', text)
    return " ".join(text.split())

def is_similar(name1, name2):
    """
    Checks if two concept names are semantically similar.
    In a full production environment, this could use embeddings.
    For local CPU constraint, we use normalized string subsets.
    """
    n1 = normalize_text(name1)
    n2 = normalize_text(name2)
    
    if not n1 or not n2:
        return False
        
    if n1 == n2:
        return True
        
    # Check if one is a strong substring of the other (e.g. "current" vs "electric current")
    if n1 in n2 or n2 in n1:
        # Prevent "Current" matching "Current Density" if they are distinct topics, 
        # but for aggregation we favor over-clustering; the Consolidator resolves conflicts.
        return True
        
    return False

def cluster_similar_concepts(extracted_outputs):
    """
    Takes a list of raw validation dictionaries from multiple chunks.
    Groups concepts that appear to be the same underlying entity.
    
    Args:
        extracted_outputs: list of dicts: {concepts: [], formulas: [], examples: [], relationships: []}
        
    Returns:
        A dict containing:
        {
           "concept_clusters": {
               "canonical_name": [list of raw concept dicts across chunks]
           },
           "global_formulas": [...],
           "global_examples": [...],
           "global_relationships": [...]
        }
    """
    clusters = defaultdict(list)
    global_formulas = []
    global_examples = []
    global_relationships = []
    
    cluster_keys = []
    
    for output in extracted_outputs:
        if not output: continue
        
        # 1. Aggregate Concepts via Fuzzy Clustering
        for concept in output.get("concepts", []):
            name = concept.get("name", "")
            if not name: continue
            
            matched_key = None
            for key in cluster_keys:
                if is_similar(name, key):
                    matched_key = key
                    break
            
            if matched_key:
                clusters[matched_key].append(concept)
            else:
                cluster_keys.append(name)
                clusters[name].append(concept)
                
        # 2. Collect other data directly for Global Resolution
        global_formulas.extend(output.get("formulas", []))
        global_examples.extend(output.get("examples", []))
        global_relationships.extend(output.get("relationships", []))
        
    return {
        "concept_clusters": dict(clusters),
        "global_formulas": global_formulas,
        "global_examples": global_examples,
        "global_relationships": global_relationships
    }
