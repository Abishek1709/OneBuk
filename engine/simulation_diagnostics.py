from typing import Dict, Any

class SimulationDiagnostics:
    """Pedagogical Mapping for Simulation Errors."""

    @staticmethod
    def map_to_misconception(error_tag: str, node_id: str) -> Dict[str, Any]:
        """
        Maps a physical error (e.g. 'short_circuit') to a student-facing explanation.
        """
        mapping = {
            "no_power_source": {
                "tag": "Missing EMF Source",
                "explanation": "A circuit needs a potential difference (Voltage) to push electrons. You have resistors, but no battery to provide power.",
                "severity": 0.3
            },
            "short_circuit": {
                "tag": "Short Circuit Danger",
                "explanation": "You have connected the battery directly to a wire with zero resistance. This causes infinite current and would burn out your components!",
                "severity": 1.0
            },
            "insufficient_resistance": {
                "tag": "Ohm's Law Proportionality Error",
                "explanation": "The current is higher than expected. This means you need more resistance to restrict the flow of charges (I = V/R).",
                "severity": 0.5
            },
            "excessive_resistance": {
                "tag": "Ohm's Law Proportionality Error",
                "explanation": "The current is too low. You have added too much resistance, making it harder for electrons to pass through.",
                "severity": 0.5
            }
        }
        
        return mapping.get(error_tag, {
            "tag": "Unknown Circuit Error",
            "explanation": "Something is not quite right in the circuit loop. Check your connections.",
            "severity": 0.2
        })

diagnostics = SimulationDiagnostics()
