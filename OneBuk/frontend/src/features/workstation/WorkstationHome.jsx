import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, Sparkles, Cpu, BookOpen, Clock, CheckCircle2, Circle, AlertCircle, Flame, Network, Zap } from 'lucide-react';
import VoltMascot from '../../components/VoltMascot';
import TactilePillWidget from '../../components/TactilePillWidget';

export default function WorkstationHome() {
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';

  const [activeTask, setActiveTask] = useState(null);
  const [suggestionResult, setSuggestionResult] = useState({ is_suppressed: false, suggestions: [] });
  const [concepts, setConcepts] = useState([]);
  const [dueWarmup, setDueWarmup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedChar, setSelectedChar] = useState(() => localStorage.getItem('companion_character') || 'dragon');

  const handleSelectChar = (charId) => {
    setSelectedChar(charId);
    localStorage.setItem('companion_character', charId);
    // Dispatch custom event so other mounted components can update
    window.dispatchEvent(new Event('companion_changed'));
  };

  const companions = {
    dragon: {
      id: 'dragon',
      name: 'Lumi',
      title: 'Celestial Starlight Dragon',
      badge: '🐉 Dragon Companion',
      bubble: "I'm Lumi! Ready to fly through Ohm's Law and explore circuits with me?"
    },
    peter_pan: {
      id: 'peter_pan',
      name: 'Pip',
      title: 'Astral Peter Pan Sprite',
      badge: '🧚 Sprite Companion',
      bubble: "Hey adventurer! Let's follow the starlight clues and solve today's challenge!"
    },
    lego: {
      id: 'lego',
      name: 'Brickley',
      title: 'Lego Wizard Scholar',
      badge: '🧱 Lego Scholar',
      bubble: "Greetings scholar! Every complex circuit is just modular building blocks. Let's build!"
    }
  };

  const currentCompanion = companions[selectedChar] || companions.dragon;

  useEffect(() => {
    const fetchHomeData = async () => {
      setLoading(true);
      try {
        // 1. Current Active Task
        const taskRes = await axios.get(`/api/v1/tasks/${studentId}/current`).catch(() => ({ data: { has_active_task: false } }));
        if (taskRes.data?.has_active_task) {
          setActiveTask(taskRes.data.task);
        }

        // 2. Contextual Suggestions
        const sugRes = await axios.get(`/api/v1/suggestions/${studentId}`).catch(() => ({ data: { is_suppressed: false, suggestions: [] } }));
        setSuggestionResult(sugRes.data);

        // 3. Concepts Horizon
        const graphRes = await axios.get(`/api/graph?student_id=${studentId}`).catch(() => ({ data: { nodes: [] } }));
        if (graphRes.data?.nodes) {
          setConcepts(graphRes.data.nodes.slice(0, 6));
        }

        // 4. Check for Due Reviews / Warmup
        const startupRes = await axios.get(`/api/v1/sessions/${studentId}/startup`).catch(() => ({ data: { status: 'OK' } }));
        if (startupRes.data?.status === 'WARMUP_REQUIRED') {
          setDueWarmup(startupRes.data);
        }
      } catch (err) {
        console.warn('Home data load error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchHomeData();
  }, [studentId]);

  const todayStr = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'short',
    day: 'numeric'
  });

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good morning';
    if (hour < 18) return 'Good afternoon';
    return 'Good evening';
  };

  const dateKey = new Date().toISOString().slice(0, 10);
  const [dailyWarmupState, setDailyWarmupState] = useState(() => {
    try {
      const saved = localStorage.getItem('onebuk_daily_warmup_' + dateKey);
      if (saved) return JSON.parse(saved);
    } catch (_) {}
    return { answered: false, selected: null, isCorrect: false };
  });

  const dailyQuestion = {
    id: 'DW_01',
    concept: "Ohm's Law (V = I × R)",
    question: "A 12V battery connects across a circuit with 4Ω total resistance. What is the current flowing through it?",
    options: [
      { text: "48 A", isCorrect: false, hint: "Check your formula: I = V / R, not V × R!" },
      { text: "3 A", isCorrect: true, hint: "Spot on! Using I = V / R = 12V / 4Ω, the current is exactly 3 Amperes." },
      { text: "0.33 A", isCorrect: false, hint: "Notice the numerator: V goes on top (12 / 4 = 3)." },
      { text: "8 A", isCorrect: false, hint: "Check your division: 12 divided by 4 equals 3." }
    ]
  };

  const handleWarmupAnswer = (optionIndex) => {
    const opt = dailyQuestion.options[optionIndex];
    const newState = { answered: true, selected: optionIndex, isCorrect: opt.isCorrect };
    setDailyWarmupState(newState);
    try {
      localStorage.setItem('onebuk_daily_warmup_' + dateKey, JSON.stringify(newState));
    } catch (_) {}
  };

  const handleWarmupRetry = () => {
    setDailyWarmupState({ answered: false, selected: null, isCorrect: false });
    try {
      localStorage.removeItem('onebuk_daily_warmup_' + dateKey);
    } catch (_) {}
  };

  const topSuggestion = suggestionResult.suggestions?.[0];

  return (
    <div style={{
      maxWidth: '1080px',
      margin: '0 auto',
      padding: '2.5rem 1.5rem 5rem 1.5rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '2.5rem'
    }}>
      {/* 1. Welcoming Header & Tactile Status Bar */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
        <div>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--ob-text-muted)', textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '4px' }}>
            {todayStr}
          </div>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0, letterSpacing: '-0.5px' }}>
            {getGreeting()}, <span style={{ color: 'var(--ob-accent-primary)' }}>{studentName}</span>
          </h1>
          <p style={{ fontSize: '1rem', color: 'var(--ob-text-secondary)', marginTop: '6px', margin: 0 }}>
            Your learning trajectory is evolving smoothly. <strong style={{ color: 'var(--ob-accent-primary)' }}>{currentCompanion.name}</strong> ({currentCompanion.title}) is here to guide your discovery today.
          </p>
          {/* Subtle Encouraging Micro-Copy */}
          <div style={{
            fontSize: '0.85rem',
            color: 'var(--ob-status-mastered)',
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            marginTop: '6px',
            fontWeight: 600
          }}>
            <span>✨ You're only 16% away from complete mastery of Electric Circuits! 6 of 8 concepts locked in.</span>
          </div>
        </div>

        {/* Fantasy Companion Selector (Dragon Lumi, Sprite Pip, Lego Brickley) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--ob-text-muted)', textTransform: 'uppercase', letterSpacing: '0.8px' }}>
            Companion:
          </span>
          {[
            { id: 'dragon', label: '🐉 Lumi', desc: 'Celestial Dragon' },
            { id: 'peter_pan', label: '🧚 Pip', desc: 'Peter Pan Sprite' },
            { id: 'lego', label: '🧱 Brickley', desc: 'Lego Scholar' }
          ].map((item) => {
            const isSelected = selectedChar === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleSelectChar(item.id)}
                className={`ob-pill-widget ${isSelected ? 'ob-pill-cyan' : ''}`}
                style={{
                  cursor: 'pointer',
                  padding: '5px 12px',
                  fontSize: '0.8rem',
                  background: isSelected ? undefined : 'rgba(255, 255, 255, 0.04)',
                  border: isSelected ? undefined : '1px solid rgba(255, 255, 255, 0.1)',
                  color: isSelected ? undefined : 'var(--ob-text-secondary)',
                  transition: 'all 0.2s ease'
                }}
                title={item.desc}
              >
                <span>{item.label}</span>
                {isSelected && <span style={{ fontSize: '0.7rem', opacity: 0.9 }}>✓</span>}
              </button>
            );
          })}
        </div>

        {/* Tactile Status Telemetry Bar with Plain-Language Tooltips */}
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
          <TactilePillWidget
            variant="amber"
            label="Streak"
            value="14 Days"
            icon={<Flame size={14} color="var(--ob-accent-warm)" />}
            showGrip={true}
            tooltip="Consecutive days completing at least one lesson or circuit experiment. High streaks protect against memory decay!"
          />
          <TactilePillWidget
            variant="magenta"
            label="Strain"
            value="32%"
            tooltip="Mental effort level on recent exercises (32%). A lower percentage means the physics concepts are becoming intuitive and easy."
          />
          <TactilePillWidget
            variant="cyan"
            label="Sync"
            value="100%"
            active={true}
            tooltip="Curriculum pacing sync (100%). Your personal discovery path matches your optimal cognitive pace."
          />
          <TactilePillWidget
            variant="emerald"
            label="Mastery"
            value="84%"
            tooltip="Proven long-term retention (84%). Verified through spaced quizzes and hands-on circuit solver checks."
          />
        </div>
      </div>

      {/* 2. Interactive Daily 1-Minute Physics Warmup (Wordle / Duolingo Style) */}
      <div className="ob-card" style={{
        padding: '1.6rem 2rem',
        background: 'var(--ob-bg-card)',
        border: '1px solid var(--ob-border-subtle)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1rem',
        position: 'relative',
        overflow: 'hidden'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: '38px',
              height: '38px',
              borderRadius: '50%',
              background: 'rgba(255, 176, 32, 0.15)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--ob-accent-warm)'
            }}>
              <Zap size={20} />
            </div>
            <div>
              <div style={{ fontSize: '0.72rem', fontWeight: 800, color: 'var(--ob-accent-warm)', textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                Daily 1-Min Warmup • {dailyQuestion.concept}
              </div>
              <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                {dailyQuestion.question}
              </div>
            </div>
          </div>
          <div style={{
            fontSize: '0.75rem',
            fontWeight: 700,
            padding: '4px 10px',
            borderRadius: 'var(--ob-radius-full)',
            background: dailyWarmupState.answered && dailyWarmupState.isCorrect ? 'rgba(46, 204, 113, 0.15)' : 'rgba(255, 176, 32, 0.12)',
            color: dailyWarmupState.answered && dailyWarmupState.isCorrect ? 'var(--ob-status-mastered)' : 'var(--ob-accent-warm)',
            border: dailyWarmupState.answered && dailyWarmupState.isCorrect ? '1px solid rgba(46, 204, 113, 0.3)' : '1px solid rgba(255, 176, 32, 0.25)'
          }}>
            {dailyWarmupState.answered && dailyWarmupState.isCorrect ? '✓ Completed for Today (+20 XP)' : '🔥 +1 Day Streak Boost'}
          </div>
        </div>

        {/* Options Grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '10px',
          marginTop: '0.2rem'
        }}>
          {dailyQuestion.options.map((opt, idx) => {
            const isSelected = dailyWarmupState.selected === idx;
            let bg = 'rgba(255, 255, 255, 0.03)';
            let borderColor = 'var(--ob-border-subtle)';
            let textColor = 'var(--ob-text-primary)';

            if (dailyWarmupState.answered) {
              if (opt.isCorrect) {
                bg = 'rgba(46, 204, 113, 0.15)';
                borderColor = 'var(--ob-status-mastered)';
                textColor = 'var(--ob-status-mastered)';
              } else if (isSelected && !opt.isCorrect) {
                bg = 'rgba(255, 92, 92, 0.15)';
                borderColor = 'var(--ob-status-attention)';
                textColor = 'var(--ob-status-attention)';
              }
            }

            return (
              <button
                key={idx}
                disabled={dailyWarmupState.answered && dailyWarmupState.isCorrect}
                onClick={() => handleWarmupAnswer(idx)}
                style={{
                  background: bg,
                  border: `1px solid ${borderColor}`,
                  borderRadius: 'var(--ob-radius-md)',
                  padding: '12px 16px',
                  color: textColor,
                  fontSize: '0.92rem',
                  fontWeight: 600,
                  cursor: (dailyWarmupState.answered && dailyWarmupState.isCorrect) ? 'default' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  transition: 'all 0.2s ease',
                  textAlign: 'left'
                }}
              >
                <span>{opt.text}</span>
                {dailyWarmupState.answered && opt.isCorrect && <span style={{ color: 'var(--ob-status-mastered)' }}>✓</span>}
                {dailyWarmupState.answered && isSelected && !opt.isCorrect && <span style={{ color: 'var(--ob-status-attention)' }}>✕</span>}
              </button>
            );
          })}
        </div>

        {/* Feedback / Explanation Box */}
        {dailyWarmupState.answered && (
          <div style={{
            marginTop: '0.2rem',
            padding: '10px 14px',
            borderRadius: 'var(--ob-radius-sm)',
            background: dailyWarmupState.isCorrect ? 'rgba(46, 204, 113, 0.1)' : 'rgba(255, 92, 92, 0.1)',
            border: `1px solid ${dailyWarmupState.isCorrect ? 'rgba(46, 204, 113, 0.3)' : 'rgba(255, 92, 92, 0.3)'}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '10px'
          }}>
            <div style={{ fontSize: '0.85rem', color: dailyWarmupState.isCorrect ? 'var(--ob-status-mastered)' : 'var(--ob-status-attention)' }}>
              {dailyQuestion.options[dailyWarmupState.selected]?.hint}
            </div>
            {!dailyWarmupState.isCorrect && (
              <button
                onClick={handleWarmupRetry}
                style={{
                  background: 'none',
                  border: '1px solid var(--ob-status-attention)',
                  color: 'var(--ob-status-attention)',
                  borderRadius: 'var(--ob-radius-full)',
                  padding: '4px 10px',
                  fontSize: '0.75rem',
                  cursor: 'pointer',
                  fontWeight: 600
                }}
              >
                Try Again
              </button>
            )}
          </div>
        )}
      </div>

      {/* 3. Hero "Continue Your Journey" Stage with Volt Mascot (From Reference Images 2 & 3) */}
      <div className="ob-liquid-glass" style={{
        padding: '2.5rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '2rem'
      }}>
        <div style={{
          display: 'grid',
          gridTemplateColumns: '1.5fr minmax(240px, 1fr)',
          alignItems: 'center',
          gap: '2rem'
        }}>
          {/* Journey Narrative & Action */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <span className="ob-badge" style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', border: '1px solid rgba(56, 189, 248, 0.3)', marginBottom: '0.8rem' }}>
                <Sparkles size={12} /> Continue Your Journey
              </span>
              <h2 style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: '0 0 0.5rem 0', lineHeight: 1.2 }}>
                {activeTask ? (activeTask.task_id === 'SIM_EC_05_01' ? "Ohm's Law & Circuit Investigation" : activeTask.task_id) : "Electric Circuits & Potential Difference"}
              </h2>
              <p style={{ fontSize: '0.98rem', color: 'var(--ob-text-secondary)', margin: 0, maxWidth: '580px', lineHeight: 1.6 }}>
                {activeTask ?
                  "Investigate how current behaves across series and parallel components using empirical prediction and live measurement." :
                  "Explore how electric pressure pushes charge through conductors and test Ohm's relationship in the virtual laboratory."}
              </p>
            </div>

            <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginTop: '0.5rem', flexWrap: 'wrap' }}>
              <button
                onClick={() => navigate(activeTask ? `/simulate/${activeTask.task_id?.split('_')?.[1] || 'EC_05'}` : '/learn/EC_05')}
                className="ob-btn-primary"
                style={{ padding: '0.9rem 2rem', fontSize: '1rem' }}
              >
                <span>{activeTask ? 'Resume Investigation' : 'Continue Learning'}</span>
                <ArrowRight size={18} />
              </button>

              <button
                onClick={() => navigate('/simulate/EC_05')}
                className="ob-btn-secondary"
                style={{ padding: '0.9rem 1.6rem', fontSize: '0.92rem' }}
              >
                <Cpu size={16} color="#38bdf8" />
                <span>Sandbox Lab</span>
              </button>

              <button
                onClick={() => navigate('/brainmap')}
                className="ob-btn-secondary"
                style={{ padding: '0.9rem 1.6rem', fontSize: '0.92rem' }}
              >
                <Network size={16} color="#1fdb96" />
                <span>Brain Map</span>
              </button>
            </div>
          </div>

          {/* Fantasy Companion 3D Hero Stage */}
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
            <VoltMascot
              character={selectedChar}
              variant="3d"
              size="hero"
              speechBubble={currentCompanion.bubble}
              onClick={() => navigate('/learn/EC_05')}
            />
          </div>
        </div>

        {/* 4-Step Empirical Workflow Progress Indicator */}
        <div style={{
          padding: '1.2rem',
          background: 'rgba(255, 255, 255, 0.02)',
          borderRadius: 'var(--ob-radius-md)',
          border: '1px solid var(--ob-border-subtle)',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.8rem'
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--ob-text-muted)', fontWeight: 600 }}>
            <span>Scientific Investigation Progress</span>
            <span style={{ color: '#38bdf8', fontWeight: 700 }}>
              {activeTask ? `${Math.round(activeTask.progress_pct)}% Complete` : 'Ready to Start'}
            </span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
            {[
              { num: 1, name: 'Hypothesis', desc: 'Predict behavior' },
              { num: 2, name: 'Build', desc: 'Assemble circuit' },
              { num: 3, name: 'Measure', desc: 'Multimeter probe' },
              { num: 4, name: 'Reflect', desc: 'Verify conclusion' }
            ].map((st) => {
              const currentStep = activeTask?.current_step || 1;
              const isDone = activeTask && (currentStep > st.num || activeTask.state === 'COMPLETED');
              const isCurrent = activeTask && currentStep === st.num && activeTask.state !== 'COMPLETED';

              return (
                <div key={st.num} style={{
                  padding: '8px 10px',
                  borderRadius: 'var(--ob-radius-sm)',
                  background: isDone ? 'rgba(16, 185, 129, 0.1)' : isCurrent ? 'rgba(56, 189, 248, 0.12)' : 'rgba(255, 255, 255, 0.02)',
                  border: isDone ? '1px solid rgba(16, 185, 129, 0.25)' : isCurrent ? '1px solid rgba(56, 189, 248, 0.35)' : '1px solid var(--ob-border-subtle)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}>
                  <div style={{
                    width: '18px',
                    height: '18px',
                    borderRadius: '50%',
                    background: isDone ? '#10b981' : isCurrent ? '#38bdf8' : 'rgba(255,255,255,0.1)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '0.65rem',
                    fontWeight: 800,
                    color: '#000',
                    flexShrink: 0
                  }}>
                    {isDone ? '✓' : st.num}
                  </div>
                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontSize: '0.8rem', fontWeight: 700, color: isDone ? '#34d399' : isCurrent ? '#38bdf8' : 'var(--ob-text-secondary)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {st.name}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* 4. "Today's Next Step" & Circuit Challenge (From SuggestionEngine) */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.5rem' }}>
        {topSuggestion && (
          <div className="ob-card ob-card-interactive" onClick={() => {
            if (topSuggestion.action_payload?.mode === 'SIMULATION' || topSuggestion.suggestion_type === 'CIRCUIT_CHALLENGE') {
              navigate(`/simulate/${topSuggestion.target_concept_id}`);
            } else {
              navigate(`/learn/${topSuggestion.target_concept_id}`);
            }
          }} style={{ padding: '1.8rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
            <div>
              <span className="ob-badge" style={{ background: 'rgba(245, 158, 11, 0.12)', color: '#fbbf24', border: '1px solid rgba(245, 158, 11, 0.25)', marginBottom: '0.8rem' }}>
                ⚡ Recommended Next Step
              </span>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: '0 0 0.4rem 0' }}>
                {topSuggestion.title}
              </h3>
              <p style={{ fontSize: '0.88rem', color: 'var(--ob-text-secondary)', lineHeight: 1.5, margin: 0 }}>
                {topSuggestion.description}
              </p>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--ob-accent-primary)', fontSize: '0.85rem', fontWeight: 700 }}>
              <span>Start Challenge</span>
              <ArrowRight size={16} />
            </div>
          </div>
        )}

        {/* Quick Lab Sandbox Entry */}
        <div className="ob-card ob-card-interactive" onClick={() => navigate('/simulate/EC_05')} style={{ padding: '1.8rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
          <div>
            <span className="ob-badge" style={{ background: 'rgba(168, 85, 247, 0.12)', color: '#c084fc', border: '1px solid rgba(168, 85, 247, 0.25)', marginBottom: '0.8rem' }}>
              🔬 Tactile Circuit Lab
            </span>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: '0 0 0.4rem 0' }}>
              Free Experimentation Lab
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--ob-text-secondary)', lineHeight: 1.5, margin: 0 }}>
              Adjust voltages, swap resistors, toggle switches, and measure circuit behavior with the live multimeter.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#c084fc', fontSize: '0.85rem', fontWeight: 700 }}>
            <span>Open Circuit Lab</span>
            <ArrowRight size={16} />
          </div>
        </div>

        {/* Bespoke D3 Brain Map Entry */}
        <div className="ob-card ob-card-interactive" onClick={() => navigate('/brainmap')} style={{ padding: '1.8rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '1rem' }}>
          <div>
            <span className="ob-badge" style={{ background: 'rgba(31, 219, 150, 0.12)', color: '#1fdb96', border: '1px solid rgba(31, 219, 150, 0.25)', marginBottom: '0.8rem' }}>
              🧠 Neural Knowledge Graph
            </span>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: '0 0 0.4rem 0' }}>
              Interactive Brain Map
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--ob-text-secondary)', lineHeight: 1.5, margin: 0 }}>
              Explore the full D3 force-directed neural constellation, topological dependencies, and active frontier.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: '#1fdb96', fontSize: '0.85rem', fontWeight: 700 }}>
            <span>Launch Brain Map</span>
            <ArrowRight size={16} />
          </div>
        </div>
      </div>

      {/* 5. "Your Learning is Evolving" (Concepts Horizon) */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
            Your Learning Horizon
          </h3>
          <Link to="/brainmap" style={{ fontSize: '0.85rem', color: 'var(--ob-accent-primary)', textDecoration: 'none', fontWeight: 600 }}>
            View Full Constellation →
          </Link>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
          {concepts.map(c => {
            const mastery = Math.round((c.mastery || c.readiness || 0) * 100);
            const isMastered = mastery >= 80;
            const isGrowing = mastery >= 30 && mastery < 80;

            return (
              <div
                key={c.id}
                className="ob-card ob-card-interactive"
                onClick={() => navigate(`/learn/${c.id}`)}
                style={{ padding: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.8rem' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 800, color: 'var(--ob-text-muted)' }}>{c.id}</span>
                  <span className="ob-badge" style={{
                    background: isMastered ? 'rgba(16, 185, 129, 0.12)' : isGrowing ? 'rgba(245, 158, 11, 0.12)' : 'rgba(56, 189, 248, 0.12)',
                    color: isMastered ? '#34d399' : isGrowing ? '#fbbf24' : '#38bdf8',
                    border: 'none',
                    padding: '2px 8px',
                    fontSize: '0.7rem'
                  }}>
                    {isMastered ? '● Mastered' : isGrowing ? '◐ Growing' : '○ Ready'}
                  </span>
                </div>

                <div>
                  <div style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--ob-text-primary)', marginBottom: '4px' }}>
                    {c.label || c.id}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--ob-text-muted)' }}>
                    {c.topic || 'Class 10 Physics'}
                  </div>
                </div>

                <div style={{ marginTop: 'auto', paddingTop: '0.4rem' }}>
                  <div style={{ height: '4px', background: 'rgba(255,255,255,0.05)', borderRadius: '2px', overflow: 'hidden' }}>
                    <div style={{
                      width: `${mastery}%`,
                      height: '100%',
                      background: isMastered ? '#10b981' : isGrowing ? '#f59e0b' : '#38bdf8',
                      borderRadius: '2px'
                    }} />
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', color: 'var(--ob-text-muted)', marginTop: '4px' }}>
                    <span>Mastery</span>
                    <span style={{ fontWeight: 700, color: 'var(--ob-text-primary)' }}>{mastery}%</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
