CONCEPT_MAP = {
    "Physics": {
        "Ohm's Law": ["ohm", "voltage", "current", "resistance", "v=ir", "circuit"],
        "Electric Current": ["current", "flow of charge", "ampere", "electron flow"],
        "Voltage": ["voltage", "potential difference", "volt", "battery", "cell"],
        "Force": ["force", "push", "pull", "newton", "f=ma"],
        "Motion": ["motion", "speed", "velocity", "displacement", "distance"],
        "Acceleration": ["acceleration", "change in velocity", "rate of speed"],
        "Light": ["light", "reflection", "refraction", "mirror", "lens", "prism"],
        "Magnetism": ["magnet", "magnetic field", "pole", "induction"],
    },
    "Chemistry": {
        "Atom": ["atom", "nucleus", "proton", "neutron", "electron"],
        "Molecule": ["molecule", "chemical bond", "compound"],
        "Acid & Base": ["acid", "base", "ph value", "litmus", "neutralization"],
        "Periodic Table": ["periodic table", "element", "atomic number", "valency"],
        "Chemical Reaction": ["reaction", "oxidation", "reduction", "equation"],
    },
    "Biology": {
        "Cell": ["cell", "nucleus", "organelle", "mitochondria", "cell wall"],
        "Photosynthesis": ["photosynthesis", "chlorophyll", "stomata", "glucose", "sunlight"],
        "Respiration": ["respiration", "breathing", "atp", "oxygen", "co2"],
        "DNA": ["dna", "gene", "chromosome", "heredity"],
        "Digestion": ["digestion", "stomach", "enzyme", "food pipe", "intestine"],
    },
    "Mathematics": {
        "Quadratic Equations": ["quadratic", "square", "parabola", "roots", "discriminant"],
        "Linear Equations": ["linear equation", "variable", "line", "slope"],
        "Trigonometry": ["trigonometry", "sin", "cos", "tan", "theta", "triangle"],
        "Probability": ["probability", "chance", "event", "outcome"],
        "Statistics": ["statistics", "mean", "median", "mode", "data"],
        "Pythagoras Theorem": ["pythagoras", "hypotenuse", "right triangle"],
        "Area & Volume": ["area", "volume", "surface area", "cylinder", "sphere", "cone"],
    }
}

import re

def get_concept_and_subject(text: str) -> tuple:
    """
    Returns (concept_name, subject) if found in dictionary.
    Returns (None, "Unknown") otherwise.
    """
    text_lower = text.lower()
    for subject, concepts in CONCEPT_MAP.items():
        for concept, keywords in concepts.items():
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                    return concept, subject
    return None, "Unknown"
