def calculate_readiness(dependency_masteries):
    if not dependency_masteries:
        return 0

    avg_mastery = sum(dependency_masteries) / len(dependency_masteries)
    consistency_bonus = min(dependency_masteries) * 0.2

    readiness = avg_mastery + consistency_bonus
    return readiness