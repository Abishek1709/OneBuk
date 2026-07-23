def adjust_difficulty(current_difficulty, mastery):
    if mastery > 85:
        return min(5, current_difficulty + 1)
    elif mastery < 50:
        return max(1, current_difficulty - 1)
    return current_difficulty