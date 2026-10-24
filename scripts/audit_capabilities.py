import sys
sys.path.insert(0, r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk')
from backend.core.capability_registry import village_capabilities
import json

caps = village_capabilities.list_all_capabilities()
print(f"Total capabilities in registry: {len(caps)}")
for c in caps:
    mid = c['module_id']
    name = c['name']
    route = c['execution_route']
    acts = c['supported_activity_types']
    print(f"{mid} | {name} | {route} | {acts}")
