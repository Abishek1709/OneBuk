class QuestionGenerator:
    """Generates reflective prompts to guide student thinking in progressive chains."""

    def __init__(self):
        # Maps Concepts to an array of questions forming a progressive thinking chain
        self.hint_chains = {
            "Electric Current": [
                # Q1: Basic recall and anchoring
                "What actually moves through the wire when a circuit is closed?",
                # Q2: Application and logic check
                "If current truly was 'used up', would the components further down the circuit still receive energy to work?",
                # Q3: Direct misconception correction
                "Think about what a battery provides. Is it manufacturing new electrons, or just providing the energy to push the ones already in the wire?"
            ],
            "Voltage": [
                "If you have a battery completely disconnected from a circuit, does it still have voltage?",
                "Does voltage physically flow out of the battery, or does it cause something else to flow?"
            ],
            "Resistance": [
                "Would a narrow wire have more or less resistance compared to a thick wire?",
                "What happens to the amount of current if the resistance suddenly increases?"
            ]
        }
        
    def generate_progressive_hint(self, concept: str, step: int = 1) -> str:
        """
        Retrieves the exact question in the progressive chain sequence.
        Since lists are zero-indexed, subtract 1 from the step.
        If out of bounds, returns the final, deepest question in the chain.
        """
        chain = self.hint_chains.get(concept)
        if not chain:
            return "Can you think of a real-world example that models this behavior?"
            
        index = max(0, step - 1)
        if index >= len(chain):
            index = len(chain) - 1
            
        return chain[index]
