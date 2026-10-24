"""
OneBuk / IAECLS — Authoritative Matter Curriculum Compiler
==========================================================
Extracts and structures Class 9 Science Chapter 1: "Matter in Our Surroundings"
into:
1. SQLite tables: curriculum_concepts, curriculum_activities, curriculum_questions
2. SQLite tables: dynamic_nodes, book_sources, book_chunks
3. Binary Knowledge Packs: DATA/knowledge_packs/science_matter.pkg & matter.pkg
"""

import sys
import json
import sqlite3
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.document_schema import (
    DocumentTree, ChapterNode, SectionNode, ConceptBlockNode,
    BlockType, BoundingBox, ProvenanceRecord
)
from backend.core.knowledge_pack import KnowledgePackCompiler

DB_PATH = ROOT_DIR / "DATABASE" / "onebuk.db"
PKG_DIR = ROOT_DIR / "DATA" / "knowledge_packs"
PKG_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────────────────────────────────────────
# 1. CURRICULUM CONCEPTS (10 Sequential Steps)
# ─────────────────────────────────────────────────────────────────────────────

CONCEPTS = [
    {
        "concept_id": "MATT_01",
        "sequence_order": 1,
        "title": "Physical Nature of Matter",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.1",
        "start_page": 1,
        "end_page": 1,
        "prerequisite_id": None,
        "learning_objectives": [
            "Define matter as anything that occupies space and has mass.",
            "Understand the historical classification of matter into five basic elements (Panch Tatva).",
            "Differentiate between continuous and particulate models of matter."
        ],
        "textbook_definition": "Everything in this universe is made up of material which scientists have named 'matter'. Matter is anything that has mass and volume (occupies space). Early Indian philosophers classified matter into five basic elements — air, earth, fire, sky and water (Panch Tatva).",
        "core_explanation": "When we look around, we observe a wide variety of things with different shapes, sizes, and textures. Modern scientists classify matter based on its physical properties and chemical nature. Physically, matter is not continuous like a solid block of wood; it is made up of countless tiny individual particles, much like a sand beach made of individual grains.",
        "everyday_examples": [
            "The air we breathe, the food we eat, stones, clouds, stars, plants, and animals are all matter.",
            "Even a single drop of water or a single particle of sand is matter because each possesses mass and occupies volume.",
            "Feelings like love, hate, cold, or thoughts are sensations and mental states — they are NOT matter because they have no mass and take up no space."
        ],
        "activity_ids": ["act_1_1"],
        "question_ids": ["q_p3_1"]
    },
    {
        "concept_id": "MATT_02",
        "sequence_order": 2,
        "title": "Matter is Made Up of Particles",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.1.2",
        "start_page": 1,
        "end_page": 2,
        "prerequisite_id": "MATT_01",
        "learning_objectives": [
            "Demonstrate that particles of matter are unimaginably tiny.",
            "Understand serial dilution and microscopic scale.",
            "Estimate particle counts from visible physical changes."
        ],
        "textbook_definition": "The particles of matter are very small — they are small beyond our imagination! Just 2-3 crystals of potassium permanganate can impart color to a large volume of water (as much as 1000 litres), proving that there must be millions of tiny particles in just one tiny crystal.",
        "core_explanation": "Through repeated dilution experiments, even after diluting a concentrated solution 5 to 8 times, the color remains faintly visible. With each dilution, although the color becomes lighter, the particles continue to divide into smaller and smaller fractions. Ultimately a stage is reached where particles cannot divide further into smaller units.",
        "everyday_examples": [
            "Dissolving 2 ml of Dettol in water: even with repeated dilutions, the characteristic smell can still be detected throughout the entire bucket of water.",
            "A drop of ink coloring an entire glass of water as its millions of constituent particles disperse."
        ],
        "activity_ids": ["act_1_2"],
        "question_ids": ["q_p3_4"]
    },
    {
        "concept_id": "MATT_03",
        "sequence_order": 3,
        "title": "Particles of Matter Have Space Between Them",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.2.1",
        "start_page": 2,
        "end_page": 2,
        "prerequisite_id": "MATT_02",
        "learning_objectives": [
            "Explain intermolecular / interparticle spaces in matter.",
            "Explain why dissolving solute does not increase total liquid volume.",
            "Relate interparticle spaces across solids, liquids, and gases."
        ],
        "textbook_definition": "Particles of matter have spaces between them (intermolecular spaces). When we dissolve salt, sugar, Dettol, or potassium permanganate in water, particles of one type of matter get into the spaces between particles of the other.",
        "core_explanation": "When salt is added to a beaker of water and stirred, the salt completely disappears, yet the water level does not rise. This happens because the particles of salt separate and fit neatly into the preexisting spaces between the water particles. This confirms that matter is particulate and contains interparticle empty space.",
        "everyday_examples": [
            "Making lemonade (nimbu paani), tea, or coffee: sugar and lemon juice particles evenly distribute into the spaces between water particles.",
            "A diver cutting through swimming pool water because liquid water particles have sufficient space between them to be pushed aside."
        ],
        "activity_ids": ["act_1_1"],
        "question_ids": ["q_p3_3"]
    },
    {
        "concept_id": "MATT_04",
        "sequence_order": 4,
        "title": "Particles are Continuously Moving; Diffusion and Temperature",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.2.2",
        "start_page": 2,
        "end_page": 3,
        "prerequisite_id": "MATT_03",
        "learning_objectives": [
            "Define kinetic energy of particles of matter.",
            "Define diffusion as the spontaneous intermixing of particles of two different types of matter on their own.",
            "Explain the direct relationship between temperature, kinetic energy, and the rate of diffusion."
        ],
        "textbook_definition": "Particles of matter are continuously moving, which means that they possess what we call kinetic energy. As temperature rises, particles move faster because an increase in temperature increases the kinetic energy of the particles. The spontaneous intermixing of particles of two different types of matter on their own is called diffusion. On heating, diffusion becomes faster.",
        "core_explanation": "Particles of matter are never at rest. In an unlit incense stick, particles have lower kinetic energy, so you must get close to smell it. Once lit, heat increases the kinetic energy of the vapor particles, causing them to move rapidly and mix with air particles, spreading meters away. Similarly, crystals of potassium permanganate or copper sulphate diffuse significantly faster in hot water than in cold water.",
        "everyday_examples": [
            "The aroma of hot sizzling food reaches you several meters away, but to smell cold food you have to go right up to it.",
            "A drop of blue or red ink dropped into a glass of water slowly spreads out on its own until the entire liquid is evenly colored.",
            "The smell of perfume spreading across an entire room without any breeze."
        ],
        "activity_ids": ["act_1_3", "act_1_4", "act_1_5"],
        "question_ids": ["q_p3_2", "q_ex_3"]
    },
    {
        "concept_id": "MATT_05",
        "sequence_order": 5,
        "title": "Particles of Matter Attract One Another",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.2.3",
        "start_page": 3,
        "end_page": 4,
        "prerequisite_id": "MATT_04",
        "learning_objectives": [
            "Understand intermolecular forces of attraction.",
            "Compare the strength of attraction across solids, liquids, and gases.",
            "Relate particle attraction to rigidity, cohesion, and resistance to deformation."
        ],
        "textbook_definition": "Particles of matter have an attractive force acting between them. This force keeps the particles bonded together. The strength of this force of attraction varies from one substance to another, being strongest in solids, intermediate in liquids, and weakest in gases.",
        "core_explanation": "If you take an iron nail, a piece of chalk, and a rubber band, and attempt to break them by hammering, cutting, or stretching: the iron nail resists breaking because its particles are held by very strong attractive forces. The rubber band stretches under force and recovers its shape, while the chalk breaks easily under minor force because its interparticle attraction is relatively weak.",
        "everyday_examples": [
            "Trying to break a stream of water from a tap with your fingers: the stream cuts momentarily around your finger and rejoins immediately because liquid particles attract each other.",
            "An iron almirah or wooden table holds its rigid shape because internal particle attraction is strong enough to resist external forces.",
            "Human chain analogies: dancers locked tightly by their waists are much harder to break apart than individuals touching only with fingertips."
        ],
        "activity_ids": ["act_1_6", "act_1_7", "act_1_8"],
        "question_ids": ["q_p3_4", "q_ex_4"]
    },
    {
        "concept_id": "MATT_06",
        "sequence_order": 6,
        "title": "States of Matter: Solids, Liquids, and Gases",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.3",
        "start_page": 4,
        "end_page": 6,
        "prerequisite_id": "MATT_05",
        "learning_objectives": [
            "Characterize solids: definite shape, distinct boundaries, fixed volume, negligible compressibility, high rigidity.",
            "Characterize liquids: no fixed shape, fixed volume, fluidity, take the shape of the container.",
            "Characterize gases: no fixed shape or volume, highly compressible, rapid random movement, exert pressure on walls."
        ],
        "textbook_definition": "Matter around us exists in three physical states: solid, liquid, and gas. These states arise due to the variation in the characteristics of the particles of matter: their spaces, attractive forces, and kinetic movement. Gases are highly compressible compared to solids and liquids.",
        "core_explanation": "In solids, particles are tightly packed in fixed lattice positions with minimum space and maximum attraction; hence solids possess definite shape and volume. In liquids, particles have greater freedom of movement and slightly larger spaces, allowing liquids to flow (fluidity) and take container shapes while maintaining fixed volume. In gases, particles possess maximum kinetic energy and negligible attraction, moving in all directions at high speed, filling any container completely and exerting pressure through wall collisions.",
        "everyday_examples": [
            "Liquefied Petroleum Gas (LPG) cylinders and Compressed Natural Gas (CNG) vehicles: large volumes of gas compressed into compact cylinders due to high gas compressibility.",
            "Oxygen cylinders in hospitals providing high volumes of gas from relatively small containers.",
            "Ice floating on water: although solid, ice has a cage-like crystalline structure with more empty space between molecules than liquid water, giving it lower density."
        ],
        "activity_ids": ["act_1_9", "act_1_10", "act_1_11"],
        "question_ids": ["q_p6_1", "q_p6_2", "q_p6_3", "q_p6_4"]
    },
    {
        "concept_id": "MATT_07",
        "sequence_order": 7,
        "title": "Changes of State, Latent Heat, and Sublimation",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.4.1",
        "start_page": 6,
        "end_page": 8,
        "prerequisite_id": "MATT_06",
        "learning_objectives": [
            "Define melting point, boiling point, and Kelvin-Celsius temperature conversions (K = °C + 273.15).",
            "Explain latent heat of fusion (energy absorbed during melting without temperature change).",
            "Explain latent heat of vaporisation (energy absorbed during boiling without temperature change).",
            "Define sublimation as the direct transition from solid to gas without entering the liquid state."
        ],
        "textbook_definition": "The temperature at which a solid melts to become a liquid at atmospheric pressure is called its melting point (for ice: 0°C or 273.15 K). The heat energy absorbed by a substance during change of state without showing any rise in temperature is called latent heat (hidden heat). Latent heat of fusion is the amount of heat energy required to change 1 kg of a solid into liquid at atmospheric pressure at its melting point. Sublimation is a change of state directly from solid to gas without changing into liquid state.",
        "core_explanation": "When ice is heated, its temperature stays fixed at 0°C until every crystal has melted. The supplied heat energy is consumed in overcoming the attractive forces between ice particles rather than increasing kinetic energy. Similarly, boiling water stays at 100°C because heat is used as latent heat of vaporisation. Consequently, steam at 100°C possesses more thermal energy and causes more severe burns than boiling water at 100°C. Substances like camphor, ammonium chloride, and naphthalene undergo sublimation directly from solid to gas.",
        "everyday_examples": [
            "Naphthalene balls placed in clothes disappear completely over time without leaving behind any liquid or residue due to sublimation.",
            "Ice at 273 K is more effective for cooling drinks than water at 273 K because each gram of ice absorbs an extra 334 Joules of latent heat of fusion.",
            "Burns caused by steam are much more severe than burns caused by boiling water at the same temperature (100°C)."
        ],
        "activity_ids": ["act_1_12", "act_1_13"],
        "question_ids": ["q_p9_1", "q_p9_2", "q_p9_3", "q_ex_7", "q_ex_8"]
    },
    {
        "concept_id": "MATT_08",
        "sequence_order": 8,
        "title": "Effect of Change of Pressure",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.4.2",
        "start_page": 8,
        "end_page": 8,
        "prerequisite_id": "MATT_07",
        "learning_objectives": [
            "Explain how applying high pressure and lowering temperature liquefies gases.",
            "Understand interconversion between the three states of matter.",
            "Define solid carbon dioxide (dry ice) and atmospheric pressure units."
        ],
        "textbook_definition": "Applying pressure and reducing temperature can liquefy gases. Solid carbon dioxide (CO2) is stored under high pressure. It changes directly into gaseous state on decrease of pressure to 1 atmosphere without coming into liquid state; this is why solid carbon dioxide is known as dry ice.",
        "core_explanation": "When a gas inside a cylinder is compressed by pushing a piston down while cooling the container, the gas particles are forced much closer together. The attractive forces between particles begin to dominate, transforming the gas into a liquid. Thus, pressure and temperature determine the physical state of any substance.",
        "everyday_examples": [
            "Solid CO2 (dry ice) used in deep refrigeration and stage fog effects because it sublimates cleanly into gas without leaving liquid moisture.",
            "Liquefied oxygen and nitrogen manufactured by compressing and cooling atmospheric air."
        ],
        "activity_ids": [],
        "question_ids": ["q_p9_4"]
    },
    {
        "concept_id": "MATT_09",
        "sequence_order": 9,
        "title": "Evaporation, Influencing Factors, and Cooling Mechanism",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.5",
        "start_page": 9,
        "end_page": 11,
        "prerequisite_id": "MATT_07",
        "learning_objectives": [
            "Define evaporation as surface phenomenon occurring at any temperature below boiling point.",
            "Identify four factors that increase rate of evaporation: surface area, temperature, wind speed, and decreased humidity.",
            "Explain the physical mechanism of evaporative cooling: particles absorb latent heat from surroundings."
        ],
        "textbook_definition": "Evaporation is the phenomenon of change of a liquid into vapours at any temperature below its boiling point. It is a surface phenomenon. Particles at the surface gain enough kinetic energy to break away from the forces of attraction of other particles. During evaporation, the particles of liquid absorb energy from the surroundings to regain the energy lost, which makes the surroundings cold.",
        "core_explanation": "Unlike boiling, which is a bulk phenomenon occurring only at a fixed boiling point, evaporation happens quietly at the liquid surface at all temperatures. When energetic surface particles escape into vapour, the average kinetic energy of the remaining liquid drops. The liquid then absorbs heat from its container and surroundings, producing a noticeable cooling effect.",
        "everyday_examples": [
            "Water kept in an earthen pot (matka) stays cool in summer because water seeps through microscopic pores and continuously evaporates from the outer surface, absorbing heat from the pot.",
            "Pouring acetone, spirit, or perfume on your palm: your palm feels cold because the volatile liquid rapidly evaporates by absorbing heat from your skin.",
            "Wearing cotton clothes during summer: cotton absorbs perspiration and exposes it to air, aiding faster evaporation which cools our body.",
            "A desert cooler cools better on a hot, dry day because high temperature and low humidity dramatically accelerate the rate of water evaporation.",
            "Sipping hot tea faster from a saucer than a cup because the saucer has a much larger surface area, accelerating evaporative cooling."
        ],
        "activity_ids": ["act_1_14"],
        "question_ids": ["q_p10_1", "q_p10_2", "q_p10_3", "q_p10_4", "q_p10_5"]
    },
    {
        "concept_id": "MATT_10",
        "sequence_order": 10,
        "title": "Textbook Exercises and Mastery Assessment",
        "chapter_title": "Matter in Our Surroundings",
        "section_number": "1.6",
        "start_page": 12,
        "end_page": 13,
        "prerequisite_id": "MATT_09",
        "learning_objectives": [
            "Synthesize particulate nature, state changes, kinetic theory, and evaporation.",
            "Solve numerical conversions between Celsius and Kelvin scales.",
            "Apply scientific reasoning to explain textbook exercises and NCERT questions."
        ],
        "textbook_definition": "Complete mastery review covering all principles of Chapter 1: particulate nature of matter, kinetic theory, states of matter, latent heat, effect of temperature and pressure, sublimation, and evaporative cooling.",
        "core_explanation": "Students demonstrate comprehensive understanding by applying core definitions, kinetic particle models, and mathematical conversions (K = °C + 273.15) to solve the 9 standard NCERT chapter-end exercises.",
        "everyday_examples": [
            "Converting 293 K to Celsius: 293 - 273.15 = 19.85°C (approx 20°C).",
            "Converting 25°C to Kelvin: 25 + 273.15 = 298.15 K (approx 298 K).",
            "Explaining why steam causes more severe burns than boiling water at 100°C due to latent heat of vaporisation."
        ],
        "activity_ids": [],
        "question_ids": ["q_ex_1", "q_ex_2", "q_ex_3", "q_ex_4", "q_ex_5", "q_ex_6", "q_ex_7", "q_ex_8", "q_ex_9"]
    }
]

# ─────────────────────────────────────────────────────────────────────────────
# 2. CURRICULUM ACTIVITIES (All 14 Textbook Activities)
# ─────────────────────────────────────────────────────────────────────────────

ACTIVITIES = [
    {
        "activity_id": "act_1_1",
        "activity_number": "1.1",
        "title": "Matter is Particulate and Has Spaces",
        "concept_id": "MATT_01",
        "page": 1,
        "purpose": "To observe whether dissolving salt or sugar causes an increase in water volume.",
        "materials": ["100 mL glass beaker", "water", "salt or sugar", "glass stirring rod"],
        "steps": [
            "Take a 100 mL beaker and fill half of it with water.",
            "Carefully mark the water level on the beaker glass.",
            "Dissolve some salt or sugar into the water with the help of a glass stirring rod.",
            "Observe any change in the water level."
        ],
        "observations": "The salt dissolves completely into the water, and the liquid becomes transparent again. The water level does NOT change or rise.",
        "scientific_explanation": "Water is made of tiny particles with microscopic spaces between them. When salt dissolves, its particles separate and fit into the spaces between the water particles.",
        "conclusion": "Matter is made of tiny particles (not continuous), and there is empty space between the particles of matter.",
        "understanding_check": "Why does the water level remain exactly the same after dissolving a spoonful of salt?"
    },
    {
        "activity_id": "act_1_2",
        "activity_number": "1.2",
        "title": "How Small are Particles of Matter?",
        "concept_id": "MATT_02",
        "page": 1,
        "purpose": "To estimate the size and number of particles in a tiny crystal of potassium permanganate by serial dilution.",
        "materials": ["2-3 crystals of potassium permanganate (KMnO4)", "water", "100 mL beaker", "five 90 mL beakers/flasks", "measuring cylinder"],
        "steps": [
            "Dissolve 2-3 crystals of potassium permanganate in 100 mL of water in a beaker (Solution 1: deep pink).",
            "Take out approximately 10 mL of this solution and add it into 90 mL of clear water in a second beaker.",
            "Take out 10 mL of this diluted solution and add it into another 90 mL of clear water.",
            "Keep diluting the solution like this 5 to 8 times.",
            "Observe whether the water remains colored."
        ],
        "observations": "Even after diluting 5 to 8 times, the solution still remains distinctly colored (pink), although the shade becomes progressively lighter.",
        "scientific_explanation": "Just a few tiny crystals contain millions of microscopic particles. Each dilution disperses these particles across a greater volume of water without destroying them.",
        "conclusion": "Particles of matter are unimaginably tiny. A single crystal contains millions of tiny particles that keep dividing into smaller units.",
        "understanding_check": "What does the persistence of pink color after 8 dilutions tell us about the particles in a single crystal?"
    },
    {
        "activity_id": "act_1_3",
        "activity_number": "1.3",
        "title": "Diffusion of Incense Stick Particles in Air",
        "concept_id": "MATT_04",
        "page": 2,
        "purpose": "To compare the diffusion of particles from unlit versus lit incense sticks.",
        "materials": ["Incense stick (agarbatti)", "matchbox"],
        "steps": [
            "Place an unlit incense stick in a corner of your classroom. Observe how close you have to go to detect its scent.",
            "Now light the incense stick with a match. What happens?",
            "Record your observations from a distance across the room."
        ],
        "observations": "To smell the unlit stick, you must bring your nose right next to it. Once lit, its pleasant fragrance reaches you several meters away within seconds.",
        "scientific_explanation": "Heat gives the vaporized incense particles high kinetic energy. They move rapidly in all directions and spontaneously mix with the air particles (diffusion).",
        "conclusion": "Particles of matter are continuously moving. When temperature increases, kinetic energy increases and diffusion becomes much faster.",
        "understanding_check": "Why do the scent particles from a lit incense stick reach you across the room while an unlit stick requires you to be very close?"
    },
    {
        "activity_id": "act_1_4",
        "activity_number": "1.4",
        "title": "Rate of Diffusion: Ink vs Honey in Water",
        "concept_id": "MATT_04",
        "page": 2,
        "purpose": "To compare the diffusion rate of two different liquids (ink and honey) in water.",
        "materials": ["Two glasses or beakers", "water", "blue or red ink", "honey", "dropper"],
        "steps": [
            "Take two beakers and fill both with clean water.",
            "Put a drop of blue or red ink slowly along the side of the first beaker.",
            "Put a drop of honey in the same way into the second beaker.",
            "Leave both undisturbed in your room and observe what happens over time."
        ],
        "observations": "The ink drop spreads evenly throughout the water within minutes. The honey drop sinks to the bottom and takes many hours or days to diffuse completely without stirring.",
        "scientific_explanation": "Ink particles move easily and quickly diffuse into the intermolecular spaces of water. Honey has high viscosity and stronger internal cohesion, leading to a much slower diffusion rate.",
        "conclusion": "The rate of diffusion depends on the nature and viscosity of the diffusing substance.",
        "understanding_check": "Why does a drop of ink diffuse throughout water much faster than a drop of honey?"
    },
    {
        "activity_id": "act_1_5",
        "activity_number": "1.5",
        "title": "Effect of Temperature on Diffusion",
        "concept_id": "MATT_04",
        "page": 2,
        "purpose": "To determine how temperature affects the rate of diffusion in liquids.",
        "materials": ["Two glasses/beakers", "hot water", "cold water", "copper sulphate (CuSO4) or potassium permanganate crystals"],
        "steps": [
            "Drop a crystal of copper sulphate or potassium permanganate into a glass of hot water.",
            "Drop an identical crystal into another glass containing cold water.",
            "Do NOT stir the solutions. Allow the crystals to settle at the bottom.",
            "Observe the color spreading just above the crystals as time passes."
        ],
        "observations": "In the hot water, the deep color spreads upward rapidly and mixes quickly. In the cold water, the color spreads much more slowly and stays near the bottom for a long time.",
        "scientific_explanation": "Higher temperature gives water and solute particles greater kinetic energy, so they move faster and collide more vigorously, accelerating diffusion.",
        "conclusion": "The rate of diffusion increases directly with temperature because temperature increases the kinetic energy of particles.",
        "understanding_check": "Why does copper sulphate dissolve and diffuse faster in hot water than in cold water without any stirring?"
    },
    {
        "activity_id": "act_1_6",
        "activity_number": "1.6",
        "title": "Human Chain Model of Interparticle Attraction",
        "concept_id": "MATT_05",
        "page": 3,
        "purpose": "To model how the strength of bonding forces affects the stability of a structure.",
        "materials": ["Four groups of students", "open playground space"],
        "steps": [
            "Group 1 forms a chain by locking arms around each other's backs (like Idu Mishmi dancers).",
            "Group 2 forms a chain by holding hands.",
            "Group 3 forms a chain by touching each other with only their fingertips.",
            "Group 4 students run around and attempt to break the three chains into small clusters."
        ],
        "observations": "The fingertip chain (Group 3) is broken almost effortlessly. The hand-holding chain (Group 2) requires moderate force. The locked-arm chain (Group 1) is extremely difficult to break.",
        "scientific_explanation": "If each student represents a particle of matter, Group 1 models the strong attractive forces in solids, Group 2 represents liquids, and Group 3 represents weak attractions in gases.",
        "conclusion": "Particles of matter exert attractive forces on one another, and the magnitude of this force determines the state and cohesion of the substance.",
        "understanding_check": "Which human chain represents the particle forces in a solid, and why was it the hardest to break?"
    },
    {
        "activity_id": "act_1_7",
        "activity_number": "1.7",
        "title": "Force of Attraction in Solid Substances",
        "concept_id": "MATT_05",
        "page": 3,
        "purpose": "To compare the strength of attractive forces in iron, chalk, and rubber.",
        "materials": ["An iron nail", "a piece of chalk", "a rubber band", "hammer"],
        "steps": [
            "Try breaking an iron nail, a piece of chalk, and a rubber band by hammering, cutting, or stretching.",
            "Observe which object resists breaking the most."
        ],
        "observations": "The piece of chalk easily crumbles into powder with a single hammer strike. The rubber band stretches significantly and only snaps under high tension. The iron nail does not break even under heavy hammering.",
        "scientific_explanation": "Particles in the iron nail are bound by very strong metallic forces. The chalk particles have weak intermolecular attraction, while the rubber band has flexible polymer chains.",
        "conclusion": "The strength of the force of attraction between particles varies greatly across different solid materials.",
        "understanding_check": "In which of the three substances (iron nail, chalk, or rubber band) is the force of attraction between particles greatest?"
    },
    {
        "activity_id": "act_1_8",
        "activity_number": "1.8",
        "title": "Stream of Water Cohesion",
        "concept_id": "MATT_05",
        "page": 3,
        "purpose": "To observe cohesive attraction between liquid particles.",
        "materials": ["Water tap or water bottle with a nozzle"],
        "steps": [
            "Open a water tap so that a smooth, continuous stream of water flows.",
            "Try breaking the stream of water by slicing your finger through it.",
            "Observe whether the stream remains divided or reunites."
        ],
        "observations": "The finger momentarily divides the water stream, but immediately below the finger the stream reunites into a single flowing column.",
        "scientific_explanation": "Water molecules have mutual attractive forces (cohesion) that pull them back together as soon as the external obstacle is passed.",
        "conclusion": "Particles of liquids have significant attractive forces that maintain liquid continuity and surface cohesion.",
        "understanding_check": "Why does a stream of tap water immediately rejoin after being sliced by your finger?"
    },
    {
        "activity_id": "act_1_9",
        "activity_number": "1.9",
        "title": "Characteristics of the Solid State",
        "concept_id": "MATT_06",
        "page": 4,
        "purpose": "To verify that solids have definite shapes, distinct boundaries, and fixed volume.",
        "materials": ["A pen", "a book", "a needle", "a piece of wooden stick", "notebook and pencil"],
        "steps": [
            "Collect a pen, a book, a needle, and a piece of wooden stick.",
            "Trace the outline of each item in your notebook with a sharp pencil.",
            "Examine whether each item has a distinct boundary and fixed shape.",
            "Try compressing them by applying pressure with your hands."
        ],
        "observations": "Each object leaves a distinct, reproducible outline that does not change. Applying pressure does not alter their shape or compress them noticeably.",
        "scientific_explanation": "Particles in solids are closely packed in fixed positions with minimal intermolecular spaces and cannot easily move past each other.",
        "conclusion": "Solids possess definite shape, distinct boundaries, fixed volume, and negligible compressibility. They are rigid.",
        "understanding_check": "What two physical properties distinguish solids from liquids based on tracing their outlines?"
    },
    {
        "activity_id": "act_1_10",
        "activity_number": "1.10",
        "title": "Characteristics of the Liquid State",
        "concept_id": "MATT_06",
        "page": 4,
        "purpose": "To demonstrate that liquids have fixed volume but no fixed shape (fluidity).",
        "materials": ["Water", "cooking oil", "milk", "juice", "measuring cylinder", "different shaped containers (beaker, flask, bowl)"],
        "steps": [
            "Measure 50 mL of water using a measuring cylinder.",
            "Pour the 50 mL of water into a conical flask. Observe its shape.",
            "Pour the same 50 mL into a flat-bottomed bowl, then into a beaker.",
            "Spill some liquid on a flat floor and observe its behavior."
        ],
        "observations": "The liquid takes the shape of whatever container it is poured into, but its volume remains exactly 50 mL in all containers. When spilled on the floor, it flows readily.",
        "scientific_explanation": "Particles in liquids can slide past each other because attractive forces are weaker than in solids, but strong enough to keep them within a fixed volume.",
        "conclusion": "Liquids have no fixed shape (they take the shape of their container) but have a fixed volume. They flow and are called fluids.",
        "understanding_check": "Why do liquids flow and change shape while their total volume remains strictly constant?"
    },
    {
        "activity_id": "act_1_11",
        "activity_number": "1.11",
        "title": "Compressibility of Gases vs Liquids and Solids",
        "concept_id": "MATT_06",
        "page": 5,
        "purpose": "To compare the compressibility of gas (air), liquid (water), and solid (chalk).",
        "materials": ["Three 100 mL plastic syringes", "three rubber corks", "water", "chalk pieces", "petroleum jelly/Vaseline"],
        "steps": [
            "Take three 100 mL syringes and remove their pistons.",
            "Close the nozzle of all three syringes tightly by inserting each into a rubber cork.",
            "Leave the first syringe filled with air.",
            "Fill the second syringe with water.",
            "Fill the third syringe with pieces of chalk.",
            "Insert the pistons back (apply some petroleum jelly on piston edges for smooth movement).",
            "Push the piston into each syringe as hard as possible and observe."
        ],
        "observations": "In Syringe 1 (air), the piston pushes inward significantly with ease. In Syringe 2 (water) and Syringe 3 (chalk), the piston barely moves at all despite strong effort.",
        "scientific_explanation": "In gases, there are huge empty spaces between particles, allowing them to be forced much closer together. In liquids and solids, particles are already closely packed.",
        "conclusion": "Gases are highly compressible compared to liquids and solids.",
        "understanding_check": "Why can the piston of a syringe filled with air be compressed easily while one filled with water cannot?"
    },
    {
        "activity_id": "act_1_12",
        "activity_number": "1.12",
        "title": "Melting of Ice and Latent Heat",
        "concept_id": "MATT_07",
        "page": 6,
        "purpose": "To measure temperature during change of state and observe latent heat of fusion and vaporisation.",
        "materials": ["150 g ice cubes", "glass beaker", "laboratory thermometer (-10°C to 110°C)", "burner", "tripod stand", "wire gauze", "stirrer"],
        "steps": [
            "Take about 150 g of ice in a beaker and suspend a laboratory thermometer so that its bulb touches the ice.",
            "Start heating the beaker on a low flame.",
            "Note the temperature when ice begins to melt (0°C).",
            "Continuously stir the mixture and note the temperature every minute until all ice melts into water.",
            "Continue heating the water until it starts boiling (100°C).",
            "Observe the thermometer reading while water is boiling."
        ],
        "observations": "While ice is melting into water, the temperature stays strictly at 0°C (273 K) despite continuous heating. Once all ice has melted, the temperature rises to 100°C (373 K) and remains at 100°C as water boils into steam.",
        "scientific_explanation": "The supplied heat does not raise temperature because it is absorbed as 'latent heat' (hidden heat) to break the intermolecular bonds holding the particles in fixed positions.",
        "conclusion": "During a phase change, the temperature of a substance remains constant because heat is consumed as latent heat of fusion or vaporisation.",
        "understanding_check": "Where does the heat energy go when ice is heated at 0°C without any rise in thermometer reading?"
    },
    {
        "activity_id": "act_1_13",
        "activity_number": "1.13",
        "title": "Sublimation of Ammonium Chloride or Camphor",
        "concept_id": "MATT_07",
        "page": 8,
        "purpose": "To demonstrate direct solid-to-gas transition (sublimation) and gas-to-solid transition (deposition).",
        "materials": ["Ammonium chloride (NH4Cl) or camphor", "china dish", "glass funnel", "cotton plug", "burner", "tripod stand"],
        "steps": [
            "Crush some ammonium chloride or camphor into fine powder and place it in a china dish.",
            "Put an inverted glass funnel over the china dish.",
            "Put a cotton plug on the open upper stem of the funnel to prevent vapours from escaping.",
            "Heat slowly with a burner and observe the funnel walls."
        ],
        "observations": "White vapours rise directly from the solid powder without forming any liquid. The vapours cool upon hitting the upper colder walls of the funnel and solidify into white crystals.",
        "scientific_explanation": "Ammonium chloride changes directly from solid to gaseous state on heating (sublimation) and from vapour back to solid on cooling (deposition) without entering the liquid state.",
        "conclusion": "Certain substances sublimate directly between solid and gas without passing through the liquid phase.",
        "understanding_check": "What is the function of the cotton plug on the inverted funnel stem in the sublimation experiment?"
    },
    {
        "activity_id": "act_1_14",
        "activity_number": "1.14",
        "title": "Factors Affecting the Rate of Evaporation",
        "concept_id": "MATT_09",
        "page": 9,
        "purpose": "To investigate how surface area, wind speed, and humidity affect the rate of evaporation.",
        "materials": ["5 mL water in a test tube", "5 mL water in an open china dish", "another 5 mL in an open china dish", "measuring cylinder", "room with ceiling fan and closed cupboard"],
        "steps": [
            "Take 5 mL of water in a narrow test tube and place it near a window.",
            "Take 5 mL of water in an open china dish and keep it near a window or under a fan.",
            "Take 5 mL of water in an open china dish and keep it inside a closed dark cupboard.",
            "Record the time or days taken for the water to evaporate completely in each container.",
            "Repeat these observations on a rainy (humid) day and on a dry windy day."
        ],
        "observations": "Water in the china dish under the fan evaporates first. Water in the cupboard evaporates much slower. Water in the narrow test tube takes the longest. On rainy days, evaporation is noticeably slower everywhere.",
        "scientific_explanation": "Evaporation is a surface phenomenon. Greater surface area and wind speed allow more surface molecules to escape into air, while high humidity restricts additional water vapour uptake.",
        "conclusion": "The rate of evaporation increases with an increase in surface area, temperature, and wind speed, and decreases with an increase in humidity.",
        "understanding_check": "Why does water in an open china dish evaporate much faster than the same volume of water in a narrow test tube?"
    }
]

# ─────────────────────────────────────────────────────────────────────────────
# 3. CURRICULUM QUESTIONS (All In-Text Questions & Exercises)
# ─────────────────────────────────────────────────────────────────────────────

QUESTIONS = [
    # Page 3 Questions
    {
        "question_id": "q_p3_1",
        "concept_id": "MATT_01",
        "page": 3,
        "section": "Section 1.1 In-Text Questions",
        "question_number": "1",
        "question_text": "Which of the following are matter?\nChair, air, love, smell, hate, almonds, thought, cold, lemon water, smell of perfume.",
        "canonical_answer": "Matter is anything that occupies space and has mass.\n- Matter: Chair, air, almonds, lemon water, smell of perfume (perfume molecules in air).\n- NOT Matter: Love, hate, cold, thought (these are feelings, emotions, or sensations, with no mass or volume)."
    },
    {
        "question_id": "q_p3_2",
        "concept_id": "MATT_04",
        "page": 3,
        "section": "Section 1.2 In-Text Questions",
        "question_number": "2",
        "question_text": "Give reasons for the following observation: The smell of hot sizzling food reaches you several metres away, but to get the smell from cold food you have to go close.",
        "canonical_answer": "Particles of matter possess kinetic energy and are continuously moving. At higher temperatures, the kinetic energy of particles increases significantly, causing them to move faster and diffuse rapidly into air particles. Hence the vapour particles of hot sizzling food diffuse and reach several metres away. For cold food, particles have low kinetic energy and diffuse very slowly, requiring you to get close."
    },
    {
        "question_id": "q_p3_3",
        "concept_id": "MATT_03",
        "page": 3,
        "section": "Section 1.2 In-Text Questions",
        "question_number": "3",
        "question_text": "A diver is able to cut through water in a swimming pool. Which property of matter does this observation show?",
        "canonical_answer": "This observation demonstrates two fundamental properties of matter in the liquid state:\n1. Particles of matter have spaces between them (intermolecular spaces), allowing the diver's body to displace them.\n2. The force of attraction between liquid particles is moderate (not rigidly fixed as in solids), so it can be overcome by the physical force exerted by the diver."
    },
    {
        "question_id": "q_p3_4",
        "concept_id": "MATT_05",
        "page": 3,
        "section": "Section 1.2 In-Text Questions",
        "question_number": "4",
        "question_text": "What are the characteristics of the particles of matter?",
        "canonical_answer": "The four fundamental characteristics of the particles of matter are:\n1. Particles of matter are extremely small (unimaginably tiny).\n2. Particles of matter have spaces between them (intermolecular space).\n3. Particles of matter are continuously moving (possessing kinetic energy that increases with temperature).\n4. Particles of matter attract each other (with forces varying by state: solid > liquid > gas)."
    },

    # Page 6 Questions
    {
        "question_id": "q_p6_1",
        "concept_id": "MATT_06",
        "page": 6,
        "section": "Section 1.3 In-Text Questions",
        "question_number": "1",
        "question_text": "The mass per unit volume of a substance is called density (density = mass/volume). Arrange the following in order of increasing density: air, exhaust from chimneys, honey, water, chalk, cotton and iron.",
        "canonical_answer": "In order of increasing density (least dense to most dense):\nAir < Exhaust from chimneys < Cotton < Water < Honey < Chalk < Iron.\n- Note: Exhaust contains heavier soot/ash particles than clear air. Cotton has trapped air but denser cellulose fibers than water. Honey is denser than water due to high sugar concentration."
    },
    {
        "question_id": "q_p6_2",
        "concept_id": "MATT_06",
        "page": 6,
        "section": "Section 1.3 In-Text Questions",
        "question_number": "2",
        "question_text": "(a) Tabulate the differences in the characteristics of states of matter.\n(b) Comment upon the following: rigidity, compressibility, fluidity, filling a gas container, shape, kinetic energy and density.",
        "canonical_answer": "(a) Differences:\n- Solid: Definite shape, fixed volume, negligible compressibility, high rigidity, low kinetic energy.\n- Liquid: Indefinite shape (takes container shape), fixed volume, low compressibility, fluid, intermediate kinetic energy.\n- Gas: Indefinite shape, indefinite volume, high compressibility, highly fluid, maximum kinetic energy.\n(b) Definitions:\n- Rigidity: Property to maintain shape when external force is applied (highest in solids).\n- Compressibility: Property to decrease volume under pressure (highest in gases).\n- Fluidity: Tendency to flow and change shape (liquids and gases).\n- Filling a gas container: Gases move in all directions and exert pressure to fill container completely.\n- Shape: Solids have definite shape; liquids and gases take container shape.\n- Kinetic energy: Gases have highest KE, liquids intermediate, solids lowest.\n- Density: Mass per unit volume; generally solid > liquid > gas."
    },
    {
        "question_id": "q_p6_3",
        "concept_id": "MATT_06",
        "page": 6,
        "section": "Section 1.3 In-Text Questions",
        "question_number": "3",
        "question_text": "Give reasons:\n(a) A gas fills completely the vessel in which it is kept.\n(b) A gas exerts pressure on the walls of the container.\n(c) A wooden table should be called a solid.\n(d) We can easily move our hand in air but to do the same through a solid block of wood we need a karate expert.",
        "canonical_answer": "(a) Particles of gas possess high kinetic energy and negligible forces of attraction, enabling them to move in all directions and occupy all available volume.\n(b) Fast-moving gas particles continuously collide with each other and strike the container walls; the force exerted per unit area of the wall produces pressure.\n(c) A wooden table has a fixed shape, distinct boundaries, fixed volume, high rigidity, and cannot be compressed, which are the defining characteristics of a solid.\n(d) In air, particles are far apart with negligible attraction, so negligible force is needed to push them aside. In wood, particles are tightly bound by very strong forces in a rigid lattice, requiring immense force to break."
    },
    {
        "question_id": "q_p6_4",
        "concept_id": "MATT_06",
        "page": 6,
        "section": "Section 1.3 In-Text Questions",
        "question_number": "4",
        "question_text": "Liquids generally have lower density as compared to solids. But you must have observed that ice floats on water. Find out why.",
        "canonical_answer": "Ice has a cage-like three-dimensional crystalline structure held by hydrogen bonds. This open structure encloses significant empty spaces between molecules. Consequently, for the same mass, ice occupies a larger volume than liquid water. Since density = mass / volume, the density of ice is lower than the density of liquid water, causing ice to float."
    },

    # Page 9 Questions
    {
        "question_id": "q_p9_1",
        "concept_id": "MATT_07",
        "page": 9,
        "section": "Section 1.4 In-Text Questions",
        "question_number": "1",
        "question_text": "Convert the following temperature to celsius scale:\na. 300 K\nb. 573 K",
        "canonical_answer": "Temperature in Celsius = Temperature in Kelvin - 273.15\na. 300 K - 273 = 27°C\nb. 573 K - 273 = 300°C"
    },
    {
        "question_id": "q_p9_2",
        "concept_id": "MATT_07",
        "page": 9,
        "section": "Section 1.4 In-Text Questions",
        "question_number": "2",
        "question_text": "What is the physical state of water at:\na. 250°C\nb. 100°C?",
        "canonical_answer": "a. At 250°C (well above normal boiling point of 100°C), water exists entirely in the gaseous (vapour/steam) state.\nb. At 100°C (the boiling point of water), liquid water and water vapour (steam) coexist in equilibrium because heat is being absorbed as latent heat of vaporisation."
    },
    {
        "question_id": "q_p9_3",
        "concept_id": "MATT_07",
        "page": 9,
        "section": "Section 1.4 In-Text Questions",
        "question_number": "3",
        "question_text": "For any substance, why does the temperature remain constant during the change of state?",
        "canonical_answer": "During a change of state, heat energy supplied to the substance is consumed as 'latent heat' (hidden heat). Instead of increasing the kinetic energy of particles (which would raise thermometer temperature), this heat is used to overcome and break the intermolecular attractive forces holding particles in their current phase. Once the phase change is 100% complete, further heating resumes increasing kinetic energy and temperature."
    },
    {
        "question_id": "q_p9_4",
        "concept_id": "MATT_08",
        "page": 9,
        "section": "Section 1.4 In-Text Questions",
        "question_number": "4",
        "question_text": "Suggest a method to liquefy atmospheric gases.",
        "canonical_answer": "Atmospheric gases can be liquefied by applying high pressure and lowering the temperature. Increasing pressure compresses the gas particles closer together into proximity where attractive forces can engage, while decreasing temperature extracts kinetic energy, slowing down particles so they coalesce into a liquid."
    },

    # Page 10 Questions
    {
        "question_id": "q_p10_1",
        "concept_id": "MATT_09",
        "page": 10,
        "section": "Section 1.5 In-Text Questions",
        "question_number": "1",
        "question_text": "Why does a desert cooler cool better on a hot dry day?",
        "canonical_answer": "A desert cooler operates on evaporative cooling. On a hot dry day, two factors work together:\n1. High temperature provides abundant thermal energy, speeding up evaporation.\n2. Low humidity (dry air) allows air to absorb large amounts of water vapour rapidly.\nThis rapid evaporation absorbs large amounts of latent heat from the surroundings, producing superior cooling."
    },
    {
        "question_id": "q_p10_2",
        "concept_id": "MATT_09",
        "page": 10,
        "section": "Section 1.5 In-Text Questions",
        "question_number": "2",
        "question_text": "How does the water kept in an earthen pot (matka) become cool during summer?",
        "canonical_answer": "An earthen pot (matka) has millions of tiny microscopic pores on its surface. Water constantly seeps through these pores to the outer surface of the pot, where it evaporates into the dry summer air. The heat required for evaporation is absorbed directly from the remaining water and the clay pot itself, keeping the water inside pleasantly cool."
    },
    {
        "question_id": "q_p10_3",
        "concept_id": "MATT_09",
        "page": 10,
        "section": "Section 1.5 In-Text Questions",
        "question_number": "3",
        "question_text": "Why does our palm feel cold when we put some acetone or petrol or perfume on it?",
        "canonical_answer": "Acetone, petrol, and perfume are volatile liquids with very low boiling points. When placed on your palm, their particles absorb thermal energy directly from your skin to evaporate into vapour. The loss of heat energy from your skin lowers its surface temperature, making your palm feel distinctly cold."
    },
    {
        "question_id": "q_p10_4",
        "concept_id": "MATT_09",
        "page": 10,
        "section": "Section 1.5 In-Text Questions",
        "question_number": "4",
        "question_text": "Why are we able to sip hot tea or milk faster from a saucer rather than a cup?",
        "canonical_answer": "A saucer has a much larger surface area than a narrow cup. Since evaporation is a surface phenomenon, the rate of evaporation is directly proportional to surface area. The larger exposed area on the saucer allows rapid evaporation and heat dissipation, cooling the liquid much faster."
    },
    {
        "question_id": "q_p10_5",
        "concept_id": "MATT_09",
        "page": 10,
        "section": "Section 1.5 In-Text Questions",
        "question_number": "5",
        "question_text": "What type of clothes should we wear in summer?",
        "canonical_answer": "We should wear light-colored cotton clothes in summer. During summer, our body perspires more to regulate temperature. Cotton is an excellent absorber of water; it absorbs sweat from the skin and exposes it to the atmosphere, facilitating rapid evaporative cooling. Light colors also reflect radiant heat from the sun."
    },

    # Chapter-End Exercises (Pages 12-13)
    {
        "question_id": "q_ex_1",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "1",
        "question_text": "Convert the following temperatures to the celsius scale:\n(a) 293 K\n(b) 470 K",
        "canonical_answer": "Temperature in Celsius = K - 273\n(a) 293 K - 273 = 20°C\n(b) 470 K - 273 = 197°C"
    },
    {
        "question_id": "q_ex_2",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "2",
        "question_text": "Convert the following temperatures to the kelvin scale:\n(a) 25°C\n(b) 373°C",
        "canonical_answer": "Temperature in Kelvin = °C + 273\n(a) 25°C + 273 = 298 K\n(b) 373°C + 273 = 646 K"
    },
    {
        "question_id": "q_ex_3",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "3",
        "question_text": "Give reason for the following observations:\n(a) Naphthalene balls disappear with time without leaving any solid.\n(b) We can get the smell of perfume sitting several metres away.",
        "canonical_answer": "(a) Naphthalene balls undergo sublimation at room temperature, transforming directly from solid to gaseous state without passing through the liquid phase. Hence they completely vaporize without leaving solid residue.\n(b) Perfume is a volatile liquid whose energetic particles rapidly vaporize and diffuse into the surrounding air particles. Because gaseous particles move at high speed, the fragrance diffuses across several metres."
    },
    {
        "question_id": "q_ex_4",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "4",
        "question_text": "Arrange the following substances in increasing order of forces of attraction between the particles— water, sugar, oxygen.",
        "canonical_answer": "Increasing order of force of attraction:\nOxygen (gas) < Water (liquid) < Sugar (solid).\n- In gases (oxygen), particles have weakest attraction.\n- In liquids (water), intermediate attraction.\n- In crystalline solids (sugar), strong intermolecular forces hold particles rigidly."
    },
    {
        "question_id": "q_ex_5",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "5",
        "question_text": "What is the physical state of water at:\n(a) 25°C\n(b) 0°C\n(c) 100°C?",
        "canonical_answer": "(a) At 25°C: Water is in liquid state.\n(b) At 0°C: Water can exist in both solid (ice) and liquid states in equilibrium (freezing/melting point).\n(c) At 100°C: Water can exist in both liquid and gaseous (steam) states in equilibrium (boiling point)."
    },
    {
        "question_id": "q_ex_6",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "6",
        "question_text": "Give two reasons to justify:\n(a) water at room temperature is a liquid.\n(b) an iron almirah is a solid at room temperature.",
        "canonical_answer": "(a) Water at room temperature is a liquid because:\n  1. It has a fixed volume but takes the shape of the container (fluidity).\n  2. Its particles can slide past each other with moderate intermolecular attraction.\n(b) An iron almirah is a solid at room temperature because:\n  1. It has a definite shape and distinct rigid boundaries that do not change.\n  2. It has negligible compressibility and high density due to tightly packed particles."
    },
    {
        "question_id": "q_ex_7",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "7",
        "question_text": "Why is ice at 273 K more effective in cooling than water at the same temperature?",
        "canonical_answer": "Ice at 273 K (0°C) absorbs an extra 3.34 × 10^5 J/kg of heat energy from the substance it cools as latent heat of fusion in order to melt into water. In contrast, water at 273 K already possesses this latent heat and can only absorb sensible heat, making ice significantly more effective at cooling."
    },
    {
        "question_id": "q_ex_8",
        "concept_id": "MATT_10",
        "page": 12,
        "section": "Exercises",
        "question_number": "8",
        "question_text": "What produces more severe burns, boiling water or steam?",
        "canonical_answer": "Steam at 100°C produces significantly more severe burns than boiling water at 100°C. Steam contains extra latent heat of vaporisation (22.6 × 10^5 J/kg) absorbed during vaporization. When steam contacts the skin, it releases this substantial latent heat upon condensing into liquid before cooling further, delivering far more thermal energy."
    },
    {
        "question_id": "q_ex_9",
        "concept_id": "MATT_10",
        "page": 13,
        "section": "Exercises",
        "question_number": "9",
        "question_text": "Name A, B, C, D, E and F in the following diagram showing change in its state:\nSolid -> Liquid (A)\nLiquid -> Gas (B)\nGas -> Liquid (C)\nLiquid -> Solid (D)\nSolid -> Gas (E)\nGas -> Solid (F)",
        "canonical_answer": "- A: Melting (or Fusion)\n- B: Vaporisation (or Boiling)\n- C: Condensation\n- D: Solidification (or Freezing)\n- E: Sublimation\n- F: Deposition (or Sublimation)"
    }
]


def compile_curriculum_database():
    """Populates onebuk.db with authoritative curriculum tables, dynamic nodes, and book chunks."""
    from backend.core.curriculum_service import curriculum_service
    curriculum_service._ensure_tables()
    print("Populating SQLite curriculum tables in onebuk.db...")
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Update book_sources row 39
    cur.execute("""
        UPDATE book_sources 
        SET title = 'Class 9 Science: Matter in Our Surroundings',
            subject = 'Science',
            total_pages = 13,
            total_chunks = 14,
            total_concepts = 10,
            status = 'complete',
            error_message = NULL
        WHERE id = 39 OR filename LIKE '%class 9 science%'
    """)

    # 2. Insert into curriculum_concepts
    cur.execute("DELETE FROM curriculum_concepts WHERE book_id IN ('39', 'matter')")
    for c in CONCEPTS:
        cur.execute("""
            INSERT OR REPLACE INTO curriculum_concepts (
                concept_id, book_id, sequence_order, title, chapter_title,
                section_number, start_page, end_page, prerequisite_id,
                learning_objectives, textbook_definition, core_explanation,
                everyday_examples, activity_ids, question_ids
            ) VALUES (?, '39', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            c["concept_id"], c["sequence_order"], c["title"], c["chapter_title"],
            c["section_number"], c["start_page"], c["end_page"], c["prerequisite_id"],
            json.dumps(c["learning_objectives"]), c["textbook_definition"], c["core_explanation"],
            json.dumps(c["everyday_examples"]), json.dumps(c["activity_ids"]), json.dumps(c["question_ids"])
        ))

    # 3. Insert into curriculum_activities
    cur.execute("DELETE FROM curriculum_activities WHERE book_id IN ('39', 'matter')")
    for a in ACTIVITIES:
        cur.execute("""
            INSERT OR REPLACE INTO curriculum_activities (
                activity_id, book_id, activity_number, title, concept_id, page,
                purpose, materials, steps, observations, scientific_explanation,
                conclusion, understanding_check
            ) VALUES (?, '39', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            a["activity_id"], a["activity_number"], a["title"], a["concept_id"], a["page"],
            a["purpose"], json.dumps(a["materials"]), json.dumps(a["steps"]), a["observations"],
            a["scientific_explanation"], a["conclusion"], a["understanding_check"]
        ))

    # 4. Insert into curriculum_questions
    cur.execute("DELETE FROM curriculum_questions WHERE book_id IN ('39', 'matter')")
    for q in QUESTIONS:
        cur.execute("""
            INSERT OR REPLACE INTO curriculum_questions (
                question_id, book_id, concept_id, page, section, question_number,
                question_text, canonical_answer
            ) VALUES (?, '39', ?, ?, ?, ?, ?, ?)
        """, (
            q["question_id"], q["concept_id"], q["page"], q["section"], q["question_number"],
            q["question_text"], q["canonical_answer"]
        ))

    # 5. Populate dynamic_nodes with all 10 concepts for book_id 39
    cur.execute("DELETE FROM dynamic_nodes WHERE book_id = 39 OR LOWER(topic) = 'matter'")
    for c in CONCEPTS:
        cur.execute("""
            INSERT INTO dynamic_nodes (
                book_id, concept_id, label, topic, subtopic, definition,
                key_formula, difficulty, estimated_minutes, page_number
            ) VALUES (39, ?, ?, 'matter', ?, ?, '', 2, 20, ?)
        """, (
            c["concept_id"], c["title"], c["chapter_title"],
            c["textbook_definition"], c["start_page"]
        ))

    # 6. Populate book_chunks with semantically coherent, section-aware chunks
    cur.execute("DELETE FROM book_chunks WHERE book_id = 39")
    chunk_idx = 1
    for c in CONCEPTS:
        # Concept core definition chunk
        chunk_text = (
            f"## Section {c['section_number']}: {c['title']}\n"
            f"{c['textbook_definition']}\n\n"
            f"{c['core_explanation']}\n\n"
            f"Examples: " + "; ".join(c["everyday_examples"])
        )
        cur.execute("""
            INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
            VALUES (39, ?, ?, ?)
        """, (chunk_idx, chunk_text, c["start_page"]))
        chunk_idx += 1

    # Activity chunks
    for a in ACTIVITIES:
        steps_s = " ".join(a["steps"])
        chunk_text = (
            f"## Activity {a['activity_number']}: {a['title']} (Page {a['page']})\n"
            f"Purpose: {a['purpose']}\n"
            f"Materials: {', '.join(a['materials'])}\n"
            f"Steps: {steps_s}\n"
            f"Observations: {a['observations']}\n"
            f"Scientific Explanation: {a['scientific_explanation']}\n"
            f"Conclusion: {a['conclusion']}"
        )
        cur.execute("""
            INSERT INTO book_chunks (book_id, chunk_index, content, page_number)
            VALUES (39, ?, ?, ?)
        """, (chunk_idx, chunk_text, a["page"]))
        chunk_idx += 1

    conn.commit()
    conn.close()
    print("Database population completed successfully!")


def build_science_matter_knowledge_pack():
    """Compiles science_matter.pkg and matter.pkg with KnowledgePackCompiler."""
    print("Compiling science_matter.pkg...")
    pkg_path = PKG_DIR / "science_matter.pkg"
    if pkg_path.exists():
        pkg_path.unlink()

    # Build sections with content blocks
    sections = []
    for c in CONCEPTS:
        blocks = []
        # Theory Block
        blocks.append(ConceptBlockNode(
            block_id=f"blk_theory_{c['concept_id'].lower()}",
            block_type=BlockType.THEORY,
            concept_id=c["concept_id"],
            title=c["title"],
            content=f"{c['textbook_definition']}\n\n{c['core_explanation']}",
            page_range=(c["start_page"], c["end_page"]),
            provenance=ProvenanceRecord(
                source_document_hash="sha256_ncert_class9_science_ch1",
                source_filename="class 9 science-11-23.pdf",
                page_number=c["start_page"],
                block_id=f"blk_theory_{c['concept_id'].lower()}"
            )
        ))

        # Activities associated with this concept
        for a_id in c["activity_ids"]:
            act = next((a for a in ACTIVITIES if a["activity_id"] == a_id), None)
            if act:
                blocks.append(ConceptBlockNode(
                    block_id=f"blk_{c['concept_id'].lower()}_{act['activity_id']}",
                    block_type=BlockType.ACTIVITY,
                    concept_id=c["concept_id"],
                    title=f"Activity {act['activity_number']}: {act['title']}",
                    content=(
                        f"Purpose: {act['purpose']}\n"
                        f"Materials: {', '.join(act['materials'])}\n"
                        f"Steps: {' '.join(act['steps'])}\n"
                        f"Observations: {act['observations']}\n"
                        f"Scientific Explanation: {act['scientific_explanation']}\n"
                        f"Conclusion: {act['conclusion']}"
                    ),
                    page_range=(act["page"], act["page"]),
                    provenance=ProvenanceRecord(
                        source_document_hash="sha256_ncert_class9_science_ch1",
                        source_filename="class 9 science-11-23.pdf",
                        page_number=act["page"],
                        block_id=f"blk_{c['concept_id'].lower()}_{act['activity_id']}"
                    )
                ))

        # Questions associated with this concept
        for q_id in c["question_ids"]:
            q_item = next((q for q in QUESTIONS if q["question_id"] == q_id), None)
            if q_item:
                blocks.append(ConceptBlockNode(
                    block_id=f"blk_{c['concept_id'].lower()}_{q_item['question_id']}",
                    block_type=BlockType.EXERCISE_QUESTIONS,
                    concept_id=c["concept_id"],
                    title=f"Question {q_item['question_number']} ({q_item['section']})",
                    content=f"Question: {q_item['question_text']}\n\nAnswer: {q_item['canonical_answer']}",
                    page_range=(q_item["page"], q_item["page"]),
                    provenance=ProvenanceRecord(
                        source_document_hash="sha256_ncert_class9_science_ch1",
                        source_filename="class 9 science-11-23.pdf",
                        page_number=q_item["page"],
                        block_id=f"blk_{c['concept_id'].lower()}_{q_item['question_id']}"
                    )
                ))

        sections.append(SectionNode(
            section_id=f"sec_{c['concept_id'].lower()}",
            section_number=c["section_number"],
            title=c["title"],
            start_page=c["start_page"],
            end_page=c["end_page"],
            content_blocks=blocks
        ))

    doc = DocumentTree(
        document_id="doc_ncert_science_class9_matter",
        title="Class 9 Science: Matter in Our Surroundings",
        subject="Science",
        grade="Class 9",
        author="NCERT Curriculum Directorate",
        source_hash="sha256_ncert_class9_science_ch1",
        source_filename="class 9 science-11-23.pdf",
        page_count=13,
        chapters=[
            ChapterNode(
                chapter_id="ch_matter_01",
                chapter_number=1,
                title="Matter in Our Surroundings",
                summary="Comprehensive study of physical nature of matter, states of matter, latent heat, and evaporation.",
                start_page=1,
                end_page=13,
                sections=sections
            )
        ]
    )

    KnowledgePackCompiler.compile(doc, pkg_path)
    print(f"Compiled: {pkg_path} ({pkg_path.stat().st_size} bytes)")

    # Also copy to matter.pkg for alternative candidate resolution
    matter_pkg = PKG_DIR / "matter.pkg"
    shutil.copy(pkg_path, matter_pkg)
    print(f"Copied to: {matter_pkg} ({matter_pkg.stat().st_size} bytes)")


if __name__ == "__main__":
    compile_curriculum_database()
    build_science_matter_knowledge_pack()
    print("\nCurriculum compilation complete!")
