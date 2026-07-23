from MLKgraph.graph_engine import MultiLayerGraph
from MLKgraph.graph_engine.decision_engine import DecisionEngine


# -----------------------------
# MOCK GRAPH
# -----------------------------
graph = MultiLayerGraph()

graph.graph = {
    "Electric Charge": {
        "prerequisites": [],
        "next": ["Electric Current"]
    },
    "Electric Current": {
        "prerequisites": ["Electric Charge"],
        "next": ["Voltage"]
    },
    "Voltage": {
        "prerequisites": ["Electric Current"],
        "next": []
    }
}

# -----------------------------
# STUDENT STATE
# -----------------------------
student_state = {
    "Electric Charge": 0.9,
    "Electric Current": 0.2
}

engine = DecisionEngine(graph)

# -----------------------------
# TEST
# -----------------------------
result = engine.decide_next_step(student_state, "Electric Current")

print(result)

