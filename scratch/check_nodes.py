import json
import os

paths = [
    r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\DATA\electric_circuits_graph.json",
    r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\DATA\dynamic_graph.json",
    r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\data\physics_graph.json"
]

for p in paths:
    if os.path.exists(p):
        print("File:", p)
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    print("  Keys:", list(data.keys()))
                    # Look inside categories or nodes
                    for key in data.keys():
                        val = data[key]
                        if isinstance(val, dict):
                            print(f"  Key '{key}' keys: {list(val.keys())[:10]}")
                            if "nodes" in val:
                                print(f"    nodes count in '{key}': {len(val['nodes'])}")
                            if "modules" in val:
                                print(f"    modules count in '{key}': {len(val['modules'])}")
                        elif isinstance(val, list):
                            print(f"  Key '{key}' length: {len(val)}")
                            if len(val) > 0:
                                print(f"    Sample: {val[:2]}")
        except Exception as e:
            print("  Error:", e)
