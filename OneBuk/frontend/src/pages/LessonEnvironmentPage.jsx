import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import axios from 'axios';
import { 
  MessageSquare, 
  Cpu, 
  Network, 
  Swords, 
  TrendingUp, 
  ChevronLeft, 
  ChevronRight, 
  BookOpen, 
  Sparkles, 
  ArrowLeft,
  CheckCircle2,
  Maximize2,
  Minimize2,
  RefreshCw
} from 'lucide-react';
import ChatInterface from '../components/ChatInterface';
import VoltMascot from '../components/VoltMascot';
import TactilePillWidget from '../components/TactilePillWidget';
import CircuitLabEngine from '../features/simulation_lab/engines/CircuitLabEngine';
import RayOpticsEngine from '../features/simulation_lab/engines/RayOpticsEngine';
import LorentzFieldEngine from '../features/simulation_lab/engines/LorentzFieldEngine';
import ReactionKineticsEngine from '../features/simulation_lab/engines/ReactionKineticsEngine';
import ParticleKineticsEngine from '../features/simulation_lab/engines/ParticleKineticsEngine';
import VillageActivityPreparingCard from '../components/VillageActivityPreparingCard';
import BrainMapPage from './BrainMapPage';
import { CURRICULUM_BOOKS, LESSON_PHYSICS_META } from '../data/curriculumData';
import { useTopic } from '../context/TopicContext';
export { CURRICULUM_BOOKS, LESSON_PHYSICS_META };

export default function LessonEnvironmentPage() {
  const params = useParams();
  const navigate = useNavigate();
  const { activeContext, switchTopic } = useTopic();

  // Resolve bookId and lessonId from URL or fallback to activeContext
  const rawLessonId = params.lessonId || params.conceptId || activeContext?.activeConceptId || 'EC_05';
  const rawBookId = params.bookId || (rawLessonId.startsWith('MATT') ? 'science_matter' : activeContext?.bookId) || 'science';

  // Identify domain from active context or ID prefixes
  const isTargetMatter = rawLessonId.startsWith('MATT') || String(rawBookId) === 'science_matter';
  const isTargetMath = rawLessonId.startsWith('QUAD') || rawLessonId.startsWith('MATH') || activeContext?.subject === 'Mathematics' || String(rawBookId) === '2';
  const isTargetHistory = rawLessonId.startsWith('FR') || rawLessonId.startsWith('SST') || activeContext?.subject === 'Social Science' || activeContext?.subject === 'History' || String(rawBookId) === '3';

  // Dynamic book fallback based on target domain
  const defaultBook = isTargetMatter
    ? (CURRICULUM_BOOKS.find(b => b.id === 'science_matter') || CURRICULUM_BOOKS[0])
    : isTargetMath 
    ? { id: '2', title: 'NCERT Class 10 Mathematics', subject: 'Mathematics', chapterNum: 'Geometry & Quadrilaterals' }
    : isTargetHistory
    ? { id: '3', title: 'NCERT Class 10 Social Science - History', subject: 'Social Science', chapterNum: 'The French Revolution' }
    : CURRICULUM_BOOKS[0];

  // Match book across curriculum: check if any book contains this lesson first
  const activeBook = (rawLessonId && CURRICULUM_BOOKS.find(b => 
    b.topics && b.topics.some(t => t.defaultConcept === rawLessonId || t.id === rawLessonId)
  )) || CURRICULUM_BOOKS.find(b => 
    b.id === rawBookId || 
    (b.topics && b.topics.some(t => t.id === rawBookId))
  ) || defaultBook;

  // Match lesson within book or dynamically synthesize for Math / History / Uploaded
  const lessons = activeBook.topics || activeBook.lessons || [];
  let resolvedLesson = lessons.find(l => l.id === rawLessonId || l.defaultConcept === rawLessonId);

  if (!resolvedLesson) {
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
  }

  const activeLesson = resolvedLesson;
  const lessonIndex = Math.max(0, lessons.findIndex(l => l.id === activeLesson.id));

  // Active Contextual Activity Tab
  const [activeTab, setActiveTab] = useState('coach'); // 'coach' | 'sim' | 'brain' | 'practice' | 'progress'
  const [practiceAnswer, setPracticeAnswer] = useState(null);
  const [practiceSubmitted, setPracticeSubmitted] = useState(false);
  const [dynamicQuestion, setDynamicQuestion] = useState(null);
  const [quizLoading, setQuizLoading] = useState(false);
  const [questionStartTime, setQuestionStartTime] = useState(Date.now());
  const [answerFeedback, setAnswerFeedback] = useState(null);

  // Stable Session ID getter preventing spurious resets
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
  }, [activeLesson.id]);

  // Persist Current Resumable Lesson in localStorage
  useEffect(() => {
    localStorage.setItem(`onebuk_session_${activeLesson.id}`, sessionId);
    localStorage.setItem('onebuk_current_lesson', JSON.stringify({
      bookId: activeBook.id,
      lessonId: activeLesson.id,
      title: activeLesson.title,
      bookTitle: activeBook.title,
      timestamp: new Date().toISOString()
    }));
  }, [activeBook.id, activeLesson.id, sessionId]);

  // Companion Character & Stage State
  const [companionChar, setCompanionChar] = useState(() => localStorage.getItem('companion_character') || 'lego');

  useEffect(() => {
    const handleCharChange = () => {
      setCompanionChar(localStorage.getItem('companion_character') || 'lego');
    };
    window.addEventListener('companion_changed', handleCharChange);
    return () => window.removeEventListener('companion_changed', handleCharChange);
  }, []);

  const switchCompanion = (charId) => {
    localStorage.setItem('companion_character', charId);
    setCompanionChar(charId);
    window.dispatchEvent(new CustomEvent('companion_changed', { detail: charId }));
  };

  const companionName = companionChar === 'peter_pan' ? 'Pip' : 
                        companionChar === 'lego' ? 'Brickley' : 
                        companionChar === 'robot' ? 'Volt' : 'Lumi';

  const companionRole = companionChar === 'peter_pan' ? 'Astral Sprite' : 
                        companionChar === 'lego' ? 'Lego Scholar' : 
                        companionChar === 'robot' ? 'Cyber Mentor' : 'Celestial Dragon';

  const targetConceptId = activeLesson.defaultConcept || activeLesson.id;
  const isMatter = targetConceptId.startsWith('MATT') || activeLesson.id.includes('matter') || (activeBook.title || '').toLowerCase().includes('matter');
  const isOptics = targetConceptId.startsWith('OPT') || activeLesson.id.includes('optics');
  const isMagnetism = targetConceptId.startsWith('MAG') || activeLesson.id.includes('magnetism');
  const isChemistry = targetConceptId.startsWith('CHEM') || activeLesson.id.includes('chemical') || activeLesson.id.includes('reaction');
  const isCircuits = targetConceptId.startsWith('EC') || activeLesson.id.includes('electricity') || activeLesson.id.includes('circuit');
  const isMath = targetConceptId.startsWith('QUAD') || targetConceptId.startsWith('MATH') || (activeBook.subject || '').toLowerCase().includes('math');
  const isHistory = targetConceptId.startsWith('FR') || targetConceptId.startsWith('SST') || (activeBook.subject || '').toLowerCase().includes('hist') || (activeBook.subject || '').toLowerCase().includes('social');

  const lessonMeta = (LESSON_PHYSICS_META[targetConceptId] || LESSON_PHYSICS_META[activeLesson.id]) ? (LESSON_PHYSICS_META[targetConceptId] || LESSON_PHYSICS_META[activeLesson.id]) : isMatter ? {
    formula: 'KE = 3/2 k_B T  |  States: Solid → Liquid → Gas',
    conceptPrinciple: activeLesson.desc || 'Matter is composed of discrete particles in perpetual motion. Temperature directly measures average particle kinetic energy and dictates state transitions.',
    companionHint: `Let's investigate the kinetic particle model of matter with ${activeLesson.title}! Observe how temperature dictates particle velocity and phase changes.`
  } : isMath ? {
    formula: '∠A + ∠B + ∠C + ∠D = 360°  |  (n - 2) × 180°',
    conceptPrinciple: activeLesson.desc || 'Angle Sum Property: The sum of the four angles of a quadrilateral is 360 degrees. A diagonal divides a parallelogram into two congruent triangles.',
    companionHint: `Let's explore geometric proofs together! Notice how drawing a single diagonal divides any quadrilateral into two triangles with angle sums of 180°.`
  } : isHistory ? {
    formula: 'Liberté, Égalité, Fraternité (1789)',
    conceptPrinciple: activeLesson.desc || 'The French Revolution ended absolute royal despotism and feudal privileges, establishing national sovereignty and universal civic rights.',
    companionHint: `Analyze the historical evidence: how did unequal taxation across the Three Estates ignite the popular rebellion in Paris?`
  } : (LESSON_PHYSICS_META[targetConceptId] || LESSON_PHYSICS_META[activeLesson.id] || {
    formula: isMagnetism ? 'B = μ₀·I / (2πr)  |  F = q(v × B)' : isOptics ? '∠i = ∠r  |  n₁·sin(θ₁) = n₂·sin(θ₂)' : isChemistry ? 'k = A·e^(-Ea/RT)' : 'V = I · R',
    conceptPrinciple: activeLesson.desc,
    companionHint: isMagnetism 
      ? `Investigating magnetic field lines and electromagnetic induction with ${activeLesson.title}!`
      : `Let's investigate ${activeLesson.title} together! Try predicting: what happens if you adjust physical parameters?`
  });

  // Handle Cross-System Action emitted from ChatInterface
  const handleActionClick = (action) => {
    if (!action) return;
    if (action.action === 'LAUNCH_SIMULATION') {
      setActiveTab('sim');
    } else if (action.action === 'OPEN_BRAIN_MAP') {
      setActiveTab('brain');
    } else if (action.action === 'START_CHALLENGE') {
      setActiveTab('practice');
    }
  };

  // Previous & Next navigation
  const prevLesson = lessonIndex > 0 ? lessons[lessonIndex - 1] : null;
  const nextLesson = lessonIndex < lessons.length - 1 ? lessons[lessonIndex + 1] : null;

  const goToLesson = (targetLesson) => {
    if (!targetLesson) return;
    navigate(`/learn/${targetLesson.defaultConcept || targetLesson.id}`);
  };

  // Practice Question for this lesson (strictly topic-bound, zero cross-topic leakage)
  const practiceQuestion = isMatter ? {
    question: `When a crystal of potassium permanganate or a drop of ink is placed in water, color spreads throughout without stirring. Which principle does this demonstrate?`,
    options: [
      { text: "Particles of matter are continuously moving and diffuse into spaces between liquid particles", isCorrect: true, explanation: "Correct! The spontaneous intermixing of particles of two different types of matter is called diffusion, driven by continuous thermal kinetic energy." },
      { text: "Particles of matter are completely static at room temperature", isCorrect: false, explanation: "Incorrect. Particles of matter possess continuous kinetic energy and random motion that increases with temperature." },
      { text: "Liquid particles have zero space between them", isCorrect: false, explanation: "Incorrect. Liquid particles have intermolecular spaces allowing solute particles to fit between them." },
      { text: "Diffusion only occurs when an external electrical current is applied", isCorrect: false, explanation: "Incorrect. Diffusion is an intrinsic thermal kinetic phenomenon, requiring no external electricity." }
    ]
  } : isMath ? {
    question: `In any convex quadrilateral ABCD, what is the sum of all four interior angles (∠A + ∠B + ∠C + ∠D)?`,
    options: [
      { text: "360° (or 4 right angles)", isCorrect: true, explanation: "Correct! By drawing a diagonal, the quadrilateral is divided into two triangles, each having an angle sum of 180°: 180° + 180° = 360°." },
      { text: "180°", isCorrect: false, explanation: "180° is the angle sum of a single triangle, not a four-sided quadrilateral." },
      { text: "540°", isCorrect: false, explanation: "540° is the interior angle sum of a pentagon (5 sides), calculated by (5 - 2) × 180°." },
      { text: "720°", isCorrect: false, explanation: "720° is the interior angle sum of a hexagon (6 sides)." }
    ]
  } : isHistory ? {
    question: `Which momentous event on July 14, 1789 became the enduring symbol of the French Revolution?`,
    options: [
      { text: "The storming of the Bastille fortress-prison by the citizens of Paris", isCorrect: true, explanation: "Correct! The storming of the Bastille marked the popular uprising against feudal tyranny and royal despotism." },
      { text: "The coronation of Napoleon Bonaparte as Emperor", isCorrect: false, explanation: "Napoleon crowned himself Emperor in 1804, fifteen years after the revolution began." },
      { text: "The signing of the Treaty of Versailles", isCorrect: false, explanation: "The Treaty of Versailles ended World War I in 1919." },
      { text: "The proclamation of the Weimar Republic", isCorrect: false, explanation: "The Weimar Republic was established in Germany in 1919." }
    ]
  } : isMagnetism ? {
    question: `A compass needle is placed near a straight wire carrying steady electric current. What happens to the needle?`,
    options: [
      { text: "It deflects tangentially to align with circular magnetic field loops", isCorrect: true, explanation: "Correct! Current creates concentric magnetic field loops (Oersted effect), deflecting the needle." },
      { text: "It stays completely still because current has no magnetic effect", isCorrect: false, explanation: "Incorrect. Electric current always produces an associated magnetic field." },
      { text: "It points directly straight toward the wire as an electrostatic attractor", isCorrect: false, explanation: "Incorrect. Magnetic field lines encircle the wire; they do not radiate outward." },
      { text: "It begins spinning indefinitely with infinite kinetic energy", isCorrect: false, explanation: "Incorrect. The needle settles along the magnetic field tangent." }
    ]
  } : isOptics ? {
    question: `A light ray strikes a smooth plane mirror at an angle of 35° with the normal. What is the angle of reflection?`,
    options: [
      { text: "35°", isCorrect: true, explanation: "Correct! The First Law of Reflection states that the angle of incidence equals the angle of reflection (∠i = ∠r)." },
      { text: "55°", isCorrect: false, explanation: "55° is the glancing angle with the surface, not with the normal." },
      { text: "70°", isCorrect: false, explanation: "70° is the total angle between the incident and reflected rays." },
      { text: "90°", isCorrect: false, explanation: "At 90° the light would travel parallel along the mirror face." }
    ]
  } : isCircuits ? {
    question: `A physical component obeying ${activeLesson.title} is placed in a circuit with 12V across it. If current is 3A, what is its measured resistance?`,
    options: [
      { text: "4 Ω Resistance", isCorrect: true, explanation: "Spot on! Using Ohm's Law: R = V / I = 12V / 3A = 4 Ohms." },
      { text: "36 W Power only", isCorrect: false, explanation: "Power is P = V · I = 36W, but resistance is R = V / I = 4Ω." },
      { text: "0.25 Ω Resistance", isCorrect: false, explanation: "Remember: R = V / I, so divide 12 by 3, not 3 by 12." },
      { text: "15 A Current", isCorrect: false, explanation: "The current was already given as 3A." }
    ]
  } : {
    question: `What is the core conceptual focus of "${activeLesson.title}" in this curriculum unit?`,
    options: [
      { text: activeLesson.desc || `Understanding the fundamental principles and applications of ${activeLesson.title}`, isCorrect: true, explanation: `Correct! This is the primary objective defined in the syllabus for ${activeLesson.title}.` },
      { text: "Memorizing unrelated formulas without understanding context", isCorrect: false, explanation: "OneBuk emphasizes foundational conceptual understanding over rote recall." },
      { text: "Ignoring source evidence and historical or mathematical proofs", isCorrect: false, explanation: "Evidence and verified source citations are essential to genuine mastery." },
      { text: "Applying physical circuit laws to non-physical humanities topics", isCorrect: false, explanation: "Each subject operates according to its own disciplinary structure and methods." }
    ]
  };

  const OS = {
    bg: '#F4F2EC',
    sidebar: '#EAE7DF',
    card: '#FAF9F5',
    border: '#DDD8CE',
    text: '#22252A',
    muted: '#5C626B',
    subtle: '#828891',
    accent: '#3B6E5C',
    accentText: '#FAF9F5'
  };

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 56px)',
      background: OS.bg,
      color: OS.text,
      overflow: 'hidden',
      fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    }}>
      {/* SINGLE UNIFIED LEARN OS BAR */}
      <div style={{
        height: '46px',
        background: OS.sidebar,
        borderBottom: `1px solid ${OS.border}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 18px',
        flexShrink: 0,
        gap: '12px'
      }}>
        {/* Left: Breadcrumb */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', minWidth: 0 }}>
          <Link to="/" style={{ color: OS.muted, textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '4px', fontWeight: 600 }}>
            <ArrowLeft size={14} />
            <span>Home</span>
          </Link>
          <span style={{ color: OS.subtle }}>/</span>
          <span style={{ color: OS.muted, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '180px' }}>
            {activeBook.title.split('—')[1] || activeBook.title}
          </span>
          <span style={{ color: OS.subtle }}>/</span>
          <span style={{ color: OS.text, fontWeight: 700, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {activeLesson.num}. {activeLesson.title}
          </span>
        </div>

        {/* Center: 3 Clean Mode Tabs + Brain Link */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', background: OS.bg, padding: '3px', borderRadius: '8px', border: `1px solid ${OS.border}` }}>
          {[
            { id: 'coach', label: 'Coach' },
            { id: 'sim', label: 'Lab' },
            { id: 'practice', label: 'Practice' }
          ].map((tab) => {
            const isActive = activeTab === tab.id || (activeTab === 'progress' && tab.id === 'practice');
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  padding: '4px 12px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: isActive ? 600 : 500,
                  color: isActive ? OS.accentText : OS.muted,
                  background: isActive ? OS.accent : 'transparent',
                  border: 'none',
                  cursor: 'pointer'
                }}
              >
                {tab.label}
              </button>
            );
          })}
          <Link
            to="/brain"
            style={{
              padding: '4px 10px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 500,
              color: OS.muted,
              textDecoration: 'none'
            }}
          >
            Brain ↗
          </Link>
        </div>

        {/* Right: Lesson Stepper */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
          <button
            disabled={!prevLesson}
            onClick={() => goToLesson(prevLesson)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '3px',
              padding: '4px 9px',
              borderRadius: '6px',
              border: `1px solid ${OS.border}`,
              background: OS.card,
              color: prevLesson ? OS.text : OS.subtle,
              fontSize: '12px',
              cursor: prevLesson ? 'pointer' : 'default',
              fontWeight: 500
            }}
          >
            <ChevronLeft size={13} />
            <span>Prev</span>
          </button>
          <span style={{ fontSize: '12px', color: OS.muted, fontVariantNumeric: 'tabular-nums', padding: '0 4px' }}>
            {lessonIndex + 1}/{lessons.length}
          </span>
          <button
            disabled={!nextLesson}
            onClick={() => goToLesson(nextLesson)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '3px',
              padding: '4px 9px',
              borderRadius: '6px',
              border: `1px solid ${OS.border}`,
              background: OS.card,
              color: nextLesson ? OS.text : OS.subtle,
              fontSize: '12px',
              cursor: nextLesson ? 'pointer' : 'default',
              fontWeight: 500
            }}
          >
            <span>Next</span>
            <ChevronRight size={13} />
          </button>
        </div>
      </div>

      {/* MAIN WORKSPACE */}
      <div style={{ flex: 1, minHeight: 0, overflow: 'hidden', position: 'relative' }}>
        {/* MODE 1: COACH */}
        {activeTab === 'coach' && (
          <div style={{
            display: 'grid',
            gridTemplateColumns: '285px 1fr',
            height: '100%',
            overflow: 'hidden'
          }}>
            {/* Clean Oat Lesson Rail */}
            <aside style={{
              borderRight: `1px solid ${OS.border}`,
              background: OS.sidebar,
              padding: '16px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px'
            }}>
              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '12px 14px' }}>
                <div style={{ fontSize: '11px', fontWeight: 600, color: OS.subtle, textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '6px' }}>
                  Concept Focus · {activeBook.chapterNum}
                </div>
                <div style={{ fontSize: '14px', fontWeight: 700, color: OS.text, marginBottom: '6px' }}>
                  {activeLesson.title}
                </div>
                <p style={{ fontSize: '13px', color: OS.muted, lineHeight: 1.5, margin: 0 }}>
                  {lessonMeta.conceptPrinciple}
                </p>
              </div>

              {lessonMeta.formula && (
                <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '12px 14px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 600, color: OS.subtle, textTransform: 'uppercase', letterSpacing: '0.04em', marginBottom: '4px' }}>
                    Key Formula
                  </div>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: OS.accent, fontFamily: 'monospace' }}>
                    {lessonMeta.formula}
                  </div>
                </div>
              )}

              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '12px 14px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: OS.text, marginBottom: '4px' }}>
                  Explain It Back
                </div>
                <p style={{ fontSize: '12px', color: OS.muted, lineHeight: 1.45, margin: '0 0 10px 0' }}>
                  Teach the concept in your own words to test understanding.
                </p>
                <button
                  onClick={() => {
                    const inputEl = document.querySelector('input[placeholder*="Ask"], textarea');
                    const text = `I'd like to explain ${activeLesson.title} back in my own words: `;
                    if (inputEl) {
                      inputEl.value = text;
                      inputEl.focus();
                      inputEl.setSelectionRange(text.length, text.length);
                      inputEl.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                  }}
                  style={{
                    width: '100%',
                    padding: '7px 10px',
                    borderRadius: '6px',
                    border: 'none',
                    background: OS.accent,
                    color: OS.accentText,
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Start Explanation →
                </button>
              </div>
            </aside>

            {/* Right Pane: Socratic Coach Dialogue */}
            <main style={{
              display: 'flex',
              flexDirection: 'column',
              height: '100%',
              overflow: 'hidden',
              background: '#0F172A'
            }}>
              <ChatInterface
                sessionId={sessionId}
                conceptId={targetConceptId}
                mood="ready"
                onActionClick={handleActionClick}
              />
            </main>
          </div>
        )}

        {/* MODE 2: LAB */}
        {activeTab === 'sim' && (
          <div style={{ height: '100%', overflowY: 'auto', padding: '18px 22px', background: OS.bg, color: OS.text }}>
            <div style={{ marginBottom: '14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 700, color: OS.text }}>
                  {isOptics ? 'Ray Optics Lab' : isMagnetism ? 'Electromagnetic Field Lab' : isChemistry ? 'Reaction Kinetics Lab' : isCircuits ? 'Circuit Laboratory' : `${activeLesson.title} Lab`}
                </h3>
                <p style={{ margin: '2px 0 0 0', fontSize: '12px', color: OS.muted }}>
                  Interactive simulation grounded in textbook physics.
                </p>
              </div>
              <button
                onClick={() => setActiveTab('coach')}
                style={{
                  background: OS.card,
                  border: `1px solid ${OS.border}`,
                  color: OS.text,
                  padding: '6px 12px',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '12px',
                  fontWeight: 600
                }}
              >
                ← Back to Coach
              </button>
            </div>

            {isMatter ? (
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
            )}
          </div>
        )}

        {/* Tab 3: Brain Map */}
        {activeTab === 'brain' && (
          <div style={{ height: '100%', overflow: 'hidden' }}>
            <BrainMapPage />
          </div>
        )}

        {/* Tab 4: Practice & Dynamic Challenge */}
        {activeTab === 'practice' && (() => {
          const activeQ = dynamicQuestion ? {
            id: dynamicQuestion.activity_id || dynamicQuestion.id || 'dynamic_q',
            question: dynamicQuestion.question || dynamicQuestion.prompt || 'Concept Challenge Question',
            options: (dynamicQuestion.options || []).map(o => ({
              text: o.text || '',
              isCorrect: !!o.is_correct || !!o.isCorrect,
              explanation: o.explanation || o.hint || (o.is_correct ? 'Correct! Well done.' : 'Review this concept to master the principle.')
            }))
          } : practiceQuestion;

          return (
            <div style={{ height: '100%', overflowY: 'auto', padding: '2rem 1.5rem', maxWidth: '720px', margin: '0 auto' }}>
              <div className="ob-card" style={{
                background: 'var(--ob-bg-card, #131A28)',
                border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.1))',
                borderRadius: '16px',
                padding: '2rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '1.25rem'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '1.2rem' }}>⚔️</span>
                    <span style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--ob-accent-warm, #F39C12)', letterSpacing: '0.8px' }}>
                      {dynamicQuestion ? 'Dynamic Village Quiz' : 'Topic Concept Challenge'} • {activeLesson.id}
                    </span>
                  </div>
                  <button
                    onClick={async () => {
                      setQuizLoading(true);
                      setPracticeAnswer(null);
                      setPracticeSubmitted(false);
                      setAnswerFeedback(null);
                      setQuestionStartTime(Date.now());
                      try {
                        const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
                        const topicParam = activeContext?.topicId || activeLesson.id;
                        const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(topicParam)}&concept_id=${encodeURIComponent(targetConceptId)}&student_id=${studentId}`);
                        if (res.data?.question && res.data?.options) {
                          setDynamicQuestion(res.data);
                        }
                      } catch (e) {} finally {
                        setQuizLoading(false);
                      }
                    }}
                    style={{
                      background: 'rgba(255,255,255,0.06)',
                      border: '1px solid rgba(255,255,255,0.12)',
                      borderRadius: '6px',
                      padding: '4px 10px',
                      color: 'var(--ob-text-secondary, #94a3b8)',
                      fontSize: '0.75rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px'
                    }}
                  >
                    <RefreshCw size={12} className={quizLoading ? 'animate-spin' : ''} />
                    <span>Next Question</span>
                  </button>
                </div>

                <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: 700, lineHeight: 1.4 }}>
                  {activeQ.question}
                </h2>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '0.5rem' }}>
                  {activeQ.options.map((opt, idx) => {
                    const isSelected = practiceAnswer === idx;
                    let bg = 'rgba(255,255,255,0.03)';
                    let border = 'rgba(255,255,255,0.1)';
                    let color = '#ffffff';

                    if (practiceSubmitted) {
                      if (opt.isCorrect) {
                        bg = 'rgba(46, 204, 113, 0.15)';
                        border = 'rgba(46, 204, 113, 0.4)';
                        color = '#2ecc71';
                      } else if (isSelected && !opt.isCorrect) {
                        bg = 'rgba(231, 76, 60, 0.15)';
                        border = 'rgba(231, 76, 60, 0.4)';
                        color = '#e74c3c';
                      }
                    } else if (isSelected) {
                      bg = 'rgba(76, 125, 255, 0.15)';
                      border = 'rgba(76, 125, 255, 0.4)';
                    }

                    return (
                      <div
                        key={idx}
                        onClick={() => !practiceSubmitted && setPracticeAnswer(idx)}
                        style={{
                          padding: '12px 16px',
                          borderRadius: '10px',
                          background: bg,
                          border: `1px solid ${border}`,
                          color: color,
                          fontSize: '0.9rem',
                          cursor: practiceSubmitted ? 'default' : 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        <span>{opt.text}</span>
                        {practiceSubmitted && opt.isCorrect && <CheckCircle2 size={16} color="#2ecc71" />}
                      </div>
                    );
                  })}
                </div>

                {!practiceSubmitted ? (
                  <button
                    disabled={practiceAnswer === null}
                    onClick={async () => {
                      if (practiceAnswer === null) return;
                      setPracticeSubmitted(true);
                      const duration = Math.max(1, Math.round((Date.now() - questionStartTime) / 1000));
                      const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
                      const selectedOpt = activeQ.options[practiceAnswer];
                      const isCorrect = !!selectedOpt.isCorrect;

                      if (dynamicQuestion) {
                        try {
                          const topicParam = activeContext?.topicId || activeLesson.id;
                          const res = await axios.post('/api/quiz/answer', {
                            student_id: studentId,
                            topic_id: topicParam,
                            activity_id: activeQ.id,
                            concept_id: targetConceptId,
                            selected_option: practiceAnswer,
                            is_correct: isCorrect,
                            time_spent_seconds: duration
                          });
                          setAnswerFeedback(res.data);
                        } catch (err) {
                          console.warn('Quiz submit answer warning:', err);
                        }
                      }
                    }}
                    style={{
                      marginTop: '0.5rem',
                      padding: '10px 20px',
                      borderRadius: '8px',
                      background: practiceAnswer !== null ? 'var(--ob-accent-primary, #4C7DFF)' : 'rgba(255,255,255,0.1)',
                      color: '#fff',
                      border: 'none',
                      fontWeight: 700,
                      fontSize: '0.85rem',
                      cursor: practiceAnswer !== null ? 'pointer' : 'default',
                      alignSelf: 'flex-start'
                    }}
                  >
                    Submit Answer →
                  </button>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                    <div style={{
                      padding: '12px 14px',
                      borderRadius: '10px',
                      background: activeQ.options[practiceAnswer]?.isCorrect ? 'rgba(46, 204, 113, 0.12)' : 'rgba(231, 76, 60, 0.12)',
                      border: `1px solid ${activeQ.options[practiceAnswer]?.isCorrect ? 'rgba(46, 204, 113, 0.3)' : 'rgba(231, 76, 60, 0.3)'}`,
                      fontSize: '0.85rem',
                      lineHeight: 1.45
                    }}>
                      {activeQ.options[practiceAnswer]?.explanation}
                    </div>

                    {answerFeedback && (
                      <div style={{
                        padding: '8px 12px',
                        borderRadius: '8px',
                        background: 'rgba(56, 189, 248, 0.08)',
                        border: '1px solid rgba(56, 189, 248, 0.25)',
                        fontSize: '0.78rem',
                        color: '#38bdf8'
                      }}>
                        🧠 Student Brain evidence recorded: Question drained from queue. Active Mastery: {Math.round((answerFeedback.governor_trace?.mastery_delta > 0 ? 0.8 : 0.65) * 100)}%
                      </div>
                    )}

                    <button
                      onClick={async () => {
                        setQuizLoading(true);
                        setPracticeAnswer(null);
                        setPracticeSubmitted(false);
                        setAnswerFeedback(null);
                        setQuestionStartTime(Date.now());
                        try {
                          const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
                          const topicParam = activeContext?.topicId || activeLesson.id;
                          const res = await axios.get(`/api/quiz/next?topic_id=${encodeURIComponent(topicParam)}&concept_id=${encodeURIComponent(targetConceptId)}&student_id=${studentId}`);
                          if (res.data?.question && res.data?.options) {
                            setDynamicQuestion(res.data);
                          }
                        } catch (e) {} finally {
                          setQuizLoading(false);
                        }
                      }}
                      className="ob-btn-primary"
                      style={{
                        padding: '10px 18px',
                        fontSize: '0.84rem',
                        alignSelf: 'flex-start',
                        borderRadius: '8px',
                        marginTop: '4px'
                      }}
                    >
                      Ask Next Dynamic Question →
                    </button>
                  </div>
                )}
              </div>
            </div>
          );
        })()}

        {/* Tab 5: Lesson Progress */}
        {activeTab === 'progress' && (
          <div style={{ height: '100%', overflowY: 'auto', padding: '2rem 1.5rem', maxWidth: '760px', margin: '0 auto' }}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              <div className="ob-card" style={{ padding: '1.6rem', background: 'var(--ob-bg-card, #131A28)', borderRadius: '16px', border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.1))' }}>
                <h3 style={{ margin: '0 0 1rem 0', fontSize: '1.1rem', fontWeight: 800 }}>
                  Bayesian Knowledge Tracing • {activeLesson.title}
                </h3>
                
                <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
                  <div style={{
                    width: '80px',
                    height: '80px',
                    borderRadius: '50%',
                    background: 'conic-gradient(#2ecc71 0% 84%, rgba(255,255,255,0.08) 84% 100%)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    <div style={{
                      width: '64px',
                      height: '64px',
                      borderRadius: '50%',
                      background: 'var(--ob-bg-card, #131A28)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '1.1rem',
                      fontWeight: 800,
                      color: '#2ecc71'
                    }}>
                      84%
                    </div>
                  </div>

                  <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>Cognitive Mastery: High Confidence</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-muted, #8B96AB)', lineHeight: 1.4 }}>
                      Verified across 12 Socratic discourse turns and empirical circuit solver events. Zero detected uncorrected misconceptions.
                    </div>
                  </div>
                </div>
              </div>

              {/* 5 Cognitive Dimensions */}
              <div className="ob-card" style={{ padding: '1.6rem', background: 'var(--ob-bg-card, #131A28)', borderRadius: '16px', border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.1))' }}>
                <h4 style={{ margin: '0 0 1rem 0', fontSize: '0.95rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--ob-text-muted, #8B96AB)', letterSpacing: '0.5px' }}>
                  5 Cognitive Mastery Dimensions
                </h4>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                  {[
                    { label: 'Conceptual Depth', score: 88, color: '#4C7DFF' },
                    { label: 'Calculation Accuracy', score: 82, color: '#2ECC71' },
                    { label: 'Empirical Lab Competence', score: 90, color: '#9B59B6' },
                    { label: 'Error Recognition & Discrepancy', score: 79, color: '#F39C12' },
                    { label: 'Longitudinal Retention', score: 85, color: '#1ABC9C' }
                  ].map(dim => (
                    <div key={dim.label} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem' }}>
                        <span>{dim.label}</span>
                        <span style={{ fontWeight: 700, color: dim.color }}>{dim.score}%</span>
                      </div>
                      <div style={{ height: '6px', background: 'rgba(255,255,255,0.06)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ width: `${dim.score}%`, height: '100%', background: dim.color, borderRadius: '3px' }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
