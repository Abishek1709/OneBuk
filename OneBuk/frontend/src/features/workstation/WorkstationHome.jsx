import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, Sparkles, Cpu, BookOpen, Clock, CheckCircle2, Circle, AlertCircle, Flame } from 'lucide-react';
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
            Your learning trajectory is evolving smoothly. <strong style={{ color: '#38bdf8' }}>{currentCompanion.name}</strong> ({currentCompanion.title}) is here to guide your discovery today.
          </p>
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

        {/* Tactile Status Telemetry Bar (Synthesized from Reference Image 1 & 2) */}
        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', alignItems: 'center' }}>
          <TactilePillWidget
            variant="amber"
            label="Streak"
            value="14 Days"
            icon={<Flame size={14} color="#f59e0b" />}
            showGrip={true}
          />
          <TactilePillWidget
            variant="magenta"
            label="Strain"
            value="32%"
          />
          <TactilePillWidget
            variant="cyan"
            label="Sync"
            value="100%"
            active={true}
          />
          <TactilePillWidget
            variant="emerald"
            label="Mastery"
            value="84%"
          />
        </div>
      </div>

      {/* 2. Spaced Retrieval Warmup Banner (if due) */}
      {dueWarmup && (
        <div className="ob-card" style={{
          padding: '1.4rem 1.8rem',
          background: 'linear-gradient(135deg, rgba(245, 158, 11, 0.12) 0%, rgba(17, 24, 39, 0.9) 100%)',
          borderColor: 'rgba(245, 158, 11, 0.3)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '1.5rem',
          flexWrap: 'wrap'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <div style={{
              width: '44px',
              height: '44px',
              borderRadius: '50%',
              background: 'rgba(245, 158, 11, 0.2)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '1.2rem',
              color: '#fbbf24'
            }}>
              <Clock size={22} />
            </div>
            <div>
              <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#fbbf24', textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                Memory Refresh Recommended
              </div>
              <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                Quick 1-Minute Spaced Warmup
              </div>
              <p style={{ fontSize: '0.85rem', color: 'var(--ob-text-secondary)', margin: '2px 0 0 0' }}>
                A brief retrieval check helps prevent memory decay and solidifies your foundation.
              </p>
            </div>
          </div>
          <button
            onClick={() => navigate(`/learn/${dueWarmup.concept_id || 'EC_01'}`)}
            className="ob-btn-primary"
            style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }}
          >
            Start 1-Min Warmup
          </button>
        </div>
      )}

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
      <div style={{ display: 'grid', gridTemplateColumns: topSuggestion ? '1.4fr 1fr' : '1fr', gap: '1.5rem' }}>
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
      </div>

      {/* 5. "Your Learning is Evolving" (Concepts Horizon) */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
            Your Learning Horizon
          </h3>
          <Link to="/graph" style={{ fontSize: '0.85rem', color: 'var(--ob-accent-primary)', textDecoration: 'none', fontWeight: 600 }}>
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
