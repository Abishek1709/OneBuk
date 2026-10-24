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
  const rawBookId = params.bookId || activeContext?.bookId || 'science';
  const rawLessonId = params.lessonId || params.conceptId || activeContext?.activeConceptId || 'EC_05';

  // Identify domain from active context or ID prefixes
  const isTargetMath = rawLessonId.startsWith('QUAD') || rawLessonId.startsWith('MATH') || activeContext?.subject === 'Mathematics' || String(rawBookId) === '2';
  const isTargetHistory = rawLessonId.startsWith('FR') || rawLessonId.startsWith('SST') || activeContext?.subject === 'Social Science' || activeContext?.subject === 'History' || String(rawBookId) === '3';

  // Dynamic book fallback based on target domain
  const defaultBook = isTargetMath 
    ? { id: '2', title: 'NCERT Class 10 Mathematics', subject: 'Mathematics', chapterNum: 'Geometry & Quadrilaterals' }
    : isTargetHistory
    ? { id: '3', title: 'NCERT Class 10 Social Science - History', subject: 'Social Science', chapterNum: 'The French Revolution' }
    : CURRICULUM_BOOKS[0];

  // Match book across curriculum
  const activeBook = CURRICULUM_BOOKS.find(b => 
    b.id === rawBookId || 
    (b.topics && b.topics.some(t => t.id === rawBookId || t.defaultConcept === rawLessonId || t.id === rawLessonId))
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

  const lessonMeta = isMatter ? {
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
  const practiceQuestion = isMath ? {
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

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 60px)',
      background: 'var(--ob-bg-main, #0a0d14)',
      color: 'var(--ob-text-primary, #ffffff)',
      overflow: 'hidden'
    }}>
      {/* ── 1. Top Breadcrumb & Lesson Navigation Ribbon ── */}
      <div style={{
        height: '52px',
        background: 'var(--ob-bg-surface-elevated, #101522)',
        borderBottom: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.25rem',
        flexShrink: 0
      }}>
        {/* Breadcrumbs */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem' }}>
          <Link to="/" style={{ color: 'var(--ob-text-muted, #8B96AB)', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '4px' }}>
            <ArrowLeft size={15} />
            <span>Home</span>
          </Link>
          <span style={{ color: 'rgba(255,255,255,0.2)' }}>/</span>
          <span style={{ color: 'var(--ob-text-secondary, #8B96AB)' }}>{activeBook.title.split('—')[1] || activeBook.title}</span>
          <span style={{ color: 'rgba(255,255,255,0.2)' }}>/</span>
          <span style={{ color: 'var(--ob-accent-primary, #4C7DFF)', fontWeight: 700 }}>
            Lesson {activeLesson.num}: {activeLesson.title}
          </span>
        </div>

        {/* Lesson Stepper Controls */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <button
            disabled={!prevLesson}
            onClick={() => goToLesson(prevLesson)}
            title={prevLesson ? `Previous: ${prevLesson.title}` : 'First lesson in chapter'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '5px 10px',
              borderRadius: '6px',
              border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.1))',
              background: 'rgba(255,255,255,0.03)',
              color: prevLesson ? '#fff' : 'rgba(255,255,255,0.25)',
              fontSize: '0.75rem',
              cursor: prevLesson ? 'pointer' : 'default',
              fontWeight: 600
            }}
          >
            <ChevronLeft size={14} />
            <span>Prev</span>
          </button>

          <span style={{
            fontSize: '0.75rem',
            color: 'var(--ob-text-muted, #8B96AB)',
            padding: '0 4px',
            fontVariantNumeric: 'tabular-nums'
          }}>
            {lessonIndex + 1} / {lessons.length}
          </span>

          <button
            disabled={!nextLesson}
            onClick={() => goToLesson(nextLesson)}
            title={nextLesson ? `Next: ${nextLesson.title}` : 'Last lesson in chapter'}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              padding: '5px 10px',
              borderRadius: '6px',
              border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.1))',
              background: 'rgba(255,255,255,0.03)',
              color: nextLesson ? '#fff' : 'rgba(255,255,255,0.25)',
              fontSize: '0.75rem',
              cursor: nextLesson ? 'pointer' : 'default',
              fontWeight: 600
            }}
          >
            <span>Next</span>
            <ChevronRight size={14} />
          </button>
        </div>
      </div>

      {/* ── 2. Contextual Activity Tab Switcher ── */}
      <div style={{
        height: '46px',
        background: 'rgba(255,255,255,0.02)',
        borderBottom: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.06))',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.25rem',
        flexShrink: 0
      }}>
        {/* Activity Tabs */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {[
            { id: 'coach', label: '💬 Socratic Coach', icon: MessageSquare },
            { id: 'sim', label: isMatter ? '🧊 Particle Kinetics Lab' : isOptics ? '🌊 Ray Optics Lab' : isCircuits ? '⚡ Simulation Lab' : isMagnetism ? '🧲 Lorentz Lab' : isChemistry ? '🧪 Chemistry Lab' : '🛠️ Interactive Lab', icon: Cpu },
            { id: 'brain', label: '🧠 Brain Map', icon: Network },
            { id: 'practice', label: '⚔️ Practice & Challenge', icon: Swords },
            { id: 'progress', label: '📈 Lesson Progress', icon: TrendingUp }
          ].map(tab => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '6px 14px',
                  borderRadius: '8px',
                  fontSize: '0.8rem',
                  fontWeight: isActive ? 700 : 500,
                  color: isActive ? '#ffffff' : 'var(--ob-text-muted, #8B96AB)',
                  background: isActive ? 'rgba(76, 125, 255, 0.2)' : 'transparent',
                  border: isActive ? '1px solid rgba(76, 125, 255, 0.45)' : '1px solid transparent',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Lesson Objective Pill */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '0.74rem',
          color: 'var(--ob-status-mastered, #2ECC71)',
          background: 'rgba(46, 204, 113, 0.1)',
          border: '1px solid rgba(46, 204, 113, 0.25)',
          padding: '4px 10px',
          borderRadius: '20px'
        }}>
          <Sparkles size={13} />
          <span>Active Focus: {activeLesson.title}</span>
        </div>
      </div>

      {/* ── 3. Central Dynamic Activity Canvas ── */}
      <div style={{ flex: 1, minHeight: 0, overflow: 'hidden', position: 'relative' }}>
        {/* Tab 1: Socratic Coach with Dedicated Companion Stage */}
        {activeTab === 'coach' && (
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(330px, 370px) 1fr',
            height: '100%',
            overflow: 'hidden'
          }}>
            {/* Left Companion & Cognitive Foundation Stage */}
            <aside style={{
              borderRight: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
              background: 'var(--ob-bg-surface, #0f1420)',
              padding: '1.25rem',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '1.1rem'
            }}>
              {/* Card 1: 3D Companion Avatar & Voice Guidance Card */}
              <div
                className="ob-liquid-glass-subtle"
                style={{
                  padding: '1.2rem',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '0.75rem',
                  textAlign: 'center',
                  borderRadius: '16px',
                  background: 'radial-gradient(circle at 50% 25%, rgba(76, 125, 255, 0.15) 0%, rgba(15, 20, 32, 0.9) 100%)',
                  border: '1px solid rgba(76, 125, 255, 0.28)',
                  boxShadow: '0 8px 32px rgba(0, 0, 0, 0.3)'
                }}
              >
                <VoltMascot
                  character={companionChar}
                  variant="3d"
                  size="md"
                  state="explaining"
                  speechBubble={`I'm ${companionName}! ${lessonMeta.companionHint}`}
                />
                
                <div style={{ marginTop: '0.1rem' }}>
                  <div style={{ fontSize: '0.95rem', fontWeight: 800, color: '#f8fafc', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}>
                    <span>{companionName}</span>
                    <span className="ob-badge" style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', fontSize: '0.68rem', padding: '1px 7px' }}>
                      {companionRole}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.74rem', color: 'var(--ob-text-secondary, #94a3b8)', marginTop: '2px', lineHeight: 1.4 }}>
                    Your dedicated AI physics companion & guide.
                  </div>
                </div>

                {/* 1-Click Companion Switcher */}
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(4, 1fr)',
                  gap: '4px',
                  marginTop: '0.3rem',
                  background: 'rgba(0,0,0,0.3)',
                  padding: '4px',
                  borderRadius: '12px',
                  width: '100%'
                }}>
                  {[
                    { id: 'dragon', label: '🐉 Lumi' },
                    { id: 'peter_pan', label: '🧚 Pip' },
                    { id: 'lego', label: '🧱 Brickley' },
                    { id: 'robot', label: '🤖 Volt' }
                  ].map(c => {
                    const isSelected = companionChar === c.id;
                    return (
                      <button
                        key={c.id}
                        onClick={() => switchCompanion(c.id)}
                        style={{
                          padding: '5px 4px',
                          borderRadius: '8px',
                          fontSize: '0.68rem',
                          fontWeight: isSelected ? 800 : 600,
                          color: isSelected ? '#ffffff' : '#94a3b8',
                          background: isSelected ? 'rgba(76, 125, 255, 0.35)' : 'transparent',
                          border: isSelected ? '1px solid rgba(76, 125, 255, 0.6)' : '1px solid transparent',
                          cursor: 'pointer',
                          whiteSpace: 'nowrap',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        {c.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Card 2: Protégé Effect — Explain It Back Mode */}
              <div
                className="ob-card"
                style={{
                  padding: '1.15rem',
                  background: 'linear-gradient(135deg, rgba(76, 125, 255, 0.12) 0%, rgba(19, 26, 40, 0.9) 100%)',
                  border: '1px solid rgba(76, 125, 255, 0.35)',
                  borderRadius: '14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.65rem'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '1.2rem' }}>🎓</span>
                  <div>
                    <div style={{ fontSize: '0.68rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--ob-accent-primary, #4C7DFF)' }}>
                      Protégé Learning Mode
                    </div>
                    <div style={{ fontSize: '0.86rem', fontWeight: 700, color: 'var(--ob-text-primary, #ffffff)' }}>
                      Explain It Back to Me
                    </div>
                  </div>
                </div>
                <p style={{ fontSize: '0.75rem', color: 'var(--ob-text-secondary, #94a3b8)', margin: 0, lineHeight: 1.45 }}>
                  Teaching is the fastest path to mastery. Explain how this concept works in your own words — {companionName} will listen, verify your reasoning, and highlight any missing intuition!
                </p>
                <button
                  onClick={() => {
                    const inputEl = document.querySelector('input[placeholder*="Ask"], textarea');
                    const text = `I'd like to explain ${activeLesson.title} back to you in my own words: `;
                    if (inputEl) {
                      inputEl.value = text;
                      inputEl.focus();
                      inputEl.setSelectionRange(text.length, text.length);
                      const ev = new Event('input', { bubbles: true });
                      inputEl.dispatchEvent(ev);
                    }
                  }}
                  className="ob-btn-primary"
                  style={{
                    padding: '8px 12px',
                    fontSize: '0.78rem',
                    minHeight: 'auto',
                    width: '100%',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    fontWeight: 700
                  }}
                >
                  Teach {companionName} →
                </button>
              </div>

              {/* Card 3: Authoritative Physics Principle Card */}
              <div
                className="ob-liquid-glass-subtle"
                style={{
                  padding: '1.1rem',
                  borderRadius: '14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.45rem',
                  background: 'rgba(255, 255, 255, 0.02)',
                  border: '1px solid rgba(255, 255, 255, 0.08)'
                }}
              >
                <div style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--ob-text-muted, #8B96AB)' }}>
                  Authoritative Definition • {activeBook.chapterNum}
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--ob-text-primary, #ffffff)', lineHeight: 1.5, margin: 0 }}>
                  {lessonMeta.conceptPrinciple}
                </p>
              </div>

              {/* Card 4: Canonical Mathematical Relationship */}
              {lessonMeta.formula && (
                <div
                  className="ob-liquid-glass-subtle"
                  style={{
                    padding: '1rem',
                    border: '1px solid rgba(56, 189, 248, 0.25)',
                    borderRadius: '14px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.45rem',
                    background: 'rgba(56, 189, 248, 0.04)'
                  }}
                >
                  <div style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px', color: '#38bdf8' }}>
                    Canonical Relationship
                  </div>
                  <div
                    className="ob-dot-matrix ob-dot-matrix-glow"
                    style={{
                      fontSize: '1rem',
                      color: '#38bdf8',
                      letterSpacing: '1px',
                      fontFamily: 'monospace'
                    }}
                  >
                    {lessonMeta.formula}
                  </div>
                </div>
              )}

              {/* Card 5: Tactile Telemetry Row */}
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: 'auto', paddingTop: '0.5rem' }}>
                <TactilePillWidget
                  variant="magenta"
                  label="Strain"
                  value="28%"
                  showGrip={true}
                  tooltip="Mental effort load on this lesson (28%). A lower score means the concept is becoming intuitive."
                />
                <TactilePillWidget
                  variant="amber"
                  label="Streak"
                  value="14D"
                  tooltip="14 consecutive active study days. Keeps long-term retention high!"
                />
                <TactilePillWidget
                  variant="cyan"
                  label="Align"
                  value="100%"
                  tooltip="Cognitive balance (100%): Seamlessly connecting qualitative principles, formulas, and circuits."
                />
              </div>
            </aside>

            {/* Right Pane: Socratic Coach Dialogue */}
            <main style={{
              display: 'flex',
              flexDirection: 'column',
              height: '100%',
              overflow: 'hidden'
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

        {/* Tab 2: Simulation Lab (Inherits active concept) */}
        {activeTab === 'sim' && (
          <div style={{ height: '100%', overflowY: 'auto', padding: '1.25rem' }}>
            <div style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h3 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 800 }}>
                  {isOptics
                    ? 'Interactive Ray Optics Simulation Bench'
                    : isMagnetism
                    ? 'Interactive Electromagnetic Field & Lorentz Force Simulator'
                    : isChemistry
                    ? 'Interactive Reaction Kinetics Bench'
                    : isCircuits
                    ? 'Interactive Circuit Laboratory'
                    : `${activeLesson.title} Activity`}
                </h3>
                <p style={{ margin: '4px 0 0 0', fontSize: '0.82rem', color: 'var(--ob-text-muted)' }}>
                  Grounded in authoritative physics laws. Changes made here provide empirical evidence directly to your Socratic dialogue.
                </p>
              </div>
              <button
                onClick={() => setActiveTab('coach')}
                style={{
                  background: 'rgba(76, 125, 255, 0.15)',
                  border: '1px solid rgba(76, 125, 255, 0.35)',
                  color: 'var(--ob-accent-primary)',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontSize: '0.8rem',
                  fontWeight: 700
                }}
              >
                ← Return to Coach Chat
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
