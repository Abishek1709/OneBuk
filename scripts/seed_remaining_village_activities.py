import sys
sys.path.insert(0, r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk')
from backend.core.activity_registry import activity_registry, ActivityRecord

new_seeds = [
    # ── 4. STATES OF MATTER & PARTICLE KINETICS ──
    ActivityRecord(
        activity_id="act_sim_matt_01",
        book_id="39",
        topic_id="matter",
        concept_ids=["MATT_01"],
        activity_type="SIMULATION",
        title="States of Matter & Particle Kinetics Bench",
        description="Interact with solid, liquid, and gas phases. Adjust temperature to observe thermal velocity, Brownian motion, and diffusion tracers.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.35,
        payload={
            "facility": "particle_kinetics",
            "engine_type": "matter",
            "default_state": "liquid",
            "temperature_k": 300,
            "prompt": "Increase the temperature and observe how thermal energy overcomes intermolecular attraction during the phase transition from liquid to gas."
        }
    ),
    ActivityRecord(
        activity_id="act_quiz_matt_01_01",
        book_id="39",
        topic_id="matter",
        concept_ids=["MATT_01"],
        activity_type="QUIZ",
        title="Kinetic Theory & Particle Motion Check",
        description="Verify understanding of particle kinetic energy and temperature relationships.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.3,
        payload={
            "question": "When the temperature of a substance increases, what happens to its constituent particles?",
            "options": [
                {"text": "Their kinetic energy increases and they move faster", "is_correct": True, "hint": "Temperature directly measures average kinetic energy."},
                {"text": "They lose energy and freeze in place", "is_correct": False, "hint": "Heating supplies energy to the particles."},
                {"text": "Their individual mass increases proportionally", "is_correct": False, "hint": "Mass of particles remains conserved."},
                {"text": "They stop colliding with each other", "is_correct": False, "hint": "Higher speeds lead to more frequent collisions."}
            ],
            "explanation": "Temperature is directly proportional to the average kinetic energy of particles: heating causes particles to vibrate and move faster."
        }
    ),
    ActivityRecord(
        activity_id="act_game_matt_match",
        book_id="39",
        topic_id="matter",
        concept_ids=["MATT_01"],
        activity_type="GAME",
        title="States of Matter Property Sorter",
        description="Sort macroscopic properties into Solid, Liquid, or Gas categories.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.3,
        payload={
            "game_type": "sort_categories",
            "categories": ["Solid", "Liquid", "Gas"],
            "items": [
                {"text": "Definite shape and definite volume", "category": "Solid"},
                {"text": "Takes the shape of its container with fixed volume", "category": "Liquid"},
                {"text": "Highly compressible with no fixed volume", "category": "Gas"},
                {"text": "Particles vibrate in rigid fixed lattice positions", "category": "Solid"}
            ]
        }
    ),

    # ── 5. MATHEMATICS: QUADRILATERALS ──
    ActivityRecord(
        activity_id="act_sim_quad_01",
        book_id="2",
        topic_id="quadrilaterals",
        concept_ids=["QUAD_01"],
        activity_type="SIMULATION",
        title="Quadrilateral Dynamic Geometry Sandbox",
        description="Manipulate 4 vertices on a 2D coordinate grid to verify the 360° interior angle sum and parallelogram properties.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.4,
        payload={
            "facility": "geometry_sandbox",
            "engine_type": "geometry",
            "default_shape": "quadrilateral",
            "prompt": "Move any vertex and observe why the sum of angles ∠A + ∠B + ∠C + ∠D remains identically 360°."
        }
    ),
    ActivityRecord(
        activity_id="act_quiz_quad_01_01",
        book_id="2",
        topic_id="quadrilaterals",
        concept_ids=["QUAD_01"],
        activity_type="QUIZ",
        title="Quadrilateral Angle Sum Property Quiz",
        description="Test proof understanding of quadrilateral interior angles.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.35,
        payload={
            "question": "Why is the sum of the interior angles of any convex quadrilateral always equal to 360°?",
            "options": [
                {"text": "A diagonal divides the quadrilateral into two triangles, each having an angle sum of 180°", "is_correct": True, "hint": "Exactly! 180° + 180° = 360°."},
                {"text": "Because every quadrilateral must contain four 90° right angles", "is_correct": False, "hint": "Only rectangles and squares have all 90° angles."},
                {"text": "Because circles always measure 360° and can enclose any polygon", "is_correct": False, "hint": "The proof relies on triangle decomposition."},
                {"text": "By the Pythagorean theorem applied to the perimeter", "is_correct": False, "hint": "Pythagoras applies to right-angled triangles."}
            ],
            "explanation": "Drawing any diagonal partitions the quadrilateral into two triangles. The angle sum is therefore 180° + 180° = 360°."
        }
    ),

    # ── 6. SOCIAL SCIENCE: THE FRENCH REVOLUTION ──
    ActivityRecord(
        activity_id="act_quiz_fr_01_01",
        book_id="3",
        topic_id="the_french_revolution",
        concept_ids=["FR_01"],
        activity_type="QUIZ",
        title="Three Estates & Feudal Privileges Assessment",
        description="Analyze the social and economic structure of Old Regime France prior to 1789.",
        status="READY",
        source="CURRICULUM_SEED",
        difficulty=0.4,
        payload={
            "question": "In 18th-century French society under the Old Regime, which group bore the entire burden of paying direct state taxes (the taille)?",
            "options": [
                {"text": "The Third Estate (peasants, artisans, merchants, and professionals)", "is_correct": True, "hint": "Correct! The First (Clergy) and Second (Nobility) Estates were exempt from direct taxation."},
                {"text": "The First Estate (the Clergy)", "is_correct": False, "hint": "The Clergy collected tithes and paid zero direct taxes."},
                {"text": "The Second Estate (the Nobility)", "is_correct": False, "hint": "The Nobility enjoyed feudal tax exemptions."},
                {"text": "The royal court of Versailles exclusively", "is_correct": False, "hint": "The crown consumed taxes rather than paying them."}
            ],
            "explanation": "Only members of the Third Estate paid direct taxes (taille) and feudal dues, while the Clergy and Nobility enjoyed complete tax exemptions."
        }
    )
]

for rec in new_seeds:
    aid = activity_registry.register_activity(rec)
    print(f"Registered activity: {aid} ({rec.title})")

print("SUCCESS: Seeded Matter, Quadrilaterals, and French Revolution activities into ActivityRegistry")
