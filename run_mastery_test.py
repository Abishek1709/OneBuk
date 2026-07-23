from engine.update_mastery import update_student_mastery

print("Running Mastery Test...")

update_student_mastery(
    student_id=1,
    node_id="EC_01",   # MUST be string
    correct=True,
    response_time=5,
    difficulty=1,
    confidence=0.8
)