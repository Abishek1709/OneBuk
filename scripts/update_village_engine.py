"""
Updates backend/core/village_production_engine.py to remove circuit fallbacks for non-circuits.
"""
from pathlib import Path

p = Path("backend/core/village_production_engine.py")
content = p.read_text(encoding="utf-8")

old_code = '''        elif job.activity_type == "SIMULATION":
            if "magnet" in t or c.startswith("MAG"):
                return {
                    "engine_type": "lorentz",
                    "title": f"Lorentz Magnetic Force Bench ({job.concept_id})",
                    "field_strength": 1.2,
                    "particle_velocity": 3.0,
                    "prompt": "Adjust the magnetic field strength and observe the curvature radius of charged particles."
                }
            elif "optic" in t or c.startswith("OPT"):
                return {
                    "engine_type": "optics",
                    "title": f"Ray Optics Refraction Chamber ({job.concept_id})",
                    "lens_type": "convex",
                    "refractive_index": 1.5,
                    "prompt": "Move the incident ray to examine how angle of incidence governs angle of refraction."
                }
            else:
                return {
                    "engine_type": "circuit",
                    "title": f"Circuit Laboratory Bench ({job.concept_id})",
                    "default_voltage": 12.0,
                    "default_resistance": 4.0,
                    "prompt": "Assemble circuit branches to measure current and potential differences."
                }'''

new_code = '''        elif job.activity_type == "SIMULATION":
            if "matter" in t or c.startswith("MATT") or "chem" in t or c.startswith("CHEM"):
                return {
                    "engine_type": "chemistry",
                    "simulation_type": "chemistry",
                    "title": f"Particle Kinetics & States of Matter Lab ({job.concept_id})",
                    "temperature": 25,
                    "concentration": 1.5,
                    "prompt": "Adjust temperature and particle concentration to observe kinetic energy, collision rates, and phase transitions."
                }
            elif "magnet" in t or c.startswith("MAG"):
                return {
                    "engine_type": "lorentz",
                    "title": f"Lorentz Magnetic Force Bench ({job.concept_id})",
                    "field_strength": 1.2,
                    "particle_velocity": 3.0,
                    "prompt": "Adjust the magnetic field strength and observe the curvature radius of charged particles."
                }
            elif "optic" in t or c.startswith("OPT"):
                return {
                    "engine_type": "optics",
                    "title": f"Ray Optics Refraction Chamber ({job.concept_id})",
                    "lens_type": "convex",
                    "refractive_index": 1.5,
                    "prompt": "Move the incident ray to examine how angle of incidence governs angle of refraction."
                }
            elif "quad" in t or "math" in t or c.startswith("QUAD_"):
                return {
                    "engine_type": "concept",
                    "title": f"Interactive Polygon & Angle Explorer ({job.concept_id})",
                    "geometry_type": "quadrilateral",
                    "interior_angle_sum": 360,
                    "prompt": "Drag vertices to verify that interior angle sum remains invariant at 360 degrees."
                }
            elif "french" in t or "history" in t or c.startswith("FR_"):
                return {
                    "engine_type": "concept",
                    "title": f"Revolutionary Timeline & Estates Explorer ({job.concept_id})",
                    "era": "1789",
                    "prompt": "Trace the key turning points from the Estates General to the storming of the Bastille."
                }
            else:
                return {
                    "engine_type": "circuit",
                    "title": f"Circuit Laboratory Bench ({job.concept_id})",
                    "default_voltage": 12.0,
                    "default_resistance": 4.0,
                    "prompt": "Assemble circuit branches to measure current and potential differences."
                }'''

if old_code in content:
    content = content.replace(old_code, new_code)
    print("Replaced simulation fallback (LF)")
elif old_code.replace("\n", "\r\n") in content:
    content = content.replace(old_code.replace("\n", "\r\n"), new_code.replace("\n", "\r\n"))
    print("Replaced simulation fallback (CRLF)")
else:
    print("Error: old_code not found in village_production_engine.py!")

# Also update QUIZ for Matter
old_quiz = '''        if job.activity_type == "QUIZ":
            if "magnet" in t or c.startswith("MAG"):'''

new_quiz = '''        if job.activity_type == "QUIZ":
            if "matter" in t or c.startswith("MATT"):
                return {
                    "question": f"In Matter in Our Surroundings ({job.concept_id}), what happens to the kinetic energy of particles as temperature increases?",
                    "options": [
                        {"text": "Kinetic energy increases and particles move faster", "is_correct": True, "hint": "Correct! Thermal energy translates directly into faster particle motion."},
                        {"text": "Kinetic energy decreases and particles settle down", "is_correct": False, "hint": "Heating accelerates particle kinetic vibration."},
                        {"text": "Particles stop moving entirely", "is_correct": False, "hint": "Particles possess continuous motion which accelerates with heat."},
                        {"text": "Particle mass triples", "is_correct": False, "hint": "Particle mass is conserved."}
                    ],
                    "explanation": "With an increase in temperature, the kinetic energy of particles increases, causing them to move faster."
                }
            elif "magnet" in t or c.startswith("MAG"):'''

if old_quiz in content:
    content = content.replace(old_quiz, new_quiz)
    print("Replaced quiz fallback (LF)")
elif old_quiz.replace("\n", "\r\n") in content:
    content = content.replace(old_quiz.replace("\n", "\r\n"), new_quiz.replace("\n", "\r\n"))
    print("Replaced quiz fallback (CRLF)")

p.write_text(content, encoding="utf-8")
print("Finished updating village_production_engine.py")
