class MicroBehaviorDetector:
    """Detects implicit psychological states like rote learning or guessing."""
    
    def __init__(self, fast_threshold: float = 2.0):
        # Time under which an answer is considered a guess
        self.FAST_THRESHOLD = fast_threshold
        
    def detect(self, was_correct: bool, misconception_flags: list, response_time: float) -> dict:
        """
        Determines the true cognitive state behind an answer.
        """
        behavior = "unknown"
        confidence = 0.5
        
        has_misconception = len(misconception_flags) > 0
        
        if was_correct:
            if has_misconception:
                behavior = "rote_learning"
                confidence = 0.85
            elif response_time is not None and response_time < self.FAST_THRESHOLD:
                behavior = "guessing"
                confidence = 0.75
            else:
                behavior = "confident_correct"
                confidence = 0.90
        else: # Incorrect Answer
            if response_time is not None and response_time > 15.0: # Long hesitation
                behavior = "hesitation"
                confidence = 0.8
            else:
                behavior = "standard_error"
                confidence = 0.7
                
        # Generate behavioral interaction hooks (to be injected to surface layer if desired)
        hook = None
        if behavior == "rote_learning":
            hook = "You've memorized the correct conclusion, but let's understand the actual 'WHY' behind it."
        elif behavior == "guessing":
            hook = "You got it, but that was extremely fast! Let's make sure you didn't just guess by looking at the core."
            
        return {
            "behavior": behavior,
            "confidence": confidence,
            "interaction_hook": hook
        }
