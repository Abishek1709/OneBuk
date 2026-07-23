"""
IAECLS — Primitive Builder (Upgraded)
─────────────────────────────────────
Converts LLM-extracted concept dicts into full knowledge graph nodes
matching the electric_circuits_graph.json schema.
"""

import re


def build_primitives(concepts):
    """
    Build full node structures from LLM-extracted concepts.
    
    Args:
        concepts: list of dicts from concept_detector (LLM or spaCy)
    
    Returns:
        list of fully-structured node dicts ready for graph integration
    """
    primitives = []
    id_counter = 1

    # Build dependency lookup for resolving prerequisite names to IDs
    name_to_id = {}
    for concept in concepts:
        node_id = f"ND_{str(id_counter).zfill(2)}"
        name_to_id[concept.get("name", "").lower()] = node_id
        id_counter += 1

    id_counter = 1
    for concept in concepts:
        node_id = f"ND_{str(id_counter).zfill(2)}"
        name = concept.get("name", f"Concept {id_counter}")

        # Resolve prerequisite names to node IDs
        prereq_names = concept.get("prerequisites", [])
        dependencies = []
        for prereq in prereq_names:
            dep_id = name_to_id.get(prereq.lower())
            if dep_id and dep_id != node_id:
                dependencies.append(dep_id)

        # Build formula structure
        raw_formula = concept.get("formula", "")
        formula_struct = {}
        if raw_formula and raw_formula.strip():
            formula_struct = {
                "primary": raw_formula,
                "derived_forms": [],
                "variables": _extract_variables(raw_formula),
                "units": []
            }

        # Build misconception structure
        raw_misconception = concept.get("misconception", "")
        misconceptions = []
        if raw_misconception and raw_misconception.strip():
            misconceptions.append({
                "id": f"MC_{node_id}_01",
                "belief": raw_misconception,
                "why_students_think_this": "Common intuitive reasoning.",
                "correction_logic": concept.get("definition", ""),
                "linked_future_concept": ""
            })

        primitive = {
            "id": node_id,
            "name": name,
            "subject": concept.get("subject", "General"),
            "chapter": concept.get("chapter", "Auto-Detected"),
            "concept_type": "theory",
            "difficulty": min(5, max(1, int(concept.get("difficulty", 2)))),
            "estimated_time": _estimate_time(concept.get("difficulty", 2)),
            "dependencies": dependencies,
            "core_principle": {
                "scientific_definition": concept.get("definition", f"The study of {name}."),
                "conceptual_explanation": concept.get("definition", ""),
                "laws_involved": [raw_formula] if raw_formula else [],
                "why_it_matters": f"Understanding {name} is essential for mastering this topic."
            },
            "misconceptions": misconceptions,
            "formula": formula_struct,
            "experimental_link": {}
        }

        primitives.append(primitive)
        id_counter += 1

    print(f"🧱 Built {len(primitives)} full node primitives")
    return primitives


def _extract_variables(formula):
    """Extract variable symbols from a formula string."""
    # Match single uppercase letters or common physics symbols
    symbols = re.findall(r'\b([A-Z][a-z]?)\b', formula)
    variables = []
    seen = set()
    for sym in symbols:
        if sym not in seen and len(sym) <= 2:
            seen.add(sym)
            variables.append({
                "symbol": sym,
                "meaning": sym,
                "unit": ""
            })
    return variables


def _estimate_time(difficulty):
    """Estimate learning time in minutes based on difficulty."""
    time_map = {1: 15, 2: 25, 3: 35, 4: 45, 5: 60}
    return time_map.get(int(difficulty), 30)