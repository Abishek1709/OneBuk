# engine/session_executor.py
from engine.global_memory_queue import get_next_learning_node
from engine.adaptive_selector import select_next_question
from engine.review_scheduler import schedule_review
from engine.update_mastery import update_student_mastery
from engine.unlock_logic import check_and_unlock_dependencies
import time

def run_learning_session(student_id, rounds=5):
    print("\n🚀 Starting Learning Session\n")

    for r in range(rounds):
        print(f"------ Round {r+1} ------\n")

        # ------------------------
        # 1️⃣ Get next node from Global Queue
        # ------------------------
        node_id = get_next_learning_node(student_id)
        if not node_id:
            print("No node available for learning.")
            break

        # ------------------------
        # 2️⃣ Schedule review if needed
        # ------------------------
        review_time = schedule_review(student_id, node_id)
        # If review is due now, you can decide to prioritize review questions

        # ------------------------
        # 3️⃣ Select next question via Adaptive Selector
        # ------------------------
        question = select_next_question(student_id, node_id)

        if not question:
            print("[ERROR] No question found in DB")
            continue

        # ------------------------
        # 4️⃣ Present question (simulate student answering)
        # ------------------------
        print("\n📘 Question:")
        print(question["question_text"])

        # ------------------------
        # 5️⃣ Simulate student response
        # For now, let's assume student answers correctly half the time
        import random
        correct = random.choice([True, False])
        response_time = random.uniform(5, 25)  # seconds
        difficulty_map = {"EASY": 1, "MEDIUM": 2, "HARD": 3, "REVIEW": 1.5}
        difficulty = difficulty_map.get(question["difficulty"], 1)
        confidence = random.uniform(0.5, 1.0)

        update_student_mastery(
            student_id,
            node_id,
            correct,
            response_time,
            difficulty,
            confidence
        )
        check_and_unlock_dependencies(student_id)

        print(f"✅ Student answered {'correctly' if correct else 'incorrectly'}.\n")

        # Optional: small delay to simulate time
        time.sleep(0.5)