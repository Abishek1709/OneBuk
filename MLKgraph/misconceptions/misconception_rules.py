class MisconceptionRules:
    """
    Weighted, scoring-based rules engine for misconception detection.
    """
    def __init__(self):
        # We define a rules DB mapping a specific STEM concept to a list of weighted rules.
        # This could later be loaded from a JSON file.
        self.rules_db = {
            "Electric Current": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("has_storage", False) and signals["intent_flags"].get("mentions_battery", False),
                    "type": "STORAGE_CONFUSION",
                    "message": "Current is not stored in a battery; a battery provides the voltage (push) to move charge that is already in the wires.",
                    "confidence": 0.9,
                    "score": 3  # High impact rule
                },
                {
                    "condition": lambda signals: signals["intent_flags"].get("has_consumption", False),
                    "type": "CONSUMPTION_MISCONCEPTION",
                    "message": "Current is not used up; electrical energy is transferred, but current stays the same throughout a continuous series circuit.",
                    "confidence": 0.85,
                    "score": 3
                }
            ],
            "Voltage": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("has_flow", False),
                    "type": "FLOW_CONFUSION",
                    "message": "Voltage does not flow through wires. Current flows. Voltage is the electrical pressure across components.",
                    "confidence": 0.9,
                    "score": 3
                }
            ],
            "Resistance": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("thin_wire_low_R", False),
                    "type": "GEOMETRY_MISCONCEPTION",
                    "message": "Actually, thinner wires have HIGHER resistance because there is less 'space' for electrons to flow, similar to a narrow pipe resisting water flow more than a wide one.",
                    "confidence": 0.8,
                    "score": 2
                }
            ],
            "Ohm's Law": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("R_varies_with_V", False),
                    "type": "OHMIC_CONFUSION",
                    "message": "For an ohmic conductor, resistance R is a constant property of the material. Changing V or I does not change R; it only changes the ratio between them.",
                    "confidence": 0.85,
                    "score": 3
                }
            ],
            "Series Circuit": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("current_drop_successive", False),
                    "type": "ATTENUATION_MISCONCEPTION",
                    "message": "In a series circuit, current is the same at every point. It doesn't 'get used up' as it passes through resistors.",
                    "confidence": 0.9,
                    "score": 4
                }
            ],
            "Parallel Circuit": [
                {
                    "condition": lambda signals: signals["intent_flags"].get("more_resistors_more_total_R", False),
                    "type": "PARALLEL_ADDITION_ERROR",
                    "message": "Adding more resistors in parallel actually DECREASES the total resistance because you are providing more paths for the current to flow.",
                    "confidence": 0.9,
                    "score": 4
                }
            ]
        }
        
    def detect(self, concept: str, signals: dict) -> list:
        """
        Evaluate extracted signals against the rule base for a specific concept.
        Returns a list of structured misconceptions matched.
        """
        hits = []
        if concept in self.rules_db:
            for rule in self.rules_db[concept]:
                if rule["condition"](signals):
                    hits.append({
                        "type": rule["type"],
                        "message": rule["message"],
                        "confidence": rule["confidence"],
                        "score": rule["score"]
                    })
        return hits
