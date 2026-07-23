def select_next_concept(
    graph:          dict,
    bkt_scores:     dict,
    interpretation: dict,
    student_state:  dict
) -> str:
    """
    Priority order:
    1. Misconception → stay and correct
    2. Guess         → simplify (go to first weak prerequisite)
    3. Partial       → go to immediate prerequisite
    4. Correct but BKT < 0.8 → reinforce same concept
    5. Correct and BKT >= 0.8 → advance to next unlocked node
    """
    concept = interpretation.get("concept")
    itype   = interpretation.get("type", "guess")

    # Priority 1 — Misconception: must correct before moving
    if itype == "misconception" and concept:
        return concept

    # Priority 2 — Guess: go to the weakest prerequisite first
    if itype == "guess" and concept:
        prereqs = graph.get(concept, {}).get("depends_on", [])
        if prereqs:
            return min(prereqs, key=lambda n: bkt_scores.get(n, 0))
        return concept

    # Priority 3 — Partial: immediate prerequisite
    if itype == "partial" and concept:
        return get_prerequisite(concept, graph, bkt_scores)

    # Priority 4 — Correct but not yet mastered
    if concept and bkt_scores.get(concept, 0) < 0.8:
        return concept

    # Priority 5 — Mastered: advance
    return get_next_unlocked_node(graph, bkt_scores)


def get_prerequisite(concept: str, graph: dict, bkt_scores: dict) -> str:
    """Returns the immediate unmastered prerequisite, or concept itself."""
    prereqs = graph.get(concept, {}).get("depends_on", [])
    unmastered = [p for p in prereqs if bkt_scores.get(p, 0) < 0.8]
    if not unmastered:
        return concept
    return min(unmastered, key=lambda n: bkt_scores.get(n, 0))


def get_next_unlocked_node(graph: dict, bkt_scores: dict) -> str:
    """
    Returns the next node whose prerequisites are all mastered (>= 0.8)
    but which is not itself mastered yet.
    """
    for node, meta in graph.items():
        if bkt_scores.get(node, 0) >= 0.8:
            continue
        prereqs = meta.get("depends_on", [])
        if all(bkt_scores.get(p, 0) >= 0.8 for p in prereqs):
            return node
    
    # If everything is mastered, or no clear next, return first unmastered or last node
    for node in graph:
        if bkt_scores.get(node, 0) < 0.8:
            return node
            
    return list(graph.keys())[-1] if graph else "unknown"

# --- Part 2 Integration: Brain Map Active Layer ---

def select_next_from_brain_map(
    bkt_scores: dict,
    graph:      dict
) -> str:
    """
    Uses Brain Map node state as the source of truth for concept selection.
    Priority:
    1. Active nodes (0.4 <= BKT < 0.8) — reinforce these first
    2. Unlocked nodes (all prereqs mastered, not yet active)
    3. Nodes with unmastered prerequisites — teach prereqs first
    """

    # Priority 1: reinforce partially-known nodes
    active_nodes = [
        n for n in graph
        if 0.4 <= bkt_scores.get(n, 0) < 0.8
    ]
    if active_nodes:
        # Pick the one closest to mastery
        return max(active_nodes, key=lambda n: bkt_scores.get(n, 0))

    # Priority 2: find next unlocked node
    for node, meta in graph.items():
        if bkt_scores.get(node, 0) >= 0.8:
            continue  # already mastered
        prereqs = meta.get("depends_on", [])
        if all(bkt_scores.get(p, 0) >= 0.8 for p in prereqs):
            return node

    # Priority 3: find weakest unmastered prerequisite
    for node in graph:
        if bkt_scores.get(node, 0) < 0.8:
            prereqs = graph[node].get("depends_on", [])
            for prereq in prereqs:
                if bkt_scores.get(prereq, 0) < 0.8:
                    return prereq

    return list(graph.keys())[0] if graph else "unknown"
