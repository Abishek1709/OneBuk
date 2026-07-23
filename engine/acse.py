import sqlite3
from engine.db import get_connection

ACSE_THRESHOLD = 0.35

class ACSEAlert:
    def __init__(self, concept, risk_score, root_causes, recommended_action):
        self.concept = concept
        self.risk_score = risk_score
        self.root_causes = root_causes
        self.recommended_action = recommended_action

    def __repr__(self):
        return f"<ACSEAlert concept={self.concept} risk={self.risk_score:.2f}>"

def get_all_ancestors(concept_id, conn):
    """
    Returns a set of all nodes that concept_id depends on directly or indirectly.
    """
    ancestors = set()
    to_visit = [concept_id]
    
    cursor = conn.cursor()
    while to_visit:
        current = to_visit.pop(0)
        cursor.execute("""
            SELECT depends_on_node_id 
            FROM node_dependencies 
            WHERE node_id = ?
        """, (current,))
        deps = [row[0] for row in cursor.fetchall()]
        for dep in deps:
            if dep not in ancestors:
                ancestors.add(dep)
                to_visit.append(dep)
    return ancestors

def compute_propagation_risk(concept_y, student_id, conn):
    """
    Computes propagation risk score for concept_y based on the mastery of its ancestors.
    """
    ancestors = get_all_ancestors(concept_y, conn)
    if not ancestors:
        return 0.0

    cursor = conn.cursor()
    # Fetch mastery scores (M_t or mastery_score) for all ancestors
    placeholders = ",".join("?" for _ in ancestors)
    query = f"""
        SELECT node_id, M_t, mastery_score 
        FROM student_node_state 
        WHERE student_id = ? AND node_id IN ({placeholders})
    """
    cursor.execute(query, [student_id] + list(ancestors))
    rows = cursor.fetchall()
    
    mastery_map = {}
    for r in rows:
        m_t = r["M_t"] if r["M_t"] is not None else (r["mastery_score"] or 20.0)
        mastery_map[r["node_id"]] = m_t

    # Calculate risk: weight is uniform 1.0 / len(ancestors) to keep risk normalized [0, 1]
    weight = 1.0 / len(ancestors)
    risk = 0.0
    for ancestor in ancestors:
        m_x = mastery_map.get(ancestor, 20.0)  # Default prior mastery if not found
        risk += (1.0 - m_x / 100.0) * weight
        
    return risk

def identify_root_causes(concept_y, student_id, conn):
    """
    Identifies which ancestor nodes are causing the risk (e.g. mastery < 60).
    """
    ancestors = get_all_ancestors(concept_y, conn)
    if not ancestors:
        return []

    cursor = conn.cursor()
    placeholders = ",".join("?" for _ in ancestors)
    query = f"""
        SELECT sns.node_id, n.name, sns.M_t, sns.mastery_score 
        FROM student_node_state sns
        JOIN nodes n ON sns.node_id = n.node_id
        WHERE sns.student_id = ? AND sns.node_id IN ({placeholders})
    """
    cursor.execute(query, [student_id] + list(ancestors))
    rows = cursor.fetchall()
    
    root_causes = []
    for r in rows:
        m_t = r["M_t"] if r["M_t"] is not None else (r["mastery_score"] or 20.0)
        if m_t < 60.0:
            root_causes.append({"node_id": r["node_id"], "name": r["name"], "mastery": m_t})
            
    return root_causes

def run_acse(student_id):
    """
    Scans all unreached concepts and computes propagation risk.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Find unreached/locked nodes
    cursor.execute("""
        SELECT node_id FROM student_node_state
        WHERE student_id = ? AND (status = 'LOCKED' OR status = 'READY')
    """, (student_id,))
    unreached = [row[0] for row in cursor.fetchall()]

    alerts = []
    for node_id in unreached:
        rp = compute_propagation_risk(node_id, student_id, conn)
        if rp > ACSE_THRESHOLD:
            # Get node name
            cursor.execute("SELECT name FROM nodes WHERE node_id = ?", (node_id,))
            name_row = cursor.fetchone()
            node_name = name_row[0] if name_row else node_id
            
            roots = identify_root_causes(node_id, student_id, conn)
            
            causes_str = ", ".join(f"{c['name']} ({c['mastery']:.0f}%)" for c in roots)
            recommended_action = f"Reinforce prerequisite(s) [{causes_str}] before proceeding to {node_name}."
            
            alerts.append(ACSEAlert(
                concept=node_name,
                risk_score=rp,
                root_causes=roots,
                recommended_action=recommended_action
            ))

    conn.close()
    alerts.sort(key=lambda a: a.risk_score, reverse=True)
    return alerts
