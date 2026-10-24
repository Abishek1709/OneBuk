path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\backend\core\governor.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = 'is_circuit_domain = target_concept.startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower()'
replacement = 'is_circuit_domain = str(concept_id or "").startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower()'

assert target in content, "Target not found in governor.py"
content = content.replace(target, replacement, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: governor.py line 864 fixed to use concept_id")
