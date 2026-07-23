"""
IAECLS — Misconception Learner (Phase 2)
─────────────────────────────────────────────
Observes student failure patterns, clusters incorrect answers, 
and uses the LLM to generate new pedagogical rules dynamically.
"""

import os
import json
import sqlite3
from engine.llm_engine import llm_engine

KNOWLEDGE_DB = "ai_learning_engine/data/knowledge.db"
DYNAMIC_RULES_PATH = "DATA/dynamic_misconceptions.json"

class MisconceptionLearner:
    def __init__(self, tracker):
        self.tracker = tracker
        self.dynamic_rules = self._load_dynamic_rules()

    def _load_dynamic_rules(self):
        if os.path.exists(DYNAMIC_RULES_PATH):
            try:
                with open(DYNAMIC_RULES_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save_dynamic_rules(self):
        os.makedirs(os.path.dirname(DYNAMIC_RULES_PATH), exist_ok=True)
        with open(DYNAMIC_RULES_PATH, "w", encoding="utf-8") as f:
            json.dump(self.dynamic_rules, f, indent=2, ensure_ascii=False)

    def learn_from_student_failures(self, concept_name, min_failures=3):
        """
        Scans global student responses for a concept.
        Clusters incorrect answers and triggers rule generation.
        """
        # In this implementation, we fetch the recorded mistakes from the tracker
        failures = self.tracker.get_failure_history(concept_name)
        
        if len(failures) < min_failures:
            return None
            
        # Cluster failures (simple text clustering for local CPU)
        clusters = self._cluster_text(failures)
        
        new_rules_all = []
        for cluster in clusters:
            rules = self.generate_rule_for_concept(concept_name, cluster)
            if rules:
                new_rules_all.extend(rules)
                
        return new_rules_all

    def _cluster_text(self, texts):
        """
        Groups similar strings together.
        In production, use semantic embeddings. For now, fuzzy matching.
        """
        if not texts: return []
        clusters = []
        for text in texts:
            found = False
            for cluster in clusters:
                if self._is_similar(text, cluster[0]):
                    cluster.append(text)
                    found = True
                    break
            if not found:
                clusters.append([text])
        return clusters

    def _is_similar(self, t1, t2):
        # Basic fuzzy overlap
        words1 = set(t1.lower().split())
        words2 = set(t2.lower().split())
        intersection = words1.intersection(words2)
        return len(intersection) / max(len(words1), len(words2)) > 0.4

    def generate_rule_for_concept(self, concept_name, incorrect_answers):
        """
        Calls LLM to synthesize a new rule from a list of incorrect student phrasings.
        """
        if len(incorrect_answers) < 2:
            return None

        print(f"🧠 MisconceptionLearner: Analyzing {len(incorrect_answers)} failures for '{concept_name}'...")
        
        result = llm_engine.generate_dynamic_misconception_rule(concept_name, incorrect_answers)
        
        if result and "misconceptions" in result:
            new_rules = result["misconceptions"]
            
            if concept_name not in self.dynamic_rules:
                self.dynamic_rules[concept_name] = []
            
            # Merge while avoiding duplicates
            existing_errors = [m["error"] for m in self.dynamic_rules[concept_name]]
            added_count = 0
            for rule in new_rules:
                if rule["error"] not in existing_errors:
                    self.dynamic_rules[concept_name].append(rule)
                    added_count += 1
            
            if added_count > 0:
                self._save_dynamic_rules()
                print(f"✅ Learned {added_count} new rules for {concept_name}.")
            return new_rules
            
        return None

    def get_rules_for_concept(self, concept_name):
        """Returns dynamic rules for a concept."""
        return self.dynamic_rules.get(concept_name, [])

    def trigger_learning_check(self, student_id, concept_name, latest_answer, is_correct):
        """
        Called after every answer. If it detects a pattern of failure, 
        it might trigger a broad learning task.
        """
        if is_correct:
            return None

        pattern_data = self.tracker.analyze_pattern(student_id, concept_name)
        if pattern_data["pattern"] == "repeated_failure":
            # In a real scenario, we'd fetch other students' failures too.
            # Here we'll just use the current student's failure as a seed.
            # For the demo/test, we'll assume we have a few sample failures.
            mock_failures = [
                latest_answer,
                "I think the energy just disappears", # Sample common failure phrasings
                "It gets used up by the bulb"
            ]
            return self.generate_rule_for_concept(concept_name, mock_failures)
        
        return None
