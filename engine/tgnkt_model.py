import json
import torch
import torch.nn as nn
from torch_geometric.nn import SAGEConv
from engine.db import get_connection

class TGNKT(nn.Module):
    def __init__(self, node_feature_dim=11, hidden_dim=64):
        super().__init__()
        # Two-layer GraphSAGE
        self.sage1 = SAGEConv(node_feature_dim, hidden_dim)
        self.sage2 = SAGEConv(hidden_dim, hidden_dim)
        
        # Mastery prediction head
        self.mastery_head = nn.Linear(hidden_dim, 1)      # -> P(L_t)
        
        # Decay rate prediction head (per-concept)
        self.decay_head = nn.Sequential(
            nn.Linear(hidden_dim, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()                                   # -> lambda_v in [0, 1]
        )
    
    def forward(self, x, edge_index):
        # Layer 1
        h1 = torch.relu(self.sage1(x, edge_index))
        # Layer 2
        h2 = torch.relu(self.sage2(h1, edge_index))
        
        # Heads
        P_L = torch.sigmoid(self.mastery_head(h2))        # mastery posterior
        lambda_v = self.decay_head(h2) * 0.11 + 0.01     # scale to [0.01, 0.12]
        
        return P_L, lambda_v, h2

# Global model instance
_model = None

def get_tgnkt_model():
    global _model
    if _model is None:
        _model = TGNKT(node_feature_dim=11, hidden_dim=64)
        _model.eval()  # Default to evaluation mode
    return _model

def run_tgnkt_inference(student_id):
    """
    Retrieves student states, runs GNN forward pass, and updates student_node_state.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Fetch all student node states
    cursor.execute("""
        SELECT node_id, p_learned, S_t, M_t, delta_t, error_type_vec, centrality, depth
        FROM student_node_state
        WHERE student_id = ?
    """, (student_id,))
    
    rows = cursor.fetchall()
    if not rows:
        conn.close()
        return

    node_ids = []
    features_list = []
    
    for row in rows:
        node_ids.append(row["node_id"])
        
        # Features: [P_L_t, S_t, M_t, delta_t, err_0, err_1, err_2, err_3, err_4, centrality, depth]
        p_l = row["p_learned"] or 0.2
        s_t = row["S_t"] or 1.0
        m_t = row["M_t"] or (p_l * s_t * 100)
        dt = row["delta_t"] or 0.0
        cent = row["centrality"] or 0.0
        dep = row["depth"] or 0
        
        try:
            err_vec = json.loads(row["error_type_vec"] or "[0,0,0,0,0]")
        except Exception:
            err_vec = [0, 0, 0, 0, 0]
            
        feat = [p_l, s_t, m_t, dt] + err_vec + [cent, dep]
        features_list.append(feat)

    node_to_idx = {node_id: idx for idx, node_id in enumerate(node_ids)}
    
    # 2. Fetch dependencies to build edge_index
    placeholders = ",".join("?" for _ in node_ids)
    cursor.execute(f"""
        SELECT node_id, depends_on_node_id 
        FROM node_dependencies 
        WHERE node_id IN ({placeholders}) AND depends_on_node_id IN ({placeholders})
    """, node_ids + node_ids)
    
    edges = cursor.fetchall()
    
    sources = []
    targets = []
    for dest, src in edges:
        if src in node_to_idx and dest in node_to_idx:
            # prerequisite flow: src -> dest
            sources.append(node_to_idx[src])
            targets.append(node_to_idx[dest])
            
    # PyTorch Tensors
    x = torch.tensor(features_list, dtype=torch.float)
    if sources:
        edge_index = torch.tensor([sources, targets], dtype=torch.long)
    else:
        edge_index = torch.empty((2, 0), dtype=torch.long)

    # 3. Model Inference
    model = get_tgnkt_model()
    with torch.no_grad():
        P_L, lambda_v, _ = model(x, edge_index)

    # 4. Save results back to database
    for idx, node_id in enumerate(node_ids):
        pred_p_l = float(P_L[idx].item())
        pred_lambda = float(lambda_v[idx].item())
        
        # Calculate new M_t using new predictions
        s_t = features_list[idx][1]
        new_M_t = pred_p_l * s_t * 100.0
        
        cursor.execute("""
            UPDATE student_node_state
            SET p_learned = ?,
                lambda_v = ?,
                M_t = ?,
                mastery_score = ?
            WHERE student_id = ? AND node_id = ?
        """, (pred_p_l, pred_lambda, new_M_t, new_M_t, student_id, node_id))
        
    conn.commit()
    conn.close()
