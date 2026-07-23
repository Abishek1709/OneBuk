import json
import os
from MLKgraph.utils.concept_normalizer import normalize_concept

GRAPH_PATH = "MLKgraph/graphs/science_concept_graph.json"


# ---------------------------------
# LOAD GRAPH
# ---------------------------------

def load_graph():

    if not os.path.exists(GRAPH_PATH):
        return {}

    with open(GRAPH_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------
# SAVE GRAPH
# ---------------------------------

def save_graph(graph):

    with open(GRAPH_PATH, "w", encoding="utf-8") as f:
        json.dump(graph, f, indent=2)


# ---------------------------------
# GENERATE NEW NODE ID
# ---------------------------------

def generate_new_id(graph):

    if not graph:
        return "EC_01"

    numbers = []

    for k in graph.keys():
        try:
            numbers.append(int(k.split("_")[1]))
        except:
            continue

    new_num = max(numbers) + 1

    return f"EC_{str(new_num).zfill(2)}"


# ---------------------------------
# CHECK IF CONCEPT ALREADY EXISTS
# ---------------------------------

def concept_exists(graph, concept_name):

    concept_name = concept_name.lower()

    for node in graph.values():
        if node["name"].lower() == concept_name:
            return True

    return False


# ---------------------------------
# MAIN INTEGRATION FUNCTION
# ---------------------------------

def integrate_concepts(primitives, subject="Science", chapter="Auto Generated"):

    graph = load_graph()

    added = 0
    skipped = 0
    processed_nodes = []

    for primitive in primitives:

        raw_concept = primitive["concept"]

        # Normalize using AI normalizer
        concept_name = normalize_concept(raw_concept, graph)

        if concept_name is None:
            skipped += 1
            continue

        # Check duplicate after normalization
        existing_id = None
        for nid, node in graph.items():
            if node["name"].lower() == concept_name.lower():
                existing_id = nid
                break
                
        if existing_id:
            skipped += 1
            processed_nodes.append({"node_id": existing_id, "name": concept_name})
            continue

        node_id = generate_new_id(graph)

        graph[node_id] = {
            "name": concept_name,
            "subject": subject,
            "chapter": chapter,
            "concept_type": primitive.get("type", "definition")
        }

        added += 1
        processed_nodes.append({"node_id": node_id, "name": concept_name})

    save_graph(graph)

    print("Graph Integration Complete")
    print(f"Concepts Added : {added}")
    print(f"Concepts Skipped : {skipped}")
    
    return processed_nodes