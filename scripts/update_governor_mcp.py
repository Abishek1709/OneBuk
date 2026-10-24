import re

path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\backend\core\governor.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target1 = '''        # Record procedural circuit state if present
        if circuit_state:
            try:
                self.mcp.record_procedural_circuit_event(student_id, session_id, circuit_state)
            except Exception as e:
                print(f"⚠️ MCP circuit state recording error: {e}")'''

replacement1 = '''        # Record procedural circuit state ONLY if current domain is actually circuits/electricity
        is_circuit_domain = target_concept.startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower()
        if circuit_state and is_circuit_domain:
            try:
                self.mcp.record_procedural_circuit_event(student_id, session_id, circuit_state)
            except Exception as e:
                print(f"⚠️ MCP circuit state recording error: {e}")'''

target2 = '''        # Recall relevant memories from MCP (e.g. recent circuit lab experiments)
        recalled_memories = []
        try:
            recalled_memories = self.mcp.recall(
                student_id=student_id,
                query=user_message,
                memory_types=[MemoryType.PROCEDURAL_LAB.value, MemoryType.EPISODIC_CONSOLIDATED.value],
                limit=3
            )
        except Exception as e:
            print(f"⚠️ MCP recall error: {e}")'''

replacement2 = '''        # Recall relevant memories from MCP scoped to active learning domain
        recalled_memories = []
        try:
            tag_filter = None
            if target_concept.startswith("EC") or "circuit" in str(topic_id or "").lower() or "electr" in str(topic_id or "").lower():
                tag_filter = ["circuit_simulation", "user", "assistant"]
            elif target_concept.startswith("MATT") or "matter" in str(topic_id or "").lower():
                tag_filter = ["particle_kinetics", "matter_simulation", "user", "assistant"]
            elif target_concept.startswith("OPT") or "optic" in str(topic_id or "").lower():
                tag_filter = ["ray_optics", "user", "assistant"]
            elif target_concept.startswith("MAG") or "magnet" in str(topic_id or "").lower():
                tag_filter = ["lorentz_field", "user", "assistant"]
            else:
                tag_filter = ["user", "assistant"]

            recalled_memories = self.mcp.recall(
                student_id=student_id,
                query=user_message,
                memory_types=[MemoryType.PROCEDURAL_LAB.value, MemoryType.EPISODIC_CONSOLIDATED.value],
                limit=3,
                concept_id=target_concept,
                tag_filter=tag_filter,
                require_query_match=True
            )
        except Exception as e:
            print(f"⚠️ MCP recall error: {e}")'''

target1_lf = target1.replace('\r\n', '\n')
replacement1_lf = replacement1.replace('\r\n', '\n')
target2_lf = target2.replace('\r\n', '\n')
replacement2_lf = replacement2.replace('\r\n', '\n')
content_lf = content.replace('\r\n', '\n')

assert target1_lf in content_lf, "Target 1 not found in governor.py"
assert target2_lf in content_lf, "Target 2 not found in governor.py"

content_lf = content_lf.replace(target1_lf, replacement1_lf, 1)
content_lf = content_lf.replace(target2_lf, replacement2_lf, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content_lf)

print("SUCCESS: governor.py updated with scoped MCP recall and recording")
