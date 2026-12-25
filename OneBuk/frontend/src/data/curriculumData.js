// OneBuk Centralized Curricular Books and Physics Metadata
// Authoritative definitions for Class 10 Textbook Library & Chapter World

export const CURRICULUM_BOOKS = [
  {
    id: 'science',
    title: 'NCERT Science: Class 10',
    subject: 'Science',
    grade: 'Class 10 CBSE / NCERT',
    chapterNum: '16 Chapters',
    icon: '🔬',
    coverColor: 'linear-gradient(135deg, #1e3a8a 0%, #0284c7 100%)',
    description: 'Foundational physics, chemistry, and biology: chemical reactions, life processes, light, electricity, and magnetic effects.',
    totalChapters: 13,
    topics: [
      { id: 'ncert_science_ch01_chemical_reactions', num: 1, title: 'Chemical Reactions & Equations', defaultConcept: 'CHEM_01', desc: 'Chemical equations, combination, decomposition, displacement, and redox reactions.' },
      { id: 'ncert_science_ch02_acids_bases', num: 2, title: 'Acids, Bases and Salts', defaultConcept: 'CHEM_02', desc: 'pH scale, neutralization, chemical properties of acids, bases, and commercial salts.' },
      { id: 'ncert_science_ch03_metals', num: 3, title: 'Metals and Non-metals', defaultConcept: 'CHEM_03', desc: 'Physical and chemical properties of metals, reactivity series, and metallurgy extraction.' },
      { id: 'ncert_science_ch04_carbon', num: 4, title: 'Carbon and its Compounds', defaultConcept: 'CHEM_04', desc: 'Covalent bonding, versatile nature of carbon, homologous series, and functional groups.' },
      { id: 'ncert_science_ch05_life_processes', num: 5, title: 'Life Processes', defaultConcept: 'BIO_01', desc: 'Nutrition, respiration, circulation, and excretion in autotrophic and heterotrophic organisms.' },
      { id: 'ncert_science_ch06_control_coordination', num: 6, title: 'Control and Coordination', defaultConcept: 'BIO_02', desc: 'Nervous system, reflex arcs, human brain, and phytohormones in plants.' },
      { id: 'ncert_science_ch07_reproduction', num: 7, title: 'How do Organisms Reproduce?', defaultConcept: 'BIO_03', desc: 'Asexual fission and budding, sexual reproduction in flowering plants and humans.' },
      { id: 'ncert_science_ch08_heredity', num: 8, title: 'Heredity & Evolution', defaultConcept: 'BIO_04', desc: 'Mendelian genetics, inheritance laws, sex determination, and trait variation.' },
      { id: 'ncert_physics_class10_optics', num: 9, title: 'Light: Reflection & Refraction', defaultConcept: 'OPT_01', desc: 'Laws of reflection, spherical mirrors, Snell\'s law, refraction, and thin lens formulas.' },
      { id: 'ncert_science_ch10_human_eye', num: 10, title: 'The Human Eye & Colourful World', defaultConcept: 'OPT_05', desc: 'Optical power, accommodation, myopia, hypermetropia, prism dispersion, and rainbow formation.' },
      { id: 'ncert_physics_class10_electricity', num: 11, title: 'Electricity & Circuits', defaultConcept: 'EC_05', desc: 'Electric current, potential difference, Ohm\'s law, series/parallel circuits, and Joule heating.' },
      { id: 'ncert_physics_class10_magnetism', num: 12, title: 'Magnetic Effects of Electric Current', defaultConcept: 'MAG_01', desc: 'Magnetic field loops, Oersted effect, solenoids, Fleming\'s rules, and electromagnetic induction.' },
      { id: 'ncert_science_ch13_environment', num: 13, title: 'Our Environment', defaultConcept: 'ENV_01', desc: 'Ecosystem food chains, trophic energy levels, ozone layer depletion, and waste disposal.' }
    ]
  },
  {
    id: 'mathematics',
    title: 'NCERT Mathematics: Class 10',
    subject: 'Mathematics',
    grade: 'Class 10 CBSE / NCERT',
    chapterNum: '14 Chapters',
    icon: '📐',
    coverColor: 'linear-gradient(135deg, #065f46 0%, #059669 100%)',
    description: 'Algebra, coordinate geometry, trigonometry, circles, surface areas, statistics, and probability.',
    totalChapters: 14,
    topics: [
      { id: 'math_ch01_real_numbers', num: 1, title: 'Real Numbers', defaultConcept: 'MATH_01', desc: 'Fundamental Theorem of Arithmetic, irrationality proofs, and prime factorization.' },
      { id: 'math_ch02_polynomials', num: 2, title: 'Polynomials', defaultConcept: 'MATH_02', desc: 'Geometric meaning of zeroes, relationship between zeroes and coefficients of quadratic forms.' },
      { id: 'math_ch03_linear_equations', num: 3, title: 'Pair of Linear Equations in Two Variables', defaultConcept: 'MATH_03', desc: 'Graphical consistency, substitution, and elimination algebraic methods.' },
      { id: 'math_ch04_quadratic_equations', num: 4, title: 'Quadratic Equations', defaultConcept: 'MATH_04', desc: 'Factorization, quadratic formula, and discriminant nature of roots.' },
      { id: 'math_ch05_arithmetic_progressions', num: 5, title: 'Arithmetic Progressions', defaultConcept: 'MATH_05', desc: 'General nth term formula an = a + (n-1)d, and sum of first n terms.' },
      { id: 'math_ch06_triangles', num: 6, title: 'Triangles & Similarity', defaultConcept: 'MATH_06', desc: 'Basic Proportionality Theorem (Thales), AAA, SAS, SSS similarity criteria.' },
      { id: 'math_ch07_coordinate_geometry', num: 7, title: 'Coordinate Geometry', defaultConcept: 'MATH_07', desc: 'Distance formula, section formula for internal division, and midpoints.' },
      { id: 'math_ch08_trigonometry', num: 8, title: 'Introduction to Trigonometry', defaultConcept: 'MATH_08', desc: 'Trigonometric ratios of acute angles, standard angles (30°, 45°, 60°), and Pythagorean identities.' },
      { id: 'math_ch09_some_applications_trig', num: 9, title: 'Some Applications of Trigonometry', defaultConcept: 'MATH_09', desc: 'Heights and distances, angles of elevation, and angles of depression.' },
      { id: 'math_ch10_circles', num: 10, title: 'Circles & Tangents', defaultConcept: 'MATH_10', desc: 'Tangent perpendicular to radius at point of contact, equal lengths of external tangents.' },
      { id: 'math_ch11_areas_related_circles', num: 11, title: 'Areas Related to Circles', defaultConcept: 'MATH_11', desc: 'Area of sector and segment of a circle, arc length calculations.' },
      { id: 'math_ch12_surface_areas_volumes', num: 12, title: 'Surface Areas and Volumes', defaultConcept: 'MATH_12', desc: 'Combinations of solids: cubes, cuboids, spheres, hemispheres, and cylinders.' },
      { id: 'math_ch13_statistics', num: 13, title: 'Statistics', defaultConcept: 'MATH_13', desc: 'Mean of grouped data (assumed mean), median formula, and modal class calculations.' },
      { id: 'math_ch14_probability', num: 14, title: 'Probability', defaultConcept: 'MATH_14', desc: 'Classical theoretical probability: P(E) = number of favorable outcomes / total outcomes.' }
    ]
  },
  {
    id: 'social_science',
    title: 'NCERT Social Science: Class 10',
    subject: 'Social Science',
    grade: 'Class 10 CBSE / NCERT',
    chapterNum: 'History & Civics',
    icon: '🏛️',
    coverColor: 'linear-gradient(135deg, #7c2d12 0%, #ea580c 100%)',
    description: 'Rise of nationalism in Europe and India, democratic politics, federal power-sharing, and resource economics.',
    totalChapters: 8,
    topics: [
      { id: 'sst_ch01_nationalism_europe', num: 1, title: 'The Rise of Nationalism in Europe', defaultConcept: 'SST_01', desc: 'French Revolution ideas, Napoleon\'s Civil Code, Greek War of Independence, and German unification.' },
      { id: 'sst_ch02_nationalism_india', num: 2, title: 'Nationalism in India', defaultConcept: 'SST_02', desc: 'Non-Cooperation movement, Rowlatt Act, Jallianwala Bagh, Salt March, and Civil Disobedience.' },
      { id: 'sst_ch03_making_global_world', num: 3, title: 'The Making of a Global World', defaultConcept: 'SST_03', desc: 'Silk routes, pre-modern global exchange, Great Depression of 1929, and Bretton Woods system.' },
      { id: 'sst_ch04_power_sharing', num: 4, title: 'Power Sharing in Democracy', defaultConcept: 'SST_04', desc: 'Ethnic composition in Belgium and Sri Lanka, horizontal vs vertical power separation.' },
      { id: 'sst_ch05_federalism', num: 5, title: 'Federalism in India', defaultConcept: 'SST_05', desc: 'Union, State, and Concurrent lists, linguistic states reorganization, and decentralization.' },
      { id: 'sst_ch06_resources_development', num: 6, title: 'Resources and Development', defaultConcept: 'SST_06', desc: 'Classification of natural resources, sustainable development, soil types, and conservation.' },
      { id: 'sst_ch07_agriculture', num: 7, title: 'Agriculture & Cropping Patterns', defaultConcept: 'SST_07', desc: 'Rabi, Kharif, Zaid farming seasons, rice, wheat, commercial crops, and green revolution.' },
      { id: 'sst_ch08_money_credit', num: 8, title: 'Money and Credit', defaultConcept: 'SST_08', desc: 'Barter double coincidence of wants, modern currency, formal vs informal sector credit.' }
    ]
  },
  {
    id: 'english',
    title: 'NCERT English: First Flight',
    subject: 'English',
    grade: 'Class 10 CBSE / NCERT',
    chapterNum: 'Prose & Poetry',
    icon: '📖',
    coverColor: 'linear-gradient(135deg, #701a75 0%, #a855f7 100%)',
    description: 'Literature, thematic analysis, character motivation, vocabulary building, and Socratic reflection.',
    totalChapters: 6,
    topics: [
      { id: 'eng_ch01_letter_to_god', num: 1, title: 'A Letter to God (Lencho)', defaultConcept: 'ENG_01', desc: 'Faith versus human kindness, irony in post office employees\' charity, character analysis.' },
      { id: 'eng_ch02_nelson_mandela', num: 2, title: 'Nelson Mandela: Long Walk to Freedom', defaultConcept: 'ENG_02', desc: 'Inauguration speech, twin obligations of man, the true meaning of courage and liberation.' },
      { id: 'eng_ch03_two_stories_flying', num: 3, title: 'Two Stories about Flying', defaultConcept: 'ENG_03', desc: 'His First Flight (young seagull overcoming fear) and The Black Aeroplane mystery.' },
      { id: 'eng_ch04_diary_anne_frank', num: 4, title: 'From the Diary of Anne Frank', defaultConcept: 'ENG_04', desc: 'Adolescent introspection, Kitty the diary, Mr. Keesing and essays on chatterboxes.' },
      { id: 'eng_ch05_hundred_dresses', num: 5, title: 'The Hundred Dresses', defaultConcept: 'ENG_05', desc: 'Wanda Petronski, social prejudice, Maddie\'s moral dilemma, and artistic triumph.' },
      { id: 'eng_ch06_glimpses_of_india', num: 6, title: 'Glimpses of India', defaultConcept: 'ENG_06', desc: 'A Baker from Goa, Coorg coffee estates, and Tea from Assam historical lore.' }
    ]
  },
  {
    id: 'science_matter',
    title: 'NCERT Science: Matter in Our Surroundings',
    subject: 'Science',
    grade: 'Class 9 CBSE / NCERT',
    chapterNum: 'Chapter 1: Matter in Our Surroundings',
    icon: '🧊',
    coverColor: 'linear-gradient(135deg, #0284c7 0%, #06b6d4 100%)',
    description: 'Particulate nature of matter, states of matter (solid, liquid, gas), kinetic theory, phase transitions, latent heat, and evaporation.',
    totalChapters: 10,
    topics: [
      { id: 'MATT_01', num: 1, title: 'Physical Nature of Matter', defaultConcept: 'MATT_01', desc: 'Particulate nature of matter, particulate scale, and spaces between particles.' },
      { id: 'MATT_02', num: 2, title: 'Kinetics & Thermal Motion', defaultConcept: 'MATT_02', desc: 'Continuous particle motion, kinetic energy dependency on temperature, and diffusion.' },
      { id: 'MATT_03', num: 3, title: 'Intermolecular Attraction', defaultConcept: 'MATT_03', desc: 'Cohesive forces holding particles together across solid, liquid, and gas phases.' },
      { id: 'MATT_04', num: 4, title: 'The Solid State', defaultConcept: 'MATT_04', desc: 'Definite shape, distinct boundaries, fixed volume, rigidity, and low compressibility.' },
      { id: 'MATT_05', num: 5, title: 'The Liquid State', defaultConcept: 'MATT_05', desc: 'Fluidity, no fixed shape, fixed volume, and diffusion of substances into liquids.' },
      { id: 'MATT_06', num: 6, title: 'The Gaseous State', defaultConcept: 'MATT_06', desc: 'High compressibility, rapid random movement, pressure exertion, and gas expansion.' },
      { id: 'MATT_07', num: 7, title: 'Temperature & Phase Transitions', defaultConcept: 'MATT_07', desc: 'Melting point, latent heat of fusion, boiling point, latent heat of vaporization, sublimation.' },
      { id: 'MATT_08', num: 8, title: 'Pressure & Liquefaction', defaultConcept: 'MATT_08', desc: 'Compressing and cooling gases to liquefy, solid carbon dioxide (dry ice).' },
      { id: 'MATT_09', num: 9, title: 'Evaporation Dynamics', defaultConcept: 'MATT_09', desc: 'Surface phenomenon, rate factors: surface area, temperature, humidity, wind velocity.' },
      { id: 'MATT_10', num: 10, title: 'Evaporative Cooling', defaultConcept: 'MATT_10', desc: 'Latent heat absorption from surroundings, practical mechanisms, and atmospheric moisture.' }
    ]
  }
];

// Preserved Legacy Physics Metadata for Interactive Lesson Environment
export const LESSON_PHYSICS_META = {
  EC_01: {
    formula: 'Q = n · e  |  F = k · q₁q₂ / r²',
    conceptPrinciple: 'Quantization & conservation of electric charge: charges cannot be created or destroyed, only transferred across bodies.',
    companionHint: 'Charges come in discrete elementary packets of e = 1.6 × 10⁻¹⁹ C. Like charges repel, opposite charges attract!'
  },
  EC_02: {
    formula: 'I = Q / t  (1 A = 1 C / s)',
    conceptPrinciple: 'Electric current is the net rate of electric charge flow through any cross-section of a conductor over time.',
    companionHint: 'Think of current like water flow rate! 1 Ampere means 1 Coulomb of charge passes a point each second.'
  },
  EC_03: {
    formula: 'V = W / Q  (1 V = 1 J / C)',
    conceptPrinciple: 'Electric potential difference between two points is the work done in moving a unit positive charge from one point to the other.',
    companionHint: 'Potential difference is the electric push! Without a voltage difference, charges have no reason to flow.'
  },
  EC_04: {
    formula: 'R = ρ · L / A',
    conceptPrinciple: 'Resistance is the intrinsic opposition to charge flow, directly proportional to conductor length and inversely to cross-sectional area.',
    companionHint: 'Longer wire = more obstacle collisions. Thicker wire = wider highway for electrons to pass through!'
  },
  EC_05: {
    formula: 'V = I · R  |  I = V / R',
    conceptPrinciple: 'Ohm\'s Law: Current through a conductor between two points is directly proportional to the potential difference across the two points.',
    companionHint: 'The bedrock of electronics: double the voltage and current doubles; double resistance and current is cut in half!'
  },
  EC_06: {
    formula: 'R_eq = R₁ + R₂ + ... + R_n',
    conceptPrinciple: 'In a series combination, the same current flows through all resistors, while total voltage is the sum of individual voltage drops.',
    companionHint: 'Single loop journey! Every electron must pass through every resistor in line, so total resistance adds up directly.'
  },
  EC_07: {
    formula: '1 / R_eq = 1 / R₁ + 1 / R₂',
    conceptPrinciple: 'In a parallel combination, the same potential difference exists across each branch, and total current is the sum of branch currents.',
    companionHint: 'Adding parallel branches creates alternative escape paths! Equivalent resistance is always smaller than the smallest branch.'
  },
  EC_08: {
    formula: 'P = V · I = I²R = V² / R',
    conceptPrinciple: 'Electric power is the rate at which electrical energy is dissipated or transformed into other forms of energy (Watts).',
    companionHint: 'Power is how quickly work gets done! 1 Watt = 1 Joule per second. A 100W bulb consumes energy faster than a 60W bulb.'
  },
  EC_09: {
    formula: 'H = I² · R · t  (Joules)',
    conceptPrinciple: 'Joule\'s Law of Heating: Heat produced in a resistor is directly proportional to square of current, resistance, and time.',
    companionHint: 'Thermal friction! Colliding electrons transfer kinetic energy to lattice ions, heating toaster coils and lightbulb filaments.'
  },
  EC_10: {
    formula: 'I_max = P / V  |  Earthing',
    conceptPrinciple: 'Domestic circuits utilize parallel loops with fuses and ground wires to protect appliances and prevent dangerous electrical fires.',
    companionHint: 'Safety shields! A thin fuse wire melts safely to break an overloaded circuit before wires can catch fire.'
  },
  MAG_01: {
    formula: 'B = μ₀·I / (2πr)  |  Loop Rule',
    conceptPrinciple: 'Magnetic field lines form continuous closed loops emerging from the North pole and entering the South pole outside a magnet.',
    companionHint: 'Field lines never cross! A magnetic compass needle always aligns tangentially with the local field direction.'
  },
  MAG_02: {
    formula: 'Right-Hand Thumb Rule',
    conceptPrinciple: 'Curl fingers around the conductor in the direction of field loops; thumb points in conventional current direction.',
    companionHint: 'Oersted discovered electricity and magnetism are twin faces of electromagnetism!'
  },
  OPT_01: {
    formula: '∠i = ∠r  |  Plane Mirror',
    conceptPrinciple: 'Angle of incidence equals angle of reflection; incident ray, reflected ray, and normal all lie in the same geometric plane.',
    companionHint: 'Virtual images in plane mirrors are upright, laterally inverted, and the exact same size as the object.'
  },
  OPT_03: {
    formula: 'n₁ · sin(θ₁) = n₂ · sin(θ₂)',
    conceptPrinciple: 'Snell\'s Law of Refraction: Ratio of sine of angle of incidence to refraction is constant and equals relative refractive index.',
    companionHint: 'Light bends toward the normal when entering an optically denser medium because it travels slower!'
  },
  MATT_01: {
    formula: 'Matter = Mass + Volume (m & V)',
    conceptPrinciple: 'Matter is anything that occupies space and has mass; it is composed of particulate units with spaces between them.',
    companionHint: 'When sugar dissolves in water, its particles fit between the water molecules without increasing overall liquid volume!'
  },
  MATT_02: {
    formula: 'KE ∝ T  |  Rate_diffusion ∝ √T',
    conceptPrinciple: 'Particles of matter are continuously moving and possess kinetic energy that increases directly with temperature.',
    companionHint: 'The aroma of hot food diffuses through the air in seconds because thermal kinetic energy accelerates molecular velocity!'
  },
  MATT_03: {
    formula: 'F_intermolecular: Solid > Liquid > Gas',
    conceptPrinciple: 'Particles of matter attract each other with cohesive forces whose magnitude varies across physical states.',
    companionHint: 'Diving into water is easy because liquid particles yield, whereas diving into concrete is impossible due to massive cohesive lattice forces!'
  },
  MATT_04: {
    formula: 'ΔV ≈ 0  |  Rigid Lattice Geometry',
    conceptPrinciple: 'Solids possess definite shape, distinct boundaries, and fixed volume with negligible compressibility due to tightly locked particles.',
    companionHint: 'A rubber band changes shape under force and regains it when removed; excessive force breaks it, demonstrating solid tensile limits!'
  },
  MATT_05: {
    formula: 'Fluidity: Volume Fixed, Shape Dynamic',
    conceptPrinciple: 'Liquids have no fixed shape but maintain fixed volume, flowing freely to adopt the geometry of their container.',
    companionHint: 'Gases like oxygen and carbon dioxide dissolve into aquatic bodies by diffusion, allowing fish and water plants to breathe!'
  },
  MATT_06: {
    formula: 'P = F / A  |  High Compressibility',
    conceptPrinciple: 'Gases have neither fixed shape nor fixed volume; particles move at high velocities, colliding violently with container walls.',
    companionHint: 'Compressed Natural Gas (CNG) and hospital oxygen cylinders store massive volumes in compact tanks thanks to enormous intermolecular void spaces!'
  },
  MATT_07: {
    formula: 'Q = m · L_f  |  Q = m · L_v',
    conceptPrinciple: 'Latent heat is absorbed during phase changes to overcome intermolecular attraction without raising the substance\'s temperature.',
    companionHint: 'Steam at 100°C causes more severe burns than boiling water at 100°C because steam carries extra latent heat of vaporization!'
  },
  MATT_08: {
    formula: 'High Pressure + Low Temperature → Liquefaction',
    conceptPrinciple: 'Applying pressure and reducing thermal motion compresses gas particles until intermolecular forces pull them into the liquid phase.',
    companionHint: 'Solid CO₂ (dry ice) stored under high pressure converts directly into gaseous CO₂ without melting when exposed to 1 atmosphere!'
  },
  MATT_09: {
    formula: 'Rate_evap ∝ (Area · Temp · Wind) / Humidity',
    conceptPrinciple: 'Evaporation is a surface phenomenon where particles at the liquid boundary absorb thermal energy and escape as vapor below boiling point.',
    companionHint: 'Spreading clothes on a laundry line increases surface area, while gentle breeze sweeps away vapor, maximizing evaporation rate!'
  },
  MATT_10: {
    formula: 'ΔQ_lost = Cooling Effect',
    conceptPrinciple: 'Evaporating liquid particles extract latent heat of vaporization from their immediate contact surface, dropping ambient temperature.',
    companionHint: 'Earthen pots (matka) cool drinking water naturally because microscopic wall pores allow continuous evaporative cooling!'
  }
};

// Ensure backward compatibility where code might reference .lessons instead of .topics
CURRICULUM_BOOKS.forEach(book => {
  if (!book.lessons && book.topics) {
    book.lessons = book.topics;
  }
});