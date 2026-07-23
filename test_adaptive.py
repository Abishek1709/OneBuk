from engine.adaptive_selector import select_next_question
from engine.review_scheduler import schedule_review
from engine.global_memory_queue import get_next_learning_node
from engine.session_planner import plan_learning_session
from engine.session_executor import run_learning_session

# Run a learning session for student 1, 5 rounds
run_learning_session(student_id=1, rounds=5)

plan_learning_session(1)

get_next_learning_node(1)

schedule_review(1, "EC_01")


select_next_question(1, "EC_01")
