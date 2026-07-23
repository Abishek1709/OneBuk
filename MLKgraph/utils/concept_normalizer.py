import spacy
import re
import numpy as np
import os
# from sentence_transformers import SentenceTransformer

# Offline mode
os.environ["TRANSFORMERS_OFFLINE"] = "1"

# load models
nlp = spacy.load("en_core_web_sm")

MODEL_PATH = "./local_model"
if not os.path.exists(MODEL_PATH):
    pass # raise Exception("Local model not found. Run download script first.")

# embedder = SentenceTransformer(MODEL_PATH)
embedding_cache = {}

def get_embedding(text):
    # Mocking embedding to avoid loading PyTorch inside Flask (which causes thread deadlocks)
    if text not in embedding_cache:
        import numpy as np
        embedding_cache[text] = np.zeros(384)
    return embedding_cache[text]

def simple_similarity(a, b):
    a_words = set(a.split())
    b_words = set(b.split())
    
    if not a_words or not b_words:
        return 0
        
    overlap = len(a_words & b_words)
    total = len(a_words | b_words)
    
    return overlap / total

STOP_WORDS = {
    "the","a","an","this","that","these","those",
    "example","type","kind","method","system","process"
}


# -----------------------------
# CLEAN TEXT
# -----------------------------

def clean_phrase(text):

    text = text.lower()
    text = re.sub(r'[^a-z\s]', '', text)

    words = text.split()
    words = [w for w in words if w not in STOP_WORDS]

    return " ".join(words)


# -----------------------------
# LEMMATIZATION
# -----------------------------

def lemmatize(text):

    doc = nlp(text)
    words = [token.lemma_ for token in doc]

    return " ".join(words)


# -----------------------------
# VECTOR SIMILARITY
# -----------------------------

def cosine_similarity(a, b):

    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


# -----------------------------
# FIND SIMILAR CONCEPT (FAST)
# -----------------------------

def find_similar_concept(concept, graph):

    # Fast path: Simple text similarity match
    for name in graph.concept_list:
        clean_name = lemmatize(clean_phrase(name))
        score = simple_similarity(concept, clean_name)
        if score > 0.6:
            return name

    # Slow path: Disabled to prevent PyTorch Flask thread deadlock
    return None


# -----------------------------
# MAIN NORMALIZER
# -----------------------------

def normalize_concept(raw_concept, graph=None):

    concept = clean_phrase(raw_concept)

    if len(concept) < 3:
        return None

    concept = lemmatize(concept)

    if graph:

        match = find_similar_concept(concept, graph)

        # ✅ HIGH CONFIDENCE
        if match:
            return {
                "status": "SUCCESS",
                "concept": match,
                "confidence": 1.0
            }

        # ⚠️ LOW CONFIDENCE → LLM later
        return {
            "status": "LOW_CONFIDENCE",
            "input": raw_concept,
            "processed": concept,
            "best_guess": None,
            "confidence": 0.0
        }

    return {
        "status": "RAW",
        "concept": concept.title()
    }