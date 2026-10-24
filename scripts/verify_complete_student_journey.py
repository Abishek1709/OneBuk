import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def run_step(title, fn):
    print(f"\n==================================================")
    print(f"STEP: {title}")
    print(f"==================================================")
    res = fn()
    print(f"--> PASS: {title}")
    return res

# 1. Active Topic Switch to Matter
def step_1_switch_to_matter():
    payload = {
        "student_id": 1,
        "book_id": "39",
        "topic_id": "matter",
        "topic_label": "Matter in Our Surroundings",
        "subject": "Science",
        "default_concept": "MATT_01"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/topic/active",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res = json.loads(urllib.request.urlopen(req).read().decode())
    assert res.get("topic_id") == "matter"
    assert res.get("current_concept_id") == "MATT_01"
    print(f"Active Topic: {res.get('topic_label')} ({res.get('topic_id')}), Concept: {res.get('current_concept_id')}")
    return res

# 2. Turn 1: Direct Teaching Request
session_id = f"sess_journey_matter_{int(time.time())}"
def step_2_chat_direct_teaching():
    payload = {
        "session_id": session_id,
        "student_id": 1,
        "concept_id": "MATT_01",
        "topic_id": "matter",
        "book_id": "39",
        "message": "you have to teach me about particles",
        "format": "sse"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat/message/stream",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    stage1 = None
    coach_resp = ""
    with urllib.request.urlopen(req) as resp:
        lines = resp.read().decode('utf-8').split('\n')
        for i, line in enumerate(lines):
            if 'stage1_grounding' in line and i + 1 < len(lines):
                stage1 = json.loads(lines[i+1].replace('data: ', ''))
            elif 'event: done' in line and i + 1 < len(lines):
                done_data = json.loads(lines[i+1].replace('data: ', ''))
                coach_resp = done_data.get('coach_response', '')

    assert stage1 is not None, "Missing stage1 event!"
    print("Stage 1 Grounding:")
    print(f" - Concept: {stage1.get('concept_id')} ({stage1.get('concept_name')})")
    print(f" - Teaching Move: {stage1.get('teaching_move')}")
    print(f" - Strategy: {stage1.get('pedagogical_strategy')}")
    print(f" - Goal: {stage1.get('conversational_goal')}")
    print(f" - Recalled Memories: {stage1.get('recalled_memories')}")

    # Assertions
    assert stage1.get('conversational_goal') == 'DIRECT_TEACHING'
    assert stage1.get('teaching_move') == 'FOUNDATIONAL_EXPLANATION', f"Expected FOUNDATIONAL_EXPLANATION, got {stage1.get('teaching_move')}"
    assert stage1.get('recalled_memories') == [], f"Unexpected memory leak: {stage1.get('recalled_memories')}"
    assert "matter" in coach_resp.lower() or "particle" in coach_resp.lower(), "Expected particle explanation"
    print(f"Assistant Response Snippet:\n{coach_resp[:200]}...")
    return stage1

# 3. Turn 2: Follow-up question maintaining session
def step_3_chat_follow_up():
    payload = {
        "session_id": session_id,
        "student_id": 1,
        "concept_id": "MATT_01",
        "topic_id": "matter",
        "book_id": "39",
        "message": "why do liquid particles slide past each other?",
        "format": "sse"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat/message/stream",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    stage1 = None
    coach_resp = ""
    with urllib.request.urlopen(req) as resp:
        lines = resp.read().decode('utf-8').split('\n')
        for i, line in enumerate(lines):
            if 'stage1_grounding' in line and i + 1 < len(lines):
                stage1 = json.loads(lines[i+1].replace('data: ', ''))
            elif 'event: done' in line and i + 1 < len(lines):
                done_data = json.loads(lines[i+1].replace('data: ', ''))
                coach_resp = done_data.get('coach_response', '')

    assert stage1.get('concept_id') == 'MATT_01'
    assert stage1.get('recalled_memories') == []
    print(f"Follow-up Response Snippet:\n{coach_resp[:180]}...")
    return stage1

# 4. Turn 3: Simulation Request
def step_4_simulation_request():
    payload = {
        "session_id": session_id,
        "student_id": 1,
        "concept_id": "MATT_01",
        "topic_id": "matter",
        "book_id": "39",
        "message": "can we simulate this in the lab?",
        "format": "sse"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat/message/stream",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    stage1 = None
    with urllib.request.urlopen(req) as resp:
        lines = resp.read().decode('utf-8').split('\n')
        for i, line in enumerate(lines):
            if 'stage1_grounding' in line and i + 1 < len(lines):
                stage1 = json.loads(lines[i+1].replace('data: ', ''))
                break

    action = stage1.get('cross_system_action', {})
    print("Suggested Cross-System Action:")
    print(f" - Action: {action.get('action')}")
    print(f" - Facility: {action.get('facility')}")
    print(f" - Route: {action.get('route')}")
    assert action.get('facility') == 'particle_kinetics'
    assert 'particle_kinetics' in action.get('route')
    return action

# 5. Activity Telemetry Completion
def step_5_activity_telemetry():
    payload = {
        "student_id": 1,
        "topic_id": "matter",
        "concept_id": "MATT_01",
        "module_id": "act_sim_matt_01",
        "activity_type": "SIMULATION",
        "score": 95.0,
        "metrics": {"temperature_k": 380, "state": "gas"},
        "duration_seconds": 45
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/activity/complete",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res = json.loads(urllib.request.urlopen(req).read().decode())
    print("Telemetry Response:")
    print(f" - Status: {res.get('status')}")
    print(f" - Concept: {res.get('concept_id')}")
    print(f" - New Mastery: {res.get('new_mastery')}")
    assert res.get('status') == 'COMPLETED'
    return res

# 6. Dynamic Quiz Drainage
def step_6_dynamic_quiz():
    url = f"{BASE_URL}/api/quiz/next?topic_id=matter&concept_id=MATT_01&student_id=1"
    q = json.loads(urllib.request.urlopen(url).read().decode())
    print(f"Fetched Dynamic Question: {q.get('activity_id')} - {q.get('title')}")
    print(f"Prompt: {q.get('question')}")
    assert q.get('activity_id') == 'act_quiz_matt_01_01'

    # Submit Answer
    ans_payload = {
        "student_id": 1,
        "topic_id": "matter",
        "activity_id": q.get('activity_id'),
        "concept_id": "MATT_01",
        "selected_option": 0,
        "is_correct": True,
        "time_spent_seconds": 15
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/quiz/answer",
        data=json.dumps(ans_payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    ans_res = json.loads(urllib.request.urlopen(req).read().decode())
    print(f"Answer Result: {ans_res.get('status')}, Updated Mastery: {ans_res.get('mastery')}")
    assert ans_res.get('status') == 'success'
    return ans_res

# 7. Domain Isolation: Switch to Quadrilaterals
def step_7_quadrilaterals_isolation():
    # Switch
    s_payload = {
        "student_id": 1,
        "book_id": "2",
        "topic_id": "quadrilaterals",
        "topic_label": "Quadrilaterals & Geometry",
        "subject": "Mathematics",
        "default_concept": "QUAD_01"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/topic/active",
        data=json.dumps(s_payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    s_res = json.loads(urllib.request.urlopen(req).read().decode())
    assert s_res.get("topic_id") == "quadrilaterals"

    # Chat in Quadrilaterals
    c_payload = {
        "session_id": f"sess_math_{int(time.time())}",
        "student_id": 1,
        "concept_id": "QUAD_01",
        "topic_id": "quadrilaterals",
        "book_id": "2",
        "message": "can you teach me why the angle sum is 360?",
        "format": "sse"
    }
    req = urllib.request.Request(
        f"{BASE_URL}/api/chat/message/stream",
        data=json.dumps(c_payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    stage1 = None
    coach_resp = ""
    with urllib.request.urlopen(req) as resp:
        lines = resp.read().decode('utf-8').split('\n')
        for i, line in enumerate(lines):
            if 'stage1_grounding' in line and i + 1 < len(lines):
                stage1 = json.loads(lines[i+1].replace('data: ', ''))
            elif 'event: done' in line and i + 1 < len(lines):
                done_data = json.loads(lines[i+1].replace('data: ', ''))
                coach_resp = done_data.get('coach_response', '')

    print(f"Math Stage 1 Concept: {stage1.get('concept_id')}")
    print(f"Math Stage 1 Teaching Move: {stage1.get('teaching_move')}")
    print(f"Math Stage 1 Memories: {stage1.get('recalled_memories')}")
    assert stage1.get('teaching_move') == 'FOUNDATIONAL_EXPLANATION'
    assert stage1.get('recalled_memories') == []
    assert "triangle" in coach_resp.lower() or "360" in coach_resp or "diagonal" in coach_resp
    assert not any(k in coach_resp.lower() for k in ["circuit", "voltage", "current", "particle", "matter"])
    print("Mathematics Isolation Confirmed: Zero physics/circuit leakage!")
    return stage1

if __name__ == "__main__":
    run_step("1. Active Topic Switch to Matter", step_1_switch_to_matter)
    run_step("2. Turn 1: Direct Teaching Inquiry", step_2_chat_direct_teaching)
    run_step("3. Turn 2: Follow-up Question in Session", step_3_chat_follow_up)
    run_step("4. Turn 3: Simulation Request & Route Alignment", step_4_simulation_request)
    run_step("5. Activity Telemetry & Brain Update", step_5_activity_telemetry)
    run_step("6. Dynamic Quiz Queue Drainage", step_6_dynamic_quiz)
    run_step("7. Domain Isolation & Quadrilaterals Verification", step_7_quadrilaterals_isolation)
    print("\n==================================================")
    print("ALL 7 END-TO-END STEPS PASSED WITH 100% SUCCESS!")
    print("==================================================")
