path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\OneBuk\frontend\src\pages\LessonEnvironmentPage.jsx'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add ParticleKineticsEngine import
old_import = "import VillageActivityPreparingCard from '../components/VillageActivityPreparingCard';"
new_import = """import ParticleKineticsEngine from '../features/simulation_lab/engines/ParticleKineticsEngine';
import VillageActivityPreparingCard from '../components/VillageActivityPreparingCard';"""

assert old_import in content, "old_import not found"
content = content.replace(old_import, new_import, 1)

# 2. Update resolvedLesson fallback
old_resolution = """  if (!resolvedLesson) {
    if (rawLessonId === 'QUAD_01' || (isTargetMath && rawLessonId.startsWith('QUAD'))) {
      resolvedLesson = { id: 'QUAD_01', num: 1, title: 'Angle Sum Property of a Quadrilateral', defaultConcept: 'QUAD_01', desc: 'The sum of all four interior angles of a quadrilateral is 360 degrees.' };
    } else if (rawLessonId === 'QUAD_02') {
      resolvedLesson = { id: 'QUAD_02', num: 2, title: 'Properties of a Parallelogram', defaultConcept: 'QUAD_02', desc: 'In a parallelogram, opposite sides and angles are equal, and diagonals bisect each other.' };
    } else if (rawLessonId === 'QUAD_03') {
      resolvedLesson = { id: 'QUAD_03', num: 3, title: 'Mid-point Theorem', defaultConcept: 'QUAD_03', desc: 'The line segment joining the mid-points of two sides of a triangle is parallel to the third side and half of it.' };
    } else if (rawLessonId === 'FR_01' || (isTargetHistory && rawLessonId.startsWith('FR'))) {
      resolvedLesson = { id: 'FR_01', num: 1, title: 'French Society in the Late 18th Century', defaultConcept: 'FR_01', desc: 'The Three Estates: Clergy, Nobility, and the Third Estate bearing the feudal tax burden under Louis XVI.' };
    } else if (rawLessonId === 'FR_02') {
      resolvedLesson = { id: 'FR_02', num: 2, title: 'Outbreak of the Revolution & Storming of the Bastille', defaultConcept: 'FR_02', desc: 'The National Assembly at the Tennis Court and the storming of the Bastille on 14 July 1789.' };
    } else if (rawLessonId === 'FR_03') {
      resolvedLesson = { id: 'FR_03', num: 3, title: 'France Becomes a Constitutional Monarchy', defaultConcept: 'FR_03', desc: 'Abolition of feudal privileges and the Declaration of the Rights of Man and Citizen in 1791.' };
    } else {
      resolvedLesson = lessons[0] || { id: rawLessonId, num: 1, title: activeContext?.topicLabel || 'Concept ' + rawLessonId, defaultConcept: rawLessonId, desc: 'Authoritative curricular concept.' };
    }
  }"""

new_resolution = """  if (!resolvedLesson) {
    if (rawLessonId.startsWith('MATT') || (activeBook.title || '').toLowerCase().includes('matter')) {
      resolvedLesson = { id: rawLessonId, num: 1, title: 'States of Matter & Particle Kinetics', defaultConcept: rawLessonId, desc: 'Characteristics of matter particles, thermal motion, diffusion, and phase transitions between solids, liquids, and gases.' };
    } else if (rawLessonId === 'QUAD_01' || (isTargetMath && rawLessonId.startsWith('QUAD'))) {
      resolvedLesson = { id: 'QUAD_01', num: 1, title: 'Angle Sum Property of a Quadrilateral', defaultConcept: 'QUAD_01', desc: 'The sum of all four interior angles of a quadrilateral is 360 degrees.' };
    } else if (rawLessonId === 'QUAD_02') {
      resolvedLesson = { id: 'QUAD_02', num: 2, title: 'Properties of a Parallelogram', defaultConcept: 'QUAD_02', desc: 'In a parallelogram, opposite sides and angles are equal, and diagonals bisect each other.' };
    } else if (rawLessonId === 'QUAD_03') {
      resolvedLesson = { id: 'QUAD_03', num: 3, title: 'Mid-point Theorem', defaultConcept: 'QUAD_03', desc: 'The line segment joining the mid-points of two sides of a triangle is parallel to the third side and half of it.' };
    } else if (rawLessonId === 'FR_01' || (isTargetHistory && rawLessonId.startsWith('FR'))) {
      resolvedLesson = { id: 'FR_01', num: 1, title: 'French Society in the Late 18th Century', defaultConcept: 'FR_01', desc: 'The Three Estates: Clergy, Nobility, and the Third Estate bearing the feudal tax burden under Louis XVI.' };
    } else if (rawLessonId === 'FR_02') {
      resolvedLesson = { id: 'FR_02', num: 2, title: 'Outbreak of the Revolution & Storming of the Bastille', defaultConcept: 'FR_02', desc: 'The National Assembly at the Tennis Court and the storming of the Bastille on 14 July 1789.' };
    } else if (rawLessonId === 'FR_03') {
      resolvedLesson = { id: 'FR_03', num: 3, title: 'France Becomes a Constitutional Monarchy', defaultConcept: 'FR_03', desc: 'Abolition of feudal privileges and the Declaration of the Rights of Man and Citizen in 1791.' };
    } else if (rawLessonId) {
      resolvedLesson = { id: rawLessonId, num: 1, title: activeContext?.topicLabel || 'Concept ' + rawLessonId, defaultConcept: rawLessonId, desc: 'Authoritative curricular concept.' };
    } else {
      resolvedLesson = lessons[0] || { id: 'EC_05', num: 1, title: 'Electric Current and Circuit', defaultConcept: 'EC_05', desc: 'Authoritative curricular concept.' };
    }
  }"""

assert old_resolution in content, "old_resolution not found"
content = content.replace(old_resolution, new_resolution, 1)

# 3. Stable Session ID
old_sess = """  // Lesson Session ID
  const [sessionId, setSessionId] = useState(() => {
    return localStorage.getItem(`onebuk_session_${activeLesson.id}`) || `sess_${activeLesson.id}_${Date.now()}`;
  });

  // Keep session ID strictly synchronized to the active lesson
  useEffect(() => {
    if (activeLesson && activeLesson.id) {
      const stored = localStorage.getItem(`onebuk_session_${activeLesson.id}`);
      const newSess = stored || `sess_${activeLesson.id}_${Date.now()}`;
      setSessionId(newSess);
    }
  }, [activeLesson.id]);"""

new_sess = """  // Stable Session ID getter preventing spurious resets
  const getOrCreateSessionId = (lessonId) => {
    if (!lessonId) return `sess_default_${Date.now()}`;
    let sess = localStorage.getItem(`onebuk_session_${lessonId}`);
    if (!sess) {
      sess = `sess_${lessonId}_${Date.now()}`;
      localStorage.setItem(`onebuk_session_${lessonId}`, sess);
    }
    return sess;
  };

  const [sessionId, setSessionId] = useState(() => getOrCreateSessionId(activeLesson.id));

  // Synchronize session ID strictly to the active lesson without churn
  useEffect(() => {
    if (activeLesson && activeLesson.id) {
      const stableSess = getOrCreateSessionId(activeLesson.id);
      if (stableSess !== sessionId) {
        setSessionId(stableSess);
      }
    }
  }, [activeLesson.id]);"""

assert old_sess in content, "old_sess not found"
content = content.replace(old_sess, new_sess, 1)

# 4. isMatter domain support & meta
old_domains = """  const targetConceptId = activeLesson.defaultConcept || activeLesson.id;
  const isOptics = targetConceptId.startsWith('OPT') || activeLesson.id.includes('optics');
  const isMagnetism = targetConceptId.startsWith('MAG') || activeLesson.id.includes('magnetism');
  const isChemistry = targetConceptId.startsWith('CHEM') || activeLesson.id.includes('chemical') || activeLesson.id.includes('reaction');
  const isCircuits = targetConceptId.startsWith('EC') || activeLesson.id.includes('electricity') || activeLesson.id.includes('circuit');
  const isMath = targetConceptId.startsWith('QUAD') || targetConceptId.startsWith('MATH') || (activeBook.subject || '').toLowerCase().includes('math');
  const isHistory = targetConceptId.startsWith('FR') || targetConceptId.startsWith('SST') || (activeBook.subject || '').toLowerCase().includes('hist') || (activeBook.subject || '').toLowerCase().includes('social');

  const lessonMeta = isMath ? {"""

new_domains = """  const targetConceptId = activeLesson.defaultConcept || activeLesson.id;
  const isMatter = targetConceptId.startsWith('MATT') || activeLesson.id.includes('matter') || (activeBook.title || '').toLowerCase().includes('matter');
  const isOptics = targetConceptId.startsWith('OPT') || activeLesson.id.includes('optics');
  const isMagnetism = targetConceptId.startsWith('MAG') || activeLesson.id.includes('magnetism');
  const isChemistry = targetConceptId.startsWith('CHEM') || activeLesson.id.includes('chemical') || activeLesson.id.includes('reaction');
  const isCircuits = targetConceptId.startsWith('EC') || activeLesson.id.includes('electricity') || activeLesson.id.includes('circuit');
  const isMath = targetConceptId.startsWith('QUAD') || targetConceptId.startsWith('MATH') || (activeBook.subject || '').toLowerCase().includes('math');
  const isHistory = targetConceptId.startsWith('FR') || targetConceptId.startsWith('SST') || (activeBook.subject || '').toLowerCase().includes('hist') || (activeBook.subject || '').toLowerCase().includes('social');

  const lessonMeta = isMatter ? {
    formula: 'KE = 3/2 k_B T  |  States: Solid → Liquid → Gas',
    conceptPrinciple: activeLesson.desc || 'Matter is composed of discrete particles in perpetual motion. Temperature directly measures average particle kinetic energy and dictates state transitions.',
    companionHint: `Let's investigate the kinetic particle model of matter with ${activeLesson.title}! Observe how temperature dictates particle velocity and phase changes.`
  } : isMath ? {"""

assert old_domains in content, "old_domains not found"
content = content.replace(old_domains, new_domains, 1)

# 5. Tab switcher label for sim tab
old_tab_label = "label: isOptics ? '🌊 Ray Optics Lab' : isCircuits ? '⚡ Simulation Lab' : isMagnetism ? '🧲 Lorentz Lab' : isChemistry ? '🧪 Chemistry Lab' : '🛠️ Interactive Lab'"
new_tab_label = "label: isMatter ? '🧊 Particle Kinetics Lab' : isOptics ? '🌊 Ray Optics Lab' : isCircuits ? '⚡ Simulation Lab' : isMagnetism ? '🧲 Lorentz Lab' : isChemistry ? '🧪 Chemistry Lab' : '🛠️ Interactive Lab'"

assert old_tab_label in content, "old_tab_label not found"
content = content.replace(old_tab_label, new_tab_label, 1)

# 6. Tab 2 Simulation Lab render
old_sim_render = """            {isOptics ? (
              <RayOpticsEngine conceptId={targetConceptId} />
            ) : isMagnetism ? (
              <LorentzFieldEngine conceptId={targetConceptId} />
            ) : isChemistry ? (
              <ReactionKineticsEngine conceptId={targetConceptId} />
            ) : isCircuits ? (
              <CircuitLabEngine conceptId={targetConceptId} />
            ) : (
              <VillageActivityPreparingCard
                topicLabel={activeLesson?.title || activeContext?.topicLabel || 'Active Topic'}
                topicId={activeContext?.topicId || 'ncert_physics_class10_electricity'}
                conceptId={targetConceptId || 'EC_05'}
                bookId={activeContext?.bookId || 'science'}
                activityType="SIMULATION"
                onReady={() => window.location.reload()}
              />
            )}"""

new_sim_render = """            {isMatter ? (
              <ParticleKineticsEngine conceptId={targetConceptId} />
            ) : isOptics ? (
              <RayOpticsEngine conceptId={targetConceptId} />
            ) : isMagnetism ? (
              <LorentzFieldEngine conceptId={targetConceptId} />
            ) : isChemistry ? (
              <ReactionKineticsEngine conceptId={targetConceptId} />
            ) : isCircuits ? (
              <CircuitLabEngine conceptId={targetConceptId} />
            ) : (
              <VillageActivityPreparingCard
                topicLabel={activeLesson?.title || activeContext?.topicLabel || 'Active Topic'}
                topicId={activeContext?.topicId || 'ncert_physics_class10_electricity'}
                conceptId={targetConceptId || 'EC_05'}
                bookId={activeContext?.bookId || 'science'}
                activityType="SIMULATION"
                onReady={() => window.location.reload()}
              />
            )}"""

assert old_sim_render in content, "old_sim_render not found"
content = content.replace(old_sim_render, new_sim_render, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: LessonEnvironmentPage.jsx updated with particle kinetics, stable sessions, and domain handling")
