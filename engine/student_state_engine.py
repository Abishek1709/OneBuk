from collections import defaultdict

def derive_student_state(session_memory: dict) -> dict:
    """
    Input:  session_memory (the SessionMemory object's dict form)
    Output: structured state used by all downstream components
    """
    history = session_memory.get("interaction_history", [])
    bkt     = session_memory.get("bkt_scores", {})

    return {
        "level":            _estimate_level(history, bkt),
        "weak_concepts":    _extract_weak_nodes(bkt),
        "strong_concepts":  _extract_mastered_nodes(bkt),
        "confidence_trend": _compute_trend(history),
        "misconceptions":   _extract_misconceptions(history),
        "total_turns":      len(history),
        "stuck_nodes":      _find_stuck_nodes(history),
    }


def _estimate_level(history: list, bkt: dict) -> str:
    if not history:
        return "unknown"
    avg_bkt = sum(bkt.values()) / max(len(bkt), 1)
    correct_rate = sum(1 for h in history if h.get("type") == "correct") / max(len(history), 1)
    if avg_bkt >= 0.85 and correct_rate >= 0.85:
        return "advanced"
    if avg_bkt >= 0.7 and correct_rate >= 0.7:
        return "intermediate"
    return "beginner"


def _extract_weak_nodes(bkt: dict) -> list:
    return [node for node, score in bkt.items() if score < 0.4]


def _extract_mastered_nodes(bkt: dict) -> list:
    return [node for node, score in bkt.items() if score >= 0.8]


def _compute_trend(history: list, window: int = 5) -> str:
    """Returns: improving | declining | stable"""
    if len(history) < 3:
        return "stable"
    recent = history[-window:]
    correct = [1 if h.get("type") == "correct" else 0 for h in recent]
    if correct[-1] > correct[0]:
        return "improving"
    if correct[-1] < correct[0]:
        return "declining"
    return "stable"


def _extract_misconceptions(history: list) -> list:
    return list({h["misconception_tag"] for h in history
                 if h.get("misconception_tag")})


def _find_stuck_nodes(history: list, threshold: int = 3) -> list:
    """Nodes where the student failed >= threshold times consecutively."""
    fail_counts = defaultdict(int)
    for h in history:
        if h.get("type") in ("misconception", "guess"):
            fail_counts[h.get("concept", "")] += 1
        else:
            fail_counts[h.get("concept", "")] = 0
    return [node for node, count in fail_counts.items() if count >= threshold]
