from typing import List, Dict, Tuple
from engine.simulation_schema import CircuitComponent

class SimulationEngine:
    """Core Physics Engine for DC Circuits."""

    @staticmethod
    def compute_equivalent_resistance(components: List[dict]) -> float:
        """
        Calculates equivalent resistance for a simple SERIES circuit.
        In a 3x3 grid, we assume all resistors placed are in series for basic level.
        """
        r_total = 0.0
        for comp in components:
            if comp.get('type') == 'Resistor':
                r_total += float(comp.get('value', 0))
        return r_total

    @staticmethod
    def compute_current(voltage: float, resistance: float) -> float:
        """I = V / R"""
        if resistance <= 0:
            return 999.0 # Symbolic for short circuit
        return voltage / resistance

    def validate_simulation(self, task: dict, components: List[dict]) -> Tuple[bool, dict]:
        """
        Validates the simulation based on its type.
        """
        sim_type = task.get('simulation_type', 'CIRCUIT')
        target_val = float(task.get('target_value', 1.0))
        
        if sim_type == 'CIRCUIT':
            return self._validate_circuit(components, target_val)
        
        # Logic/Mystery Validation
        # Heuristic: Check if the sum of values of placed components matches target
        # (e.g., Finding 3 pieces of evidence = 3.0)
        current_sum = sum([float(c.get('value', 0)) for c in components])
        is_correct = abs(current_sum - target_val) < 0.01
        
        return is_correct, {
            "type": sim_type,
            "current_value": current_sum,
            "target": target_val,
            "error_tag": "incomplete_investigation" if not is_correct else None
        }

    def _validate_circuit(self, components: List[dict], target_current: float) -> Tuple[bool, dict]:
        # 1. Identify Batteries and sum Voltage
        voltage = 0.0
        for comp in components:
            if comp.get('type') == 'Battery':
                voltage += float(comp.get('value', 0))
        
        # 2. Identify Resistors and sum Resistance
        resistance = self.compute_equivalent_resistance(components)
        
        # 3. Compute Current
        current = self.compute_current(voltage, resistance)
        
        # 4. Diagnostics
        is_correct = abs(current - target_current) < 0.05
        error_tag = None
        
        if voltage == 0:
            error_tag = "no_power_source"
        elif resistance == 0:
            error_tag = "short_circuit"
        elif not is_correct:
            if current > target_current:
                error_tag = "insufficient_resistance"
            else:
                error_tag = "excessive_resistance"
                
        return is_correct, {
            "voltage": voltage,
            "resistance": resistance,
            "current": current,
            "error_tag": error_tag
        }

engine = SimulationEngine()
