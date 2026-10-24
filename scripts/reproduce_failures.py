import urllib.request
import json
import sys

sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = 'http://127.0.0.1:8000'

def test_turn(msg, concept_id='MATT_01', session_id='sess_diag_1'):
    payload = {
        'session_id': session_id,
        'student_id': 1,
        'concept_id': concept_id,
        'topic_id': 'matter',
        'book_id': '39',
        'message': msg,
        'format': 'sse'
    }
    req = urllib.request.Request(
        f'{BASE_URL}/api/chat/message/stream',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    stage1 = None
    coach_resp = ''
    with urllib.request.urlopen(req) as resp:
        lines = resp.read().decode('utf-8').split('\n')
        for i, line in enumerate(lines):
            if 'stage1_grounding' in line and i + 1 < len(lines):
                stage1 = json.loads(lines[i+1].replace('data: ', ''))
            elif 'event: done' in line and i + 1 < len(lines):
                done_data = json.loads(lines[i+1].replace('data: ', ''))
                coach_resp = done_data.get('coach_response', '')
    print(f'=== MSG: {msg!r} ===')
    if stage1:
        print(f"Goal: {stage1.get('conversational_goal')}, Move: {stage1.get('teaching_move')}, Strategy: {stage1.get('pedagogical_strategy')}")
        print(f"Concept: {stage1.get('concept_id')} ({stage1.get('concept_name')})")
        print(f"Citations: {stage1.get('authoritative_citations')}")
        print(f"Anchor: {stage1.get('mental_model_anchor')}")
        print(f"Recalled: {stage1.get('recalled_memories')}")
    print(f"Coach Response ({len(coach_resp)} chars):")
    print(coach_resp)
    print("-" * 60)

if __name__ == '__main__':
    # Test 1: learn about matter
    test_turn('teach me about matter')
    # Test 2: okay
    test_turn('okay')
    # Test 3: next
    test_turn('next')
    # Test 4: explain an activity
    test_turn('explain an activity')
    # Test 5: specific activity
    test_turn('can you explain activity 1.1 from the book?')
    # Test 6: what is diffusion?
    test_turn('what is diffusion?', concept_id='MATT_04')
    # Test 7: solve question 3
    test_turn('solve question 3', concept_id='MATT_03')
    # Test 8: explain again
    test_turn('explain again', concept_id='MATT_03')
