import sys
import os

try:
    from MLKgraph.utils.concept_normalizer import simple_similarity, find_similar_concept
except ImportError:
    # Fallbacks strictly for early testing environments without the full MLKgraph module installed
    def simple_similarity(a, b): return 0
    def find_similar_concept(c, g): return None

class ConfusionDetector:
    """
    Graph-Aware intelligence to detect when a student is confusing
    one concept for another mathematically similar or adjacent concept.
    """
    def __init__(self, graph):
        self.graph = graph
        
    def detect(self, concept: str, answer: str, signals: dict) -> dict:
        """
        Detects if the student is confusing the current concept with a neighboring or related concept.
        Returns a structured dictionary with confidence and assigned score.
        """
        confused_concept = None
        
        # Helper: Determine concept list depending on whether 'graph' is fully mocked or real
        concept_list = getattr(self.graph, 'concept_list', [])

        # 1. Linguistic Fast Path
        # If the student specifically mentions another known scientific term heavily
        for term in signals["scientific_terms"]:
            if term.lower() != concept.lower() and len(term) > 3:
                # Is this term actually a real concept in our graph?
                if concept_list:
                    for name in concept_list:
                        # Use our exact normalizer logic to check word overlap
                        if simple_similarity(term, name.lower()) > 0.8 and name.lower() != concept.lower():
                            confused_concept = name
                            break
                            
        # 2. Embedding / Standard Path
        # Direct fallback mechanism using normalizer if word overlap wasn't sufficient for just the token
        if not confused_concept and concept_list:
            match = find_similar_concept(answer, self.graph)
            if match and match.lower() != concept.lower():
                confused_concept = match

        if confused_concept:
            return {
                "confused_with": confused_concept,
                "confidence": 0.85,
                "score": 2  # Assign standard confusion penalty weight
            }
            
        return None
