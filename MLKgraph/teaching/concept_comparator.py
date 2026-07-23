class ConceptComparator:
    """Generates clear, parallel-structured distinctions between confused concepts."""
    
    def __init__(self):
        self.definitions = {
            "Electric Current": "the continuous flow of electric charge through a conductor",
            "Voltage": "the electrical force or pressure that pushes the charge",
            "Resistance": "the opposition to the flow of charge",
            "Power": "the rate at which electrical energy is transferred"
        }

    def compare(self, base_concept: str, confused_concept: str) -> str:
        """
        Takes two concept names and returns a structured comparison string.
        """
        def1 = self.definitions.get(base_concept, "the property of " + base_concept)
        def2 = self.definitions.get(confused_concept, "the property of " + confused_concept)

        return (
            f"It's easy to confuse them, but they are different. "
            f"Specifically, {base_concept} is {def1}, whereas {confused_concept} is {def2}."
        )
