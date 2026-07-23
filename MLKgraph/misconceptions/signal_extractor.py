import re

class SignalExtractor:
    """Extracts structured linguistic intelligence from raw student answers using lightweight NLP."""
    
    def __init__(self):
        # Extend as needed for your specific STEM domains
        self.negation_words = {"not", "no", "never", "doesn't", "dont", "don't", "isn't", "isnt", "won't", "cant", "cannot"}
        
        # Domain-specific vocabulary
        self.scientific_terms = {
            "current", "voltage", "power", "energy", "circuit",
            "battery", "wire", "resistance", "electrons", "charge",
            "flow", "flows", "stored", "store", "used", "consumed",
            "moves", "moving", "push", "pushes"
        }

    def extract(self, answer: str) -> dict:
        """
        Parses text and returns structured signals: tokens, keywords, negations,
        identified scientific terms, and intent flags.
        """
        # Cleanup
        clean_text = answer.lower()
        clean_text = re.sub(r'[^\w\s]', '', clean_text)
        tokens = clean_text.split()
        
        keywords = []
        negations = []
        found_terms = []
        
        for token in tokens:
            if token in self.negation_words:
                negations.append(token)
            if token in self.scientific_terms:
                found_terms.append(token)
            if len(token) > 3 and token not in self.negation_words and token not in self.scientific_terms:
                keywords.append(token)
                
        # Boolean intent flags (powerful for our scoring rule engine)
        intent_flags = {
            "has_flow": any(t in tokens for t in ["flow", "flows", "move", "moves", "moving"]),
            "has_storage": any(t in tokens for t in ["store", "stored", "inside", "hold", "holds"]),
            "has_consumption": any(t in tokens for t in ["use", "used", "consume", "consumed", "depleted"]),
            "mentions_battery": "battery" in found_terms,
            "mentions_wire": "wire" in found_terms,
            "mentions_voltage": "voltage" in found_terms,
            "mentions_current": "current" in found_terms
        }
        
        return {
            "tokens": tokens,
            "keywords": keywords,
            "negations": negations,
            "scientific_terms": found_terms,
            "intent_flags": intent_flags,
            "raw": answer
        }
