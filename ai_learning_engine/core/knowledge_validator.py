"""
IAECLS — Knowledge Validator Layer (Phase 2)
──────────────────────────────────────────────
Validates the structural and logical integrity of the generated knowledge graph.
"""

from collections import defaultdict

class KnowledgeValidator:
    def __init__(self):
        pass

    def validate_graph(self, rag_chunks, concepts, formulas, dependencies, misconception_rules):
        """
        Runs all validations and returns a score and report.
        """
        errors = []
        warnings = []
        
        # A. Formula Correctness
        formula_errors = self.validate_formulas(concepts, formulas)
        errors.extend(formula_errors)
        
        # B. Coverage >= 90%
        coverage_score, coverage_warnings = self.validate_coverage(rag_chunks, concepts)
        warnings.extend(coverage_warnings)
        
        # C. Dependency DAG
        cycle_errors = self.validate_dependencies(dependencies)
        errors.extend(cycle_errors)
        
        # D. Completeness
        completeness_errors, completeness_warnings = self.validate_completeness(concepts)
        errors.extend(completeness_errors)
        warnings.extend(completeness_warnings)
        
        # E. Misconception Coverage
        misconception_warnings = self.validate_misconceptions(concepts, misconception_rules)
        warnings.extend(misconception_warnings)
        
        # Validation Score
        base_score = 100
        base_score -= len(errors) * 10
        base_score -= len(warnings) * 2
        confidence_score = max(0.0, min(100.0, base_score)) / 100.0
        
        return {
            "errors": errors,
            "warnings": warnings,
            "confidence_score": confidence_score
        }

    def validate_formulas(self, concepts, formulas):
        errors = []
        concept_names = {c["id"]: c["name"].lower() for c in concepts}
        
        for concept_id, formula_data in formulas.items():
            if concept_id not in concept_names:
                errors.append({"type": "formula_mapping", "concept_id": concept_id, "message": "Formula mapped to non-existent concept"})
                continue
                
            # Basic variable matching heuristic
            concept_name = concept_names[concept_id]
            equation = formula_data.get("primary", "")
            if not equation:
                continue
                
            # If it's a known formula like F=ma, ensure force, mass, accel are in the concept name or variables (if extracted).
            # We keep it simple: just flag if equation is too short or weird.
            if len(equation) < 3:
                errors.append({"type": "formula_invalid", "concept_id": concept_id, "message": f"Formula too short: {equation}"})
                
        return errors

    def validate_coverage(self, rag_chunks, concepts):
        warnings = []
        if not rag_chunks:
            return 1.0, []
            
        covered_chunks = set()
        for c in concepts:
            for src in c.get("sources", []):
                covered_chunks.add(src)
                
        coverage = len(covered_chunks) / len(rag_chunks)
        if coverage < 0.9:
            warnings.append({"type": "low_coverage", "message": f"Coverage is {coverage*100:.1f}%, below 90% threshold."})
            
        return coverage, warnings

    def validate_dependencies(self, dependencies):
        errors = []
        
        # Topological sort to find cycles
        visited = set()
        stack = set()
        
        def is_cyclic(node):
            visited.add(node)
            stack.add(node)
            for neighbor in dependencies.get(node, []):
                if neighbor not in visited:
                    if is_cyclic(neighbor):
                        return True
                elif neighbor in stack:
                    errors.append({"type": "cyclic_dependency", "node": node, "cycle_with": neighbor})
                    return True
            stack.remove(node)
            return False
            
        for node in dependencies.keys():
            if node not in visited:
                is_cyclic(node)
                
        return errors

    def validate_completeness(self, concepts):
        errors = []
        warnings = []
        
        for c in concepts:
            if not c.get("definition") or c.get("definition") == "Definition not dynamically provided.":
                errors.append({"type": "missing_definition", "concept_id": c["id"]})
                
            if c.get("support_count", 0) < 1:
                warnings.append({"type": "low_support", "concept_id": c["id"]})
                
        return errors, warnings

    def validate_misconceptions(self, concepts, misconception_rules):
        warnings = []
        for c in concepts:
            rules = misconception_rules.get(c["name"], [])
            if len(rules) < 2 and c.get("difficulty", 1) > 2:
                # Major concept missing misconceptions
                warnings.append({"type": "missing_misconceptions", "concept_id": c["id"], "concept_name": c["name"]})
                
        return warnings
