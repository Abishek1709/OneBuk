class DecisionArbitrator:
    """Unifies 5 distinct cognitive signals into a coherent, non-conflicting teaching strategy."""
    
    def arbitrate(self, 
                  dependency_signal: dict, 
                  cognitive_load: str, 
                  behavior_signal: dict, 
                  anticipation_signal: dict, 
                  strategy_scores: dict,
                  base_action: str) -> dict:
        
        # Priority 1: ROOT CAUSE
        if dependency_signal.get("action") == "RETEACH_PREREQUISITE":
            return {
                "action": "RETEACH_PREREQUISITE",
                "target_concept": dependency_signal["root_concepts"][0],
                "depth": "surface+core", # Needs focused attention
                "style": "SIMPLE_EXPLANATION",
                "include_warning": False,
                "interaction_hook": "Before we master this, we have to fix a foundational understanding."
            }
            
        # Priority 2: COGNITIVE LOAD
        if cognitive_load == "HIGH":
            return {
                "action": "TARGETED_EXPLANATION", # Override anything deep
                "target_concept": None,
                "depth": "surface_only",
                "style": "SIMPLE_EXPLANATION",
                "include_warning": False,
                "interaction_hook": "Let's strip away the noise. Just focus on this one core idea:"
            }
            
        # Priority 3: BEHAVIOR
        behavior = behavior_signal.get("behavior")
        hook = behavior_signal.get("interaction_hook")
        
        if behavior == "rote_learning":
            return {
                "action": "PROGRESSIVE_HINT_CHAIN", # Ask them why instead of telling them
                "target_concept": None,
                "depth": "deep",
                "style": "SOCRATIC",
                "include_warning": False,
                "interaction_hook": hook
            }
        elif behavior == "guessing":
            return {
                "action": "CONCEPT_REINFORCEMENT_LOOP",
                "target_concept": None,
                "depth": "core",
                "style": "STANDARD",
                "include_warning": False,
                "interaction_hook": hook
            }
            
        # Priority 4: ANTICIPATION (Warnings)
        include_warn = False
        warning_msg = None
        if anticipation_signal.get("confidence", 0.0) > 0.6:
            include_warn = True
            warning_msg = anticipation_signal.get("warning_injection")
            
        # Priority 5: STRATEGY SELECTION
        # Evolve basic actions up to the highest scoring one valid for the student
        best_strategy = base_action
        
        if strategy_scores:
            # We filter out arbitrary ones, checking against valid engine outputs
            valid_strategies = [s for s in strategy_scores.keys() if strategy_scores[s] >= 0.5]
            if valid_strategies:
                best_strategy = max(valid_strategies, key=lambda s: strategy_scores[s])
                
        # Base fallback if load is optimally low
        depth_setting = "deep" if cognitive_load == "LOW" else "surface+core"
        
        return {
            "action": best_strategy,
            "target_concept": None,
            "depth": depth_setting,
            "style": "ADAPTIVE",
            "include_warning": include_warn,
            "warning_msg": warning_msg,
            "interaction_hook": hook if hook else None
        }
