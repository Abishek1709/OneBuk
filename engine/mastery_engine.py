def calculate_dynamic_mastery(accuracy, avg_time, difficulty, mistake_streak, confidence):
    accuracy_component = accuracy * 50
    speed_bonus = max(0, 20 - avg_time)
    difficulty_bonus = difficulty * 5
    mistake_penalty = mistake_streak * 10
    confidence_bonus = confidence * 15

    mastery = (
        accuracy_component
        + speed_bonus
        + difficulty_bonus
        + confidence_bonus
        - mistake_penalty
    )

    return max(0, min(100, mastery))