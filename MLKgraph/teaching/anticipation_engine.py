class AnticipationEngine:
    """Predicts likely student mistakes before an explanation begins using historical confusion and past errors."""
    
    def predict(self, student_concept_profile: dict, concept: str) -> dict:
        """
        Input: the specific concept dictionary from the student's cognitive model
        """
        predictions = []
        confidence = 0.0
        
        # 1. Confusion Matrix Check
        confusion_matrix = student_concept_profile.get("confusion_matrix", {})
        
        # Find the highest confused mapping
        best_confused_with = None
        best_confusion_score = 0.0
        
        for k, v in confusion_matrix.items():
            if v > best_confusion_score:
                best_confusion_score = v
                best_confused_with = k
                
        if best_confusion_score > 0.6:
            predictions.append(f"Student heavily confuses {concept} with {best_confused_with}.")
            confidence = best_confusion_score * 0.7 # Wait, we can add past mistakes later
            
        # Hardcoded prevention string injection mapping could be expanded:
        warning_msg = None
        if best_confused_with:
            warning_msg = f"Before we continue, remember: {concept} and {best_confused_with} are NOT the same thing."
            
        return {
            "predicted_misconceptions": predictions,
            "confidence": confidence,
            "warning_injection": warning_msg if confidence > 0.4 else None
        }
