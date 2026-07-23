def flatten_graph(nested_graph):
    """
    Converts a nested graph {subject: {chapter: [nodes]}} 
    into a flat dictionary {concept_name: node_data}.
    """
    flat_graph = {}
    if not isinstance(nested_graph, dict):
        return flat_graph
        
    for subject, chapters in nested_graph.items():
        if not isinstance(chapters, dict):
            continue
        for chapter, nodes in chapters.items():
            if not isinstance(nodes, list):
                continue
            for node in nodes:
                name = node.get("name", node.get("id"))
                if name:
                    flat_graph[name] = node
    return flat_graph
