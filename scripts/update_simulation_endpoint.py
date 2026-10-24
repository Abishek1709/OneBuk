"""
Updates get_simulation_schema in backend/main.py.
"""
from pathlib import Path

p = Path("backend/main.py")
content = p.read_text(encoding="utf-8")

old_code = '''            return {
                "task_id": f"SIM_{concept_id}_01",
                "concept_id": concept_id,
                "title": f"DC Circuit Lab: {concept_id}",
                "description": "Construct circuit components to achieve electrical equilibrium.",
                "engine_type": "physics",
                "simulation_type": "circuit" if is_circuit else "physics",
                "variables": [
                    {"id": "voltage", "name": "Battery Voltage (V)", "default": 9, "min": 1, "max": 24, "step": 1},
                    {"id": "resistance", "name": "Resistance (Ω)", "default": 100, "min": 10, "max": 1000, "step": 10}
                ],
                "target_current": 0.09, # nominal current for 9V across 100 Ohm
                "tolerance": 0.05,
                "hint": "Check switch state and total branch resistance.",
                "available_components": default_constrained_components
            }'''

new_code = '''            cid = str(concept_id).upper()
            if cid.startswith("MATT_") or cid.startswith("CHEM_") or any(k in concept_id.lower() for k in ["matter", "chem", "particle"]):
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Particle Kinetics & States Lab ({concept_id})",
                    "description": "Interactive kinetic particle motion, temperature excitation, and phase transitions.",
                    "engine_type": "chemistry",
                    "simulation_type": "chemistry",
                    "variables": [
                        {"id": "temperature", "name": "Temperature (°C)", "default": 25, "min": -20, "max": 150, "step": 5},
                        {"id": "concentration", "name": "Particle Density", "default": 1.5, "min": 0.5, "max": 3.0, "step": 0.1}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Adjust thermal slider to examine particle velocity and state boundaries.",
                    "available_components": []
                }
            elif cid.startswith("OPT_") or "optic" in concept_id.lower():
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Ray Optics Refraction Chamber ({concept_id})",
                    "description": "Examine light paths, Snell's Law, and refractive index interfaces.",
                    "engine_type": "optics",
                    "simulation_type": "optics",
                    "variables": [
                        {"id": "refractive_index", "name": "Refractive Index (n)", "default": 1.5, "min": 1.0, "max": 2.5, "step": 0.1},
                        {"id": "angle_incidence", "name": "Angle of Incidence (°)", "default": 30, "min": 0, "max": 85, "step": 5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Change incidence angle to test critical angle and total internal reflection.",
                    "available_components": []
                }
            elif cid.startswith("MAG_") or "magnet" in concept_id.lower():
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Lorentz Magnetic Force Bench ({concept_id})",
                    "description": "Visualize magnetic field flux lines and particle trajectory deflections.",
                    "engine_type": "magnetism",
                    "simulation_type": "magnetism",
                    "variables": [
                        {"id": "field_strength", "name": "Magnetic Field (Tesla)", "default": 1.2, "min": 0.1, "max": 5.0, "step": 0.1},
                        {"id": "particle_velocity", "name": "Velocity (m/s)", "default": 3.0, "min": 0.5, "max": 10.0, "step": 0.5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Examine F = q(v x B) curvature radius.",
                    "available_components": []
                }
            elif is_circuit:
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"DC Circuit Lab: {concept_id}",
                    "description": "Construct circuit components to achieve electrical equilibrium.",
                    "engine_type": "circuit",
                    "simulation_type": "circuit",
                    "variables": [
                        {"id": "voltage", "name": "Battery Voltage (V)", "default": 9, "min": 1, "max": 24, "step": 1},
                        {"id": "resistance", "name": "Resistance (Ω)", "default": 100, "min": 10, "max": 1000, "step": 10}
                    ],
                    "target_current": 0.09,
                    "tolerance": 0.05,
                    "hint": "Check switch state and total branch resistance.",
                    "available_components": default_constrained_components
                }
            else:
                return {
                    "task_id": f"SIM_{concept_id}_01",
                    "concept_id": concept_id,
                    "title": f"Interactive Concept Explorer: {concept_id}",
                    "description": "Investigate dynamic pedagogical relationships and invariance principles.",
                    "engine_type": "concept",
                    "simulation_type": "concept",
                    "variables": [
                        {"id": "intensity", "name": "Parameter Intensity", "default": 50, "min": 0, "max": 100, "step": 5}
                    ],
                    "target_current": 1.0,
                    "tolerance": 0.05,
                    "hint": "Examine core properties across different parameter configurations.",
                    "available_components": []
                }'''

if old_code in content:
    content = content.replace(old_code, new_code)
    print("Replaced simulation schema (LF)")
elif old_code.replace("\n", "\r\n") in content:
    content = content.replace(old_code.replace("\n", "\r\n"), new_code.replace("\n", "\r\n"))
    print("Replaced simulation schema (CRLF)")
else:
    print("Error: old_code not found in backend/main.py!")

p.write_text(content, encoding="utf-8")
print("Finished updating backend/main.py")
