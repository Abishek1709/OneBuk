def update_confidence(current_confidence, correct):
    learning_rate = 0.1

    if correct:
        current_confidence += (1 - current_confidence) * learning_rate
    else:
        current_confidence -= current_confidence * learning_rate

    return max(0.1, min(1.0, current_confidence))