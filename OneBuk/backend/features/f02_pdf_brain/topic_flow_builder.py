"""
Topic Flow Builder Service
==========================
Automatically synthesizes and builds the complete end-to-end learning flow
for any subject or topic:
1. Dynamic Concept Nodes & Formulas (dynamic_nodes)
2. Dependency & Skill Tree DAG Edges (dynamic_edges)
3. Interactive Simulation Lab Schemas with Variable Sliders (dynamic_nodes.simulation)
4. Socratic Misconception Diagnostic Catalog (dynamic_misconceptions)
5. 1v1 Challenge Arena Battle Problem Sets (dynamic_challenges)
6. Dynamic Brain Map Registration & Unlock State
"""

import json
import logging
import aiosqlite
from typing import Dict, Any, List, Optional
from config import settings

logger = logging.getLogger("onebuk.topic_flow_builder")

TOPIC_BLUEPRINTS: Dict[str, Dict[str, Any]] = {
    "optics": {
        "title": "Optics: Reflection, Refraction & Lenses",
        "subject": "Physics",
        "filename": "NCERT_Class_10_Optics.pdf",
        "author": "NCERT Physics Directorate",
        "concepts": [
            {
                "concept_id": "OPT_01",
                "label": "Laws of Reflection & Plane Mirrors",
                "topic": "Optics",
                "subtopic": "Reflection",
                "definition": "Light reflects such that angle of incidence equals angle of reflection (θi = θr), and the incident ray, reflected ray, and normal all lie in the same plane.",
                "key_formula": "θ_i = θ_r",
                "difficulty": 2,
                "estimated_minutes": 20,
                "color": "#4C7DFF",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "optical_bench",
                    "title": "Plane Mirror Reflection Lab",
                    "description": "Adjust incident light angle and verify the law of reflection.",
                    "variables": [
                        {"id": "incident_angle", "label": "Incident Angle (°)", "default": 45, "min": 0, "max": 85, "step": 5, "unit": "°"},
                        {"id": "mirror_reflectivity", "label": "Reflectivity (%)", "default": 95, "min": 50, "max": 100, "step": 5, "unit": "%"}
                    ]
                }
            },
            {
                "concept_id": "OPT_02",
                "label": "Spherical Mirrors: Concave & Convex",
                "topic": "Optics",
                "subtopic": "Mirrors",
                "definition": "Curved mirrors converge (concave) or diverge (convex) light rays according to mirror equation 1/f = 1/v + 1/u and linear magnification m = -v/u.",
                "key_formula": "1/f = 1/v + 1/u  |  m = -v/u = h'/h",
                "difficulty": 3,
                "estimated_minutes": 25,
                "color": "#38BDF8",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "spherical_mirror",
                    "title": "Spherical Mirror Ray Tracer",
                    "description": "Slide the object distance (u) to observe real vs virtual image formation at focal point (f).",
                    "variables": [
                        {"id": "focal_length", "label": "Focal Length (f)", "default": 20, "min": 10, "max": 50, "step": 2, "unit": "cm"},
                        {"id": "object_distance", "label": "Object Distance (u)", "default": 40, "min": 5, "max": 80, "step": 5, "unit": "cm"},
                        {"id": "object_height", "label": "Object Height (h)", "default": 10, "min": 2, "max": 25, "step": 1, "unit": "cm"}
                    ]
                }
            },
            {
                "concept_id": "OPT_03",
                "label": "Snell's Law & Refractive Index",
                "topic": "Optics",
                "subtopic": "Refraction",
                "definition": "Light bends when entering a new optical medium with different wave velocity according to Snell's law: n1·sin(θ1) = n2·sin(θ2). Total internal reflection occurs when θ > critical angle.",
                "key_formula": "n₁·sin(θ₁) = n₂·sin(θ₂)  |  n = c / v",
                "difficulty": 3,
                "estimated_minutes": 30,
                "color": "#34D399",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "refraction_tank",
                    "title": "Snell's Law Optical Refraction Tank",
                    "description": "Select medium pair and observe ray bending, critical angle, and total internal reflection.",
                    "variables": [
                        {"id": "medium_1_index", "label": "Medium 1 Index (n₁)", "default": 1.0, "min": 1.0, "max": 2.4, "step": 0.1, "unit": ""},
                        {"id": "medium_2_index", "label": "Medium 2 Index (n₂)", "default": 1.5, "min": 1.0, "max": 2.4, "step": 0.1, "unit": ""},
                        {"id": "incident_theta", "label": "Angle of Incidence (θ₁)", "default": 30, "min": 0, "max": 89, "step": 1, "unit": "°"}
                    ]
                }
            },
            {
                "concept_id": "OPT_04",
                "label": "Thin Lens Formula & Optical Power",
                "topic": "Optics",
                "subtopic": "Lenses",
                "definition": "Lenses form images via refraction through two spherical surfaces. The thin lens formula relates focal length to distances: 1/f = 1/v - 1/u, and optical power P = 1/f (diopters).",
                "key_formula": "1/f = 1/v - 1/u  |  P = 1/f (Diopters)",
                "difficulty": 4,
                "estimated_minutes": 30,
                "color": "#FFB020",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "thin_lens_lab",
                    "title": "Interactive Thin Lens Bench",
                    "description": "Adjust lens power (diopters) and object distance to observe magnified, diminished, inverted, or upright images.",
                    "variables": [
                        {"id": "lens_power", "label": "Optical Power (P)", "default": 5.0, "min": -10.0, "max": 10.0, "step": 0.5, "unit": "D"},
                        {"id": "object_distance_u", "label": "Object Distance (u)", "default": 30, "min": 5, "max": 100, "step": 5, "unit": "cm"}
                    ]
                }
            },
            {
                "concept_id": "OPT_05",
                "label": "Dispersion of Light & Prisms",
                "topic": "Optics",
                "subtopic": "Dispersion",
                "definition": "White light splits into constituent wavelengths (VIBGYOR) when passing through a triangular glass prism because different wavelengths experience differing refractive indices (Cauchy's relation).",
                "key_formula": "A + δ = i + e  |  δ = (n - 1)·A",
                "difficulty": 4,
                "estimated_minutes": 25,
                "color": "#C084FC",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "prism_spectrometer",
                    "title": "Glass Prism Spectral Dispersion Lab",
                    "description": "Send polychromatic light into a triangular prism and examine angular deviation across visible spectra.",
                    "variables": [
                        {"id": "prism_angle_A", "label": "Prism Angle (A)", "default": 60, "min": 30, "max": 90, "step": 5, "unit": "°"},
                        {"id": "incident_ray_angle", "label": "Incident Angle (i)", "default": 48, "min": 20, "max": 80, "step": 2, "unit": "°"},
                        {"id": "glass_dispersion_const", "label": "Dispersion Power", "default": 1.52, "min": 1.4, "max": 1.7, "step": 0.02, "unit": ""}
                    ]
                }
            }
        ],
        "edges": [
            {"from_id": "OPT_01", "to_id": "OPT_02", "edge_type": "prerequisite", "confidence": 1.0},
            {"from_id": "OPT_01", "to_id": "OPT_03", "edge_type": "prerequisite", "confidence": 1.0},
            {"from_id": "OPT_02", "to_id": "OPT_04", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "OPT_03", "to_id": "OPT_04", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "OPT_03", "to_id": "OPT_05", "edge_type": "prerequisite", "confidence": 0.90},
            {"from_id": "EC_01", "to_id": "OPT_01", "edge_type": "foundation", "confidence": 0.85}
        ],
        "misconceptions": [
            {
                "misconception_id": "MIS_OPT_01",
                "statement": "Light rays bend towards the normal when passing from glass into air.",
                "correct_model": "Light speeds up in a rarer medium (air) compared to a denser medium (glass), causing the wave front to bend AWAY from the normal.",
                "topic": "Optics",
                "severity": "high"
            },
            {
                "misconception_id": "MIS_OPT_02",
                "statement": "Virtual images formed by convex mirrors or flat mirrors cannot be photographed or seen on camera.",
                "correct_model": "Virtual images can indeed be captured by cameras and human eyes because the eye/camera lens refracts the diverging rays to focus them into a REAL image on the retina or CMOS sensor.",
                "topic": "Optics",
                "severity": "medium"
            }
        ],
        "challenges": [
            {
                "challenge_id": "CHAL_OPT_01",
                "concept_id": "OPT_02",
                "question": "A concave mirror has a focal length of 15 cm. If an object is placed 30 cm in front of the mirror (at center of curvature C), where is the image formed?",
                "answer": "At 30 cm in front of mirror, real, inverted, same size",
                "answer_unit": "cm",
                "explanation": "Using 1/f = 1/v + 1/u with sign convention: f = -15, u = -30. 1/v = 1/(-15) - 1/(-30) = -1/30 => v = -30 cm. The image is real, inverted, and located exactly at C.",
                "difficulty": 3,
                "challenge_type": "calculation"
            },
            {
                "challenge_id": "CHAL_OPT_02",
                "concept_id": "OPT_03",
                "question": "Light travels from crown glass (n = 1.50) into water (n = 1.33). What is the critical angle for total internal reflection?",
                "answer": "62.5°",
                "answer_unit": "degrees",
                "explanation": "Critical angle sin(θ_c) = n_rarer / n_denser = 1.33 / 1.50 ≈ 0.8867. θ_c = arcsin(0.8867) ≈ 62.5°.",
                "difficulty": 4,
                "challenge_type": "calculation"
            },
            {
                "challenge_id": "CHAL_OPT_03",
                "concept_id": "OPT_04",
                "question": "A convex lens of focal length +20 cm has an optical power of:",
                "answer": "+5 Diopters",
                "answer_unit": "D",
                "explanation": "Power P = 1 / f(in meters). f = 20 cm = 0.20 m. P = 1 / 0.20 = +5.0 Diopters.",
                "difficulty": 2,
                "challenge_type": "calculation"
            }
        ]
    },
    "chemistry": {
        "title": "Chemical Reactions & Equations",
        "subject": "Chemistry",
        "filename": "NCERT_Class_10_Chemical_Reactions.pdf",
        "author": "NCERT Chemistry Directorate",
        "concepts": [
            {
                "concept_id": "CHEM_01",
                "label": "Chemical Equations & Mass Conservation",
                "topic": "Chemical Reactions",
                "subtopic": "Balancing",
                "definition": "Chemical equations represent atomic rearrangements where total mass of products equals total mass of reactants according to Lavoisier's Law of Conservation of Mass.",
                "key_formula": "Σ m(reactants) = Σ m(products)",
                "difficulty": 2,
                "estimated_minutes": 20,
                "color": "#34D399",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "reaction_balancer",
                    "title": "Stoichiometric Mass Balancer",
                    "description": "Adjust stoichiometric coefficients to achieve atomic parity across reactants and products.",
                    "variables": [
                        {"id": "coeff_reactant_a", "label": "Coeff Reactant A", "default": 2, "min": 1, "max": 6, "step": 1, "unit": ""},
                        {"id": "coeff_reactant_b", "label": "Coeff Reactant B", "default": 1, "min": 1, "max": 6, "step": 1, "unit": ""}
                    ]
                }
            },
            {
                "concept_id": "CHEM_02",
                "label": "Types of Reactions: Synthesis & Decomposition",
                "topic": "Chemical Reactions",
                "subtopic": "Classifications",
                "definition": "Reactions are classified into Combination (A + B -> AB), Decomposition (AB -> A + B), Displacement (A + BC -> AC + B), and Double Displacement.",
                "key_formula": "A + B → AB  |  AB → A + B",
                "difficulty": 3,
                "estimated_minutes": 25,
                "color": "#4C7DFF",
                "simulation": {
                    "engine_type": "concept",
                    "simulation_type": "reaction_synthesizer",
                    "title": "Compound Reaction Synthesizer",
                    "description": "Combine ionic reactants in test tubes and observe precipitation, effervescence, or thermal evolution.",
                    "variables": [
                        {"id": "reactant_type", "label": "Reactant Class", "default": 1, "min": 1, "max": 4, "step": 1, "unit": ""}
                    ]
                }
            },
            {
                "concept_id": "CHEM_03",
                "label": "Exothermic vs Endothermic Enthalpy",
                "topic": "Chemical Reactions",
                "subtopic": "Thermodynamics",
                "definition": "Exothermic reactions release thermal energy to the surroundings (ΔH < 0), while endothermic reactions absorb heat (ΔH > 0) to break reactant chemical bonds.",
                "key_formula": "ΔH = H(products) - H(reactants)",
                "difficulty": 3,
                "estimated_minutes": 25,
                "color": "#FFB020",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "calorimeter_lab",
                    "title": "Reaction Calorimeter Lab",
                    "description": "Observe solution temperature changes and compute activation energy barriers.",
                    "variables": [
                        {"id": "solute_grams", "label": "Solute Mass (g)", "default": 10, "min": 1, "max": 50, "step": 1, "unit": "g"},
                        {"id": "water_vol_ml", "label": "Water Volume (ml)", "default": 100, "min": 50, "max": 250, "step": 10, "unit": "ml"}
                    ]
                }
            },
            {
                "concept_id": "CHEM_04",
                "label": "Redox Reactions: Oxidation & Reduction",
                "topic": "Chemical Reactions",
                "subtopic": "Redox",
                "definition": "Oxidation involves the gain of oxygen or loss of electrons (OIL), while reduction involves the loss of oxygen or gain of electrons (RIG). Both processes happen simultaneously.",
                "key_formula": "OIL RIG (Oxidation is Loss, Reduction is Gain of e⁻)",
                "difficulty": 4,
                "estimated_minutes": 30,
                "color": "#C084FC",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "redox_cell",
                    "title": "Galvanic Redox Cell Visualizer",
                    "description": "Watch electron transfer between anode and cathode half-reactions.",
                    "variables": [
                        {"id": "metal_activity", "label": "Anode Activity Index", "default": 3, "min": 1, "max": 5, "step": 1, "unit": ""}
                    ]
                }
            }
        ],
        "edges": [
            {"from_id": "CHEM_01", "to_id": "CHEM_02", "edge_type": "prerequisite", "confidence": 1.0},
            {"from_id": "CHEM_01", "to_id": "CHEM_03", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "CHEM_02", "to_id": "CHEM_04", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "EC_01", "to_id": "CHEM_01", "edge_type": "foundation", "confidence": 0.8}
        ],
        "misconceptions": [
            {
                "misconception_id": "MIS_CHEM_01",
                "statement": "Rusting of iron is purely an evaporation or physical weathering process.",
                "correct_model": "Rusting is an electrochemical redox reaction where iron reacts with oxygen and moisture to form hydrated iron(III) oxide: 4Fe + 3O₂ + 2xH₂O -> 2Fe₂O₃·xH₂O.",
                "topic": "Chemical Reactions",
                "severity": "high"
            }
        ],
        "challenges": [
            {
                "challenge_id": "CHAL_CHEM_01",
                "concept_id": "CHEM_01",
                "question": "Balance the reaction: Fe + H₂O -> Fe₃O₄ + H₂. What are the stoichiometric coefficients?",
                "answer": "3 Fe + 4 H₂O -> 1 Fe₃O₄ + 4 H₂",
                "answer_unit": "coeffs: 3, 4, 1, 4",
                "explanation": "Balancing oxygen first requires 4 H₂O to yield 4 oxygens in Fe₃O₄. This gives 8 hydrogens, requiring 4 H₂. Finally, 3 iron atoms balance 3 Fe.",
                "difficulty": 3,
                "challenge_type": "calculation"
            }
        ]
    },
    "thermodynamics": {
        "title": "Thermodynamics & Heat Engines",
        "subject": "Physics",
        "filename": "NCERT_Class_11_Thermodynamics.pdf",
        "author": "NCERT Physics Directorate",
        "concepts": [
            {
                "concept_id": "THERM_01",
                "label": "Zeroth Law & Thermal Equilibrium",
                "topic": "Thermodynamics",
                "subtopic": "Equilibrium",
                "definition": "If two systems are each in thermal equilibrium with a third system, they are in thermal equilibrium with each other, defining temperature as a state variable.",
                "key_formula": "T_A = T_B  and  T_B = T_C  =>  T_A = T_C",
                "difficulty": 2,
                "estimated_minutes": 20,
                "color": "#38BDF8",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "heat_diffusion",
                    "title": "Thermal Equilibrium Sandbox",
                    "description": "Place hot and cold blocks in thermal contact and observe heat equilibration.",
                    "variables": [
                        {"id": "block_a_temp", "label": "Block A Temp (K)", "default": 373, "min": 250, "max": 500, "step": 10, "unit": "K"},
                        {"id": "block_b_temp", "label": "Block B Temp (K)", "default": 293, "min": 250, "max": 500, "step": 10, "unit": "K"}
                    ]
                }
            },
            {
                "concept_id": "THERM_02",
                "label": "First Law: Internal Energy & Work",
                "topic": "Thermodynamics",
                "subtopic": "Energy",
                "definition": "The change in internal energy of a closed system equals the heat added minus work done by the system: ΔU = Q - W.",
                "key_formula": "ΔU = Q - W  |  W = ∫ P dV",
                "difficulty": 3,
                "estimated_minutes": 30,
                "color": "#4C7DFF",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "piston_gas_lab",
                    "title": "Piston Gas Work & Enthalpy Simulator",
                    "description": "Compress or expand the ideal gas cylinder and measure work done on/by the gas.",
                    "variables": [
                        {"id": "heat_in_joules", "label": "Heat Added (Q)", "default": 500, "min": 0, "max": 2000, "step": 50, "unit": "J"},
                        {"id": "external_pressure", "label": "External Pressure (atm)", "default": 1.0, "min": 0.5, "max": 5.0, "step": 0.5, "unit": "atm"}
                    ]
                }
            },
            {
                "concept_id": "THERM_03",
                "label": "Carnot Engine & Maximum Efficiency",
                "topic": "Thermodynamics",
                "subtopic": "Heat Engines",
                "definition": "No heat engine operating between two heat reservoirs can be more efficient than a reversible Carnot engine: η_max = 1 - T_cold / T_hot.",
                "key_formula": "η = 1 - T_C / T_H  =  W / Q_H",
                "difficulty": 4,
                "estimated_minutes": 35,
                "color": "#FFB020",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "carnot_cycle",
                    "title": "Carnot P-V Cycle Simulator",
                    "description": "Trace isothermal and adiabatic strokes across the P-V indicator diagram.",
                    "variables": [
                        {"id": "t_hot", "label": "Hot Reservoir (T_H)", "default": 600, "min": 400, "max": 1000, "step": 20, "unit": "K"},
                        {"id": "t_cold", "label": "Cold Reservoir (T_C)", "default": 300, "min": 200, "max": 400, "step": 10, "unit": "K"}
                    ]
                }
            }
        ],
        "edges": [
            {"from_id": "THERM_01", "to_id": "THERM_02", "edge_type": "prerequisite", "confidence": 1.0},
            {"from_id": "THERM_02", "to_id": "THERM_03", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "EC_01", "to_id": "THERM_01", "edge_type": "foundation", "confidence": 0.8}
        ],
        "misconceptions": [
            {
                "misconception_id": "MIS_THERM_01",
                "statement": "An engine can achieve 100% thermal efficiency if we eliminate all mechanical friction.",
                "correct_model": "Even with zero friction, the Second Law of Thermodynamics dictates that heat cannot be converted into work without discharging some heat to a lower-temperature sink (Kelvin-Planck statement).",
                "topic": "Thermodynamics",
                "severity": "high"
            }
        ],
        "challenges": [
            {
                "challenge_id": "CHAL_THERM_01",
                "concept_id": "THERM_03",
                "question": "A Carnot engine absorbs 1000 J of heat from a reservoir at 600 K and exhausts heat to a reservoir at 300 K. What is its efficiency and work done?",
                "answer": "Efficiency = 50%, Work = 500 J",
                "answer_unit": "50%, 500 J",
                "explanation": "η = 1 - (300 / 600) = 1 - 0.5 = 0.50 (50%). Work = η · Q_in = 0.50 · 1000 J = 500 J.",
                "difficulty": 3,
                "challenge_type": "calculation"
            }
        ]
    },
    "magnetism": {
        "title": "Magnetic Effects of Electric Current",
        "subject": "Physics",
        "filename": "NCERT_Class_10_Magnetism.pdf",
        "author": "NCERT Physics Directorate",
        "concepts": [
            {
                "concept_id": "MAG_01",
                "label": "Magnetic Fields & Field Lines",
                "topic": "Magnetism",
                "subtopic": "Fields",
                "definition": "A magnetic field is the region around a magnet or moving charge where magnetic forces can be detected. Field lines emerge from North and enter South poles in closed loops.",
                "key_formula": "B = μ₀·I / (2π·r)",
                "difficulty": 2,
                "estimated_minutes": 20,
                "color": "#38BDF8",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "magnetic_dipole",
                    "title": "Magnetic Field Line Visualizer",
                    "description": "Move compass needles around permanent magnets and live conductors.",
                    "variables": [
                        {"id": "field_strength", "label": "Magnet Strength (Tesla)", "default": 1.2, "min": 0.2, "max": 3.0, "step": 0.2, "unit": "T"}
                    ]
                }
            },
            {
                "concept_id": "MAG_02",
                "label": "Right-Hand Thumb Rule & Solenoids",
                "topic": "Magnetism",
                "subtopic": "Electromagnets",
                "definition": "Current in a straight wire creates concentric magnetic rings given by Maxwell's Right-Hand Grip Rule. Inside a solenoid, the field is uniform: B = μ₀·n·I.",
                "key_formula": "B = μ₀·n·I  (Solenoid field)",
                "difficulty": 3,
                "estimated_minutes": 25,
                "color": "#4C7DFF",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "solenoid_lab",
                    "title": "Solenoid Field Density Bench",
                    "description": "Vary number of turns and electrical current to observe magnetic flux amplification.",
                    "variables": [
                        {"id": "turn_density_n", "label": "Turns per meter (n)", "default": 500, "min": 100, "max": 2000, "step": 100, "unit": "t/m"},
                        {"id": "current_i", "label": "Current (I)", "default": 2.5, "min": 0.5, "max": 10.0, "step": 0.5, "unit": "A"}
                    ]
                }
            },
            {
                "concept_id": "MAG_03",
                "label": "Lorentz Force & Electric Motors",
                "topic": "Magnetism",
                "subtopic": "Motors",
                "definition": "A moving charge or current-carrying conductor in a magnetic field experiences a deflecting Lorentz force perpendicular to both: F = I·(L × B) = B·I·L·sin(θ).",
                "key_formula": "F = B·I·L·sin(θ)  |  F = q(v × B)",
                "difficulty": 4,
                "estimated_minutes": 30,
                "color": "#FFB020",
                "simulation": {
                    "engine_type": "physics",
                    "simulation_type": "dc_motor_lab",
                    "title": "DC Motor Torque Simulator",
                    "description": "Watch Fleming's Left-Hand Rule in action as rotor coils spin in a uniform field.",
                    "variables": [
                        {"id": "b_field", "label": "Magnetic Field (B)", "default": 0.8, "min": 0.1, "max": 2.0, "step": 0.1, "unit": "T"},
                        {"id": "rotor_current", "label": "Rotor Current (I)", "default": 3.0, "min": 0.5, "max": 8.0, "step": 0.5, "unit": "A"}
                    ]
                }
            }
        ],
        "edges": [
            {"from_id": "MAG_01", "to_id": "MAG_02", "edge_type": "prerequisite", "confidence": 1.0},
            {"from_id": "MAG_02", "to_id": "MAG_03", "edge_type": "prerequisite", "confidence": 0.95},
            {"from_id": "EC_05", "to_id": "MAG_01", "edge_type": "foundation", "confidence": 0.85}
        ],
        "misconceptions": [
            {
                "misconception_id": "MIS_MAG_01",
                "statement": "Stationary electric charges experience a magnetic force when placed inside a magnetic field.",
                "correct_model": "Magnetic force requires relative velocity: F = q(v x B). If velocity v = 0, magnetic force is zero, regardless of field strength.",
                "topic": "Magnetism",
                "severity": "high"
            }
        ],
        "challenges": [
            {
                "challenge_id": "CHAL_MAG_01",
                "concept_id": "MAG_03",
                "question": "A straight wire of length 0.5 m carries a current of 4 A perpendicular to a 0.6 T magnetic field. What force acts on the wire?",
                "answer": "1.2 N",
                "answer_unit": "N",
                "explanation": "F = B · I · L · sin(90°) = 0.6 T · 4 A · 0.5 m · 1.0 = 1.2 Newtons.",
                "difficulty": 2,
                "challenge_type": "calculation"
            }
        ]
    }
}


class TopicFlowBuilder:
    """
    Automated Builder that synthesizes and inserts all assets for a given topic
    into SQLite database so they can be immediately explored in Brain Map,
    Simulation Lab, Socratic Learn, and Challenge Arena.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.DATABASE_PATH

    async def build_flow(
        self,
        topic_name: str,
        subject: str = "Science",
        student_id: int = 1,
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Builds the entire topic flow:
        - Resolves blueprint or synthesizes dynamic curriculum
        - Inserts into book_sources, dynamic_nodes, dynamic_edges, dynamic_challenges, dynamic_misconceptions
        - Returns structured manifest with live launchpad URLs
        """
        logger.info(f"Building complete topic flow for '{topic_name}' (subject: {subject})")
        
        # 1. Match blueprint or synthesize dynamic schema
        normalized = topic_name.lower().strip()
        matched_key = None
        for key in TOPIC_BLUEPRINTS:
            if key in normalized or normalized in key:
                matched_key = key
                break

        if matched_key:
            data = TOPIC_BLUEPRINTS[matched_key]
        else:
            # Generative fallback for arbitrary user-specified subjects
            data = self._generate_custom_blueprint(topic_name, subject)

        # 2. Persist to SQLite
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # A. Insert or update book_sources
            cursor = await db.execute("""
                SELECT id FROM book_sources WHERE title = ?
            """, (data["title"],))
            existing_book = await cursor.fetchone()

            if existing_book:
                book_id = existing_book["id"]
                await db.execute("""
                    UPDATE book_sources 
                    SET status = 'complete', total_concepts = ?, completed_at = datetime('now')
                    WHERE id = ?
                """, (len(data["concepts"]), book_id))
            else:
                cursor = await db.execute("""
                    INSERT INTO book_sources (filename, title, author, subject, total_pages, total_concepts, status, completed_at, uploaded_by)
                    VALUES (?, ?, ?, ?, 35, ?, 'complete', datetime('now'), ?)
                """, (
                    data["filename"],
                    data["title"],
                    data.get("author", "AI Curriculum Synthesizer"),
                    data.get("subject", subject),
                    len(data["concepts"]),
                    student_id
                ))
                book_id = cursor.lastrowid

            # B. Insert Dynamic Nodes
            for c in data["concepts"]:
                sim_str = json.dumps(c.get("simulation", {}))
                await db.execute("""
                    INSERT INTO dynamic_nodes (
                        book_id, concept_id, label, topic, subtopic, definition, key_formula, difficulty, estimated_minutes, color, simulation
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(book_id, concept_id) DO UPDATE SET
                        label = excluded.label,
                        definition = excluded.definition,
                        key_formula = excluded.key_formula,
                        difficulty = excluded.difficulty,
                        simulation = excluded.simulation
                """, (
                    book_id,
                    c["concept_id"],
                    c["label"],
                    c.get("topic", topic_name),
                    c.get("subtopic", ""),
                    c.get("definition", ""),
                    c.get("key_formula", ""),
                    c.get("difficulty", 3),
                    c.get("estimated_minutes", 25),
                    c.get("color", "#4C7DFF"),
                    sim_str
                ))

            # C. Insert Dynamic Edges
            for e in data.get("edges", []):
                await db.execute("""
                    INSERT INTO dynamic_edges (book_id, from_id, to_id, edge_type, confidence)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(book_id, from_id, to_id) DO UPDATE SET
                        confidence = excluded.confidence
                """, (
                    book_id,
                    e["from_id"],
                    e["to_id"],
                    e.get("edge_type", "prerequisite"),
                    e.get("confidence", 0.95)
                ))

            # D. Insert Dynamic Misconceptions
            for m in data.get("misconceptions", []):
                await db.execute("""
                    INSERT INTO dynamic_misconceptions (
                        book_id, misconception_id, statement, correct_model, topic, severity
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(book_id, misconception_id) DO UPDATE SET
                        statement = excluded.statement,
                        correct_model = excluded.correct_model
                """, (
                    book_id,
                    m["misconception_id"],
                    m["statement"],
                    m["correct_model"],
                    m.get("topic", topic_name),
                    m.get("severity", "medium")
                ))

            # E. Insert Dynamic Challenges
            for ch in data.get("challenges", []):
                await db.execute("""
                    INSERT INTO dynamic_challenges (
                        book_id, challenge_id, concept_id, question, answer, answer_unit, explanation, difficulty, challenge_type
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(book_id, challenge_id) DO UPDATE SET
                        question = excluded.question,
                        answer = excluded.answer,
                        explanation = excluded.explanation
                """, (
                    book_id,
                    ch["challenge_id"],
                    ch.get("concept_id", data["concepts"][0]["concept_id"]),
                    ch["question"],
                    ch.get("answer", ""),
                    ch.get("answer_unit", ""),
                    ch.get("explanation", ""),
                    ch.get("difficulty", 3),
                    ch.get("challenge_type", "calculation")
                ))

            # F. Auto-seed initial entry mastery so the first node is unlocked
            first_concept = data["concepts"][0]["concept_id"]
            await db.execute("""
                INSERT OR IGNORE INTO mastery (student_id, concept_id, level)
                VALUES (?, ?, 0.35)
            """, (student_id, first_concept))

            await db.commit()

        # Build response with launchpad shortcuts
        concepts_manifest = [
            {
                "id": c["concept_id"],
                "label": c["label"],
                "key_formula": c.get("key_formula", ""),
                "difficulty": c.get("difficulty", 3),
                "estimated_minutes": c.get("estimated_minutes", 25),
                "simulation_type": c.get("simulation", {}).get("simulation_type", "physics")
            }
            for c in data["concepts"]
        ]

        first_id = data["concepts"][0]["concept_id"]

        return {
            "status": "success",
            "message": f"Successfully synthesized complete topic flow for '{data['title']}'",
            "book_id": book_id,
            "title": data["title"],
            "subject": data.get("subject", subject),
            "concepts_count": len(data["concepts"]),
            "edges_count": len(data.get("edges", [])),
            "challenges_count": len(data.get("challenges", [])),
            "misconceptions_count": len(data.get("misconceptions", [])),
            "concepts": concepts_manifest,
            "launchpad": {
                "brain_map": f"/brainmap?topic={data['concepts'][0].get('topic', topic_name)}",
                "simulation_lab": f"/simulate/{first_id}",
                "socratic_learn": f"/learn/{first_id}",
                "challenge_arena": f"/arena",
                "story_mode": f"/story"
            }
        }

    def _generate_custom_blueprint(self, topic_name: str, subject: str) -> Dict[str, Any]:
        """
        Creates an intelligent 4-node foundational curriculum for any arbitrary topic.
        """
        clean_slug = "".join(c for c in topic_name if c.isalnum() or c == "_").upper()[:4] or "MOD"
        prefix = f"{clean_slug}_"

        c1_id = f"{prefix}01"
        c2_id = f"{prefix}02"
        c3_id = f"{prefix}03"
        c4_id = f"{prefix}04"

        return {
            "title": f"{topic_name.title()} Fundamentals",
            "subject": subject.capitalize(),
            "filename": f"{topic_name.replace(' ', '_')}_Curriculum.pdf",
            "author": "Autonomous Topic Synthesizer",
            "concepts": [
                {
                    "concept_id": c1_id,
                    "label": f"{topic_name.title()}: Core Principles",
                    "topic": topic_name,
                    "subtopic": "Foundations",
                    "definition": f"Fundamental governing laws and foundational relationships defining {topic_name}.",
                    "key_formula": "F_net = m·a  |  Conservation Law",
                    "difficulty": 2,
                    "estimated_minutes": 20,
                    "color": "#4C7DFF",
                    "simulation": {
                        "engine_type": "physics",
                        "simulation_type": "concept_explorer",
                        "title": f"{topic_name.title()} Interactive Sandbox",
                        "description": "Adjust baseline parameters to observe system responses and dynamic equilibrium.",
                        "variables": [
                            {"id": "param_intensity", "label": "Stimulus / Intensity", "default": 50, "min": 0, "max": 100, "step": 5, "unit": "%"},
                            {"id": "system_damping", "label": "System Damping", "default": 1.0, "min": 0.1, "max": 3.0, "step": 0.1, "unit": ""}
                        ]
                    }
                },
                {
                    "concept_id": c2_id,
                    "label": f"{topic_name.title()}: Rate Laws & Dynamics",
                    "topic": topic_name,
                    "subtopic": "Kinetics",
                    "definition": f"Dynamic evolution, gradients, and rate laws that govern state changes in {topic_name}.",
                    "key_formula": "dY/dt = k·(Y_max - Y)",
                    "difficulty": 3,
                    "estimated_minutes": 25,
                    "color": "#38BDF8",
                    "simulation": {
                        "engine_type": "physics",
                        "simulation_type": "rate_kinetics",
                        "title": f"{topic_name.title()} Rate Simulator",
                        "description": "Modulate rate constants to see accelerated or dampened state transitions.",
                        "variables": [
                            {"id": "rate_constant_k", "label": "Rate Constant (k)", "default": 0.5, "min": 0.1, "max": 2.0, "step": 0.1, "unit": "s⁻¹"}
                        ]
                    }
                },
                {
                    "concept_id": c3_id,
                    "label": f"{topic_name.title()}: Equilibrium & Stability",
                    "topic": topic_name,
                    "subtopic": "Equilibrium",
                    "definition": f"Equilibrium criteria, feedback loops, and stability analysis for {topic_name}.",
                    "key_formula": "K_eq = [Products] / [Reactants]  |  ΔG = 0",
                    "difficulty": 4,
                    "estimated_minutes": 30,
                    "color": "#FFB020",
                    "simulation": {
                        "engine_type": "physics",
                        "simulation_type": "stability_sandbox",
                        "title": "Feedback & Stability Sandbox",
                        "description": "Inject perturbations and evaluate whether the system recovers to its stable attractor state.",
                        "variables": [
                            {"id": "perturbation", "label": "Perturbation Impulse", "default": 20, "min": 5, "max": 50, "step": 5, "unit": "%"}
                        ]
                    }
                },
                {
                    "concept_id": c4_id,
                    "label": f"{topic_name.title()}: Capstone Applications",
                    "topic": topic_name,
                    "subtopic": "Synthesis",
                    "definition": f"Real-world engineering applications and complex synthesis problems using {topic_name}.",
                    "key_formula": "η = W_out / E_in  (Overall Performance)",
                    "difficulty": 4,
                    "estimated_minutes": 35,
                    "color": "#C084FC",
                    "simulation": {
                        "engine_type": "physics",
                        "simulation_type": "capstone_rig",
                        "title": "Capstone Engineering Rig",
                        "description": "Design an optimal configuration balancing efficiency, loss, and output capacity.",
                        "variables": [
                            {"id": "load_resistance", "label": "Load Factor", "default": 100, "min": 20, "max": 300, "step": 10, "unit": "Ω"}
                        ]
                    }
                }
            ],
            "edges": [
                {"from_id": c1_id, "to_id": c2_id, "edge_type": "prerequisite", "confidence": 1.0},
                {"from_id": c2_id, "to_id": c3_id, "edge_type": "prerequisite", "confidence": 0.95},
                {"from_id": c3_id, "to_id": c4_id, "edge_type": "prerequisite", "confidence": 0.90},
                {"from_id": "EC_01", "to_id": c1_id, "edge_type": "foundation", "confidence": 0.8}
            ],
            "misconceptions": [
                {
                    "misconception_id": f"MIS_{clean_slug}_01",
                    "statement": f"Assuming {topic_name} processes happen instantaneously without dissipation.",
                    "correct_model": f"Real physical systems governed by {topic_name} always exhibit finite transfer rates, dissipation, and entropy production.",
                    "topic": topic_name,
                    "severity": "medium"
                }
            ],
            "challenges": [
                {
                    "challenge_id": f"CHAL_{clean_slug}_01",
                    "concept_id": c1_id,
                    "question": f"Which fundamental principle primarily governs equilibrium in {topic_name}?",
                    "answer": "Conservation of Energy and Minimum Free Energy State",
                    "answer_unit": "Concept Rule",
                    "explanation": f"All natural systems in {topic_name} spontaneously evolve toward minimum potential energy and maximum entropy of the universe.",
                    "difficulty": 3,
                    "challenge_type": "conceptual"
                }
            ]
        }


topic_flow_builder = TopicFlowBuilder()
