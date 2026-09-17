import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import ChatInterface from '../components/ChatInterface';
import SuggestionPills from '../components/SuggestionPills';
import TaskProgressBanner from '../components/TaskProgressBanner';

const LearningPage = () => {
  const { conceptId } = useParams();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const [sessionId, setSessionId] = useState(null);
  const [conceptDetails, setConceptDetails] = useState(null);
  const [sessionStarted, setSessionStarted] = useState(false);
  const [status, setStatus] = useState({ 
    narrative: '', 
    readiness: 0, 
    active_misconceptions: [],
    last_signals: {},
    current_mood: '',
    learner_dna: {}
  });
  const [showMoodModal, setShowMoodModal] = useState(false);
  const [isSubmittingMood, setIsSubmittingMood] = useState(false);

  useEffect(() => {
    const fetchConcept = async () => {
      try {
        const res = await axios.get(`/api/graph/node/${conceptId}`);
        setConceptDetails(res.data);
      } catch (err) {
        console.error("Failed to fetch concept details:", err);
      }
    };
    fetchConcept();
  }, [conceptId]);

  const handleStartSession = async (agentType = "discovery") => {
    try {
      const res = await axios.post('/api/chat/session/start', 
        { concept_id: conceptId, agent: agentType }
      );
      setSessionId(res.data.session_id);
      setSessionStarted(true);
    } catch (err) {
      console.error("Failed to start session:", err);
    }
  };

  useEffect(() => {
    if (!sessionId) return;
    
    const fetchStatus = async () => {
      try {
        const res = await axios.get(`/api/chat/session/${sessionId}/status`);
        setStatus(res.data);
        
        // Show mood modal only if current_mood is completely empty
        if (!res.data.current_mood) {
          setShowMoodModal(true);
        } else {
          setShowMoodModal(false);
        }
      } catch (e) {}
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 4000); // Poll for real-time DNA/signals evolution
    return () => clearInterval(interval);
  }, [sessionId]);

  const selectMood = async (mood) => {
    if (isSubmittingMood || !sessionId) return;
    setIsSubmittingMood(true);
    try {
      await axios.post(`/api/chat/session/${sessionId}/mood`, { mood });
      setStatus(prev => ({ ...prev, current_mood: mood }));
      setShowMoodModal(false);
    } catch (err) {
      console.error("Failed to set mood:", err);
    } finally {
      setIsSubmittingMood(false);
    }
  };

  // Extract learner DNA traits
  const dna = status.learner_dna || {};
  const verbal = dna.verbal_analytical || 0.5;
  const curiosity = dna.curiosity_score || 0.5;
  const speed = dna.intuitive_speed || 0.5;

  const getPrimaryDnaTrait = () => {
    if (verbal > 0.7) return { title: "Verbal Analyst", desc: "You synthesize knowledge through structured reasoning & explanations." };
    if (curiosity > 0.7) return { title: "Socratic Inquirer", desc: "You learn through deep questioning and challenge reasoning." };
    if (speed > 0.7) return { title: "Intuitive Leaper", desc: "You make quick connections and move rapidly through concepts." };
    return { title: "Active Explorer", desc: "Formulating your cognitive DNA profile..." };
  };

  const trait = getPrimaryDnaTrait();

  return (
    <div className="learning-layout" style={{ height: 'calc(100vh - 64px)', background: '#07090f', color: '#eef2ff', position: 'relative', overflow: 'hidden' }}>
      
      {/* 1. MOOD CHECK-IN OVERLAY */}
      {showMoodModal && (
        <div style={{ position: 'absolute', inset: 0, background: 'rgba(5, 10, 20, 0.92)', backdropFilter: 'blur(16px)', zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div className="glass-panel" style={{ background: '#151c2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '24px', padding: '3rem 2.5rem', maxWidth: '440px', width: '90%', textAlign: 'center', boxShadow: '0 40px 80px rgba(0,0,0,0.6)' }}>
            <div style={{ fontSize: '2rem', marginBottom: '1rem' }}>👋</div>
            <h2 style={{ fontSize: '1.5rem', fontWeight: 800, marginBottom: '0.6rem' }}>How are we feeling today?</h2>
            <p style={{ fontSize: '0.85rem', color: '#7c8fba', marginBottom: '2.5rem' }}>Gemma adjusts its teaching behavior to suit your state.</p>
            
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px' }}>
              <button 
                onClick={() => selectMood('frustrated')}
                style={{ flex: 1, padding: '16px 10px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '16px', color: '#fff', cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', transition: 'all 0.2s' }}
                onMouseEnter={(e) => e.currentTarget.style.borderColor = '#c084fc'}
                onMouseLeave={(e) => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'}
              >
                <span style={{ fontSize: '1.6rem' }}>😤</span>
                <span style={{ fontSize: '0.8rem', fontWeight: 700 }}>Frustrated</span>
              </button>

              <button 
                onClick={() => selectMood('okay')}
                style={{ flex: 1, padding: '16px 10px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '16px', color: '#fff', cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', transition: 'all 0.2s' }}
                onMouseEnter={(e) => e.currentTarget.style.borderColor = '#fbbf24'}
                onMouseLeave={(e) => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'}
              >
                <span style={{ fontSize: '1.6rem' }}>😐</span>
                <span style={{ fontSize: '0.8rem', fontWeight: 700 }}>Okay</span>
              </button>

              <button 
                onClick={() => selectMood('ready')}
                style={{ flex: 1, padding: '16px 10px', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '16px', color: '#fff', cursor: 'pointer', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', transition: 'all 0.2s' }}
                onMouseEnter={(e) => e.currentTarget.style.borderColor = '#10b981'}
                onMouseLeave={(e) => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'}
              >
                <span style={{ fontSize: '1.6rem' }}>😊</span>
                <span style={{ fontSize: '0.8rem', fontWeight: 700 }}>Ready</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Left: Dynamic DNA Profile & Mastery Dashboard Portal */}
      <div style={{ padding: '2.5rem', overflowY: 'auto', background: 'radial-gradient(circle at 10% 10%, #0e1628 0%, #060913 100%)', display: 'flex', flexDirection: 'column', gap: '2rem', borderRight: '1px solid rgba(255,255,255,0.05)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%' }}>
          <button 
            onClick={() => navigate('/graph')} 
            style={{ background: 'none', border: 'none', color: '#4d9eff', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.9rem', fontWeight: 600, transition: 'color 0.2s' }}
            onMouseEnter={(e) => e.currentTarget.style.color = 'var(--accent-neon)'}
            onMouseLeave={(e) => e.currentTarget.style.color = '#4d9eff'}
          >
            ← Back to Brain Map
          </button>
          <button
            onClick={() => navigate(`/simulate/${conceptId}`)}
            style={{
              background: 'rgba(56, 189, 248, 0.1)',
              border: '1px solid rgba(56, 189, 248, 0.3)',
              borderRadius: '12px',
              padding: '6px 14px',
              color: '#38bdf8',
              fontSize: '0.8rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '0.35rem'
            }}
          >
            <span>⚡</span> Circuit Lab
          </button>
        </div>

        <div>
          <h1 style={{ fontSize: '2.2rem', marginBottom: '0.3rem', fontWeight: 800, background: 'linear-gradient(to right, #ffffff, #94a3b8)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            {conceptId.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
          </h1>
          <p style={{ color: '#64748b', fontSize: '0.85rem', letterSpacing: '0.5px' }}>Cognitive DNA Profile & Live Tracking</p>
        </div>

        {/* Phase 6 Intelligence: Suggestions & Task Engine */}
        <SuggestionPills studentId={studentId} currentConceptId={conceptId} />
        <TaskProgressBanner studentId={studentId} conceptId={conceptId} />

        {/* 🧬 DYNAMIC COGNITIVE DNA PORTAL */}
        <div className="glass-panel" style={{ padding: '2rem', border: '1px solid rgba(77, 158, 255, 0.15)', borderRadius: '24px', background: 'rgba(15, 23, 42, 0.65)', backdropFilter: 'blur(20px)', boxShadow: '0 20px 40px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.05)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem' }}>
            <h3 style={{ color: '#4d9eff', fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1.5px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span style={{ animation: 'pulse 2s infinite' }}>🧬</span> Learner Cognitive DNA
            </h3>
            <span style={{ fontSize: '0.65rem', padding: '4px 10px', borderRadius: '20px', background: 'rgba(77, 158, 255, 0.1)', color: '#4d9eff', border: '1px solid rgba(77, 158, 255, 0.2)', textTransform: 'uppercase', fontWeight: 700 }}>Evolving Portal</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem', padding: '1rem', background: 'rgba(255,255,255,0.02)', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.03)' }}>
            <div style={{ fontSize: '2rem' }}>
              {trait.title === "Verbal Analyst" ? "🧠" : trait.title === "Socratic Inquirer" ? "⚡" : trait.title === "Intuitive Leaper" ? "🚀" : "🛸"}
            </div>
            <div>
              <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#f8fafc' }}>{trait.title}</div>
              <p style={{ color: '#94a3b8', fontSize: '0.78rem', margin: '4px 0 0 0', lineHeight: 1.4 }}>
                {trait.desc}
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {[
              { label: 'Analytical Reasoning', val: verbal, color: 'linear-gradient(90deg, #a855f7, #c084fc)', icon: '📐' },
              { label: 'Socratic Curiosity', val: curiosity, color: 'linear-gradient(90deg, #f59e0b, #fbbf24)', icon: '💡' },
              { label: 'Intuitive Processing', val: speed, color: 'linear-gradient(90deg, #10b981, #34d399)', icon: '⚡' }
            ].map(item => (
              <div key={item.label} style={{ padding: '0.5rem 0' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px', fontWeight: 600 }}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}><span>{item.icon}</span> {item.label}</span>
                  <span style={{ color: '#f8fafc', fontWeight: 700 }}>{Math.round(item.val * 100)}%</span>
                </div>
                <div style={{ height: '8px', background: 'rgba(255,255,255,0.04)', borderRadius: '6px', overflow: 'hidden', border: '1px solid rgba(255,255,255,0.03)' }}>
                  <div style={{ width: `${item.val * 100}%`, height: '100%', background: item.color, borderRadius: '6px', transition: 'width 1s cubic-bezier(0.4, 0, 0.2, 1)' }}></div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 🔑 DYNAMIC TOPIC KEYWORDS TARGETS */}
        {sessionId && dna.keywords && Object.keys(dna.keywords).length > 0 && (
          <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(139, 92, 246, 0.2)', borderRadius: '20px', background: 'rgba(139, 92, 246, 0.03)' }}>
            <h3 style={{ color: '#8b5cf6', fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
              🔑 Concept Keywords Tracker
            </h3>
            <p style={{ fontSize: '0.75rem', color: '#94a3b8', margin: '0 0 1rem 0', lineHeight: 1.4 }}>
              Discuss these core textbook concepts with Nova to unlock higher mastery levels.
            </p>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {Object.entries(dna.keywords).map(([kw, status]) => (
                <div
                  key={kw}
                  style={{
                    padding: '6px 12px',
                    borderRadius: '20px',
                    fontSize: '0.78rem',
                    fontWeight: 700,
                    border: status ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(255,255,255,0.06)',
                    background: status ? 'rgba(16, 185, 129, 0.12)' : 'rgba(255,255,255,0.02)',
                    color: status ? '#34d399' : '#94a3b8',
                    transition: 'all 0.3s ease',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <span>{status ? '✅' : '🔒'}</span>
                  <span>{kw}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 📊 COGNITIVE REAL-TIME TRACKING SIGNALS */}
        {sessionId && (
          <div className="glass-panel" style={{ padding: '1.5rem', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '20px', background: 'rgba(15, 23, 42, 0.3)' }}>
            <h3 style={{ color: '#94a3b8', fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', marginBottom: '1.2rem' }}>
              📡 Live Cognitive State Metrics
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              {[
                { label: 'Confidence', val: status.last_signals?.confidence ?? 0.5, color: '#3b82f6' },
                { label: 'Competence', val: status.last_signals?.competence ?? 0.5, color: '#10b981' },
                { label: 'Cognitive Load', val: status.last_signals?.cognitive_load ?? 0.5, color: '#f59e0b' },
                { label: 'Fatigue', val: status.last_signals?.fatigue ?? 0.0, color: '#ef4444' }
              ].map(sig => (
                <div key={sig.label} style={{ background: 'rgba(255,255,255,0.02)', padding: '0.8rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.03)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#64748b', marginBottom: '4px', fontWeight: 600 }}>{sig.label}</div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '1rem', fontWeight: 800, color: '#f8fafc' }}>{Math.round(sig.val * 100)}%</span>
                    <div style={{ flex: 1, height: '4px', background: 'rgba(255,255,255,0.05)', borderRadius: '2px', overflow: 'hidden' }}>
                      <div style={{ width: `${sig.val * 100}%`, height: '100%', background: sig.color, transition: 'width 0.5s ease' }}></div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Cognitive Summary logs */}
        <div className="glass-panel" style={{ padding: '1.5rem', borderRadius: '20px', background: 'rgba(15, 23, 42, 0.4)', border: '1px solid rgba(255,255,255,0.03)' }}>
          <h4 style={{ fontSize: '0.7rem', color: '#64748b', marginBottom: '0.8rem', textTransform: 'uppercase', letterSpacing: '1px', fontWeight: 700 }}>Nova's Observation Narrative</h4>
          <p style={{ fontStyle: 'italic', color: '#cbd5e1', lineHeight: 1.6, fontSize: '0.85rem', margin: 0 }}>
            {status.narrative || "Nova is observing your responses to build a detailed learning footprint..."}
          </p>
        </div>

        {/* Stats Grid */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.2rem' }}>
          <div className="glass-panel" style={{ padding: '1.5rem', background: 'rgba(15, 23, 42, 0.4)', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.03)' }}>
            <h4 style={{ fontSize: '0.7rem', color: '#64748b', marginBottom: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.5px', fontWeight: 700 }}>Concept Mastery</h4>
            <div style={{ height: '6px', background: 'rgba(255,255,255,0.05)', borderRadius: '3px', overflow: 'hidden', marginBottom: '0.5rem' }}>
              <div style={{ width: `${status.readiness * 100}%`, height: '100%', background: '#10b981', transition: 'width 1s ease' }}></div>
            </div>
            <span style={{ fontSize: '1.25rem', fontWeight: 800, color: '#f8fafc' }}>{Math.round(status.readiness * 100)}%</span>
          </div>

          <div className="glass-panel" style={{ padding: '1.5rem', background: 'rgba(15, 23, 42, 0.4)', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.03)' }}>
            <h4 style={{ fontSize: '0.7rem', color: '#64748b', marginBottom: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.5px', fontWeight: 700 }}>Misconceptions</h4>
            <span style={{ fontSize: '1.25rem', fontWeight: 800, color: status.active_misconceptions.length > 0 ? '#ef4444' : '#10b981' }}>
              {status.active_misconceptions.length} Detected
            </span>
          </div>
        </div>

        {status.active_misconceptions.length > 0 && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {status.active_misconceptions.map((m, i) => (
              <div key={i} style={{ color: '#ef4444', fontSize: '0.8rem', display: 'flex', gap: '0.5rem', padding: '0.6rem 0.8rem', background: 'rgba(239, 68, 68, 0.05)', borderRadius: '8px', border: '1px solid rgba(239, 68, 68, 0.15)', fontWeight: 600 }}>
                <span>⚠️</span> <span>{m}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Right: Socratic Chat Interface OR Concept Briefing */}
      <div style={{ borderLeft: '1px solid var(--glass-border)', background: '#0e1220', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
        {sessionStarted && sessionId ? (
          <ChatInterface sessionId={sessionId} conceptId={conceptId} signals={status.last_signals} mood={status.current_mood} />
        ) : (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflowY: 'auto', background: '#0c0c14' }}>
            <div style={{ padding: '3.5rem 3rem', display: 'flex', flexDirection: 'column', gap: '2.5rem', flex: 1 }}>
              {conceptDetails ? (
                <>
                  <div>
                    <div style={{ color: 'var(--accent-neon)', fontSize: '0.85rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '2px', marginBottom: '0.6rem' }}>
                      📚 CONCEPT BRIEFING & STUDY PREPARATION
                    </div>
                    <h2 style={{ fontSize: '2.4rem', fontWeight: 800, lineHeight: 1.15, color: '#fff' }}>
                      {conceptDetails.label}
                    </h2>
                  </div>

                  <div className="glass-panel" style={{ padding: '2rem', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '16px', background: 'rgba(255,255,255,0.01)' }}>
                    <h4 style={{ fontSize: '0.72rem', color: '#64748b', textTransform: 'uppercase', marginBottom: '0.8rem', letterSpacing: '1px', fontWeight: 700 }}>
                      Scientific Explanation
                    </h4>
                    <p style={{ color: '#eef2ff', lineHeight: 1.65, fontSize: '1.05rem', margin: 0 }}>
                      {conceptDetails.description || conceptDetails.topic || "This topic covers foundational principles of physics. Prepare to discuss scientific formulas, qualitative concepts, and practical experiment scenarios."}
                    </p>
                  </div>

                  {conceptDetails.key_formula && (
                    <div className="glass-panel" style={{ padding: '2rem', border: '1px solid rgba(139, 92, 246, 0.2)', borderRadius: '16px', background: 'rgba(139, 92, 246, 0.03)' }}>
                      <h4 style={{ fontSize: '0.72rem', color: '#8b5cf6', textTransform: 'uppercase', marginBottom: '0.8rem', letterSpacing: '1px', fontWeight: 700 }}>
                        Core Formula & Equation
                      </h4>
                      <div style={{ fontSize: '1.8rem', fontWeight: 800, color: 'var(--accent-neon)', fontFamily: 'Sora, monospace', letterSpacing: '0.5px' }}>
                        {conceptDetails.key_formula}
                      </div>
                    </div>
                  )}

                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                    <div>
                      <h5 style={{ fontSize: '0.72rem', color: '#64748b', textTransform: 'uppercase', marginBottom: '0.5rem', letterSpacing: '1px' }}>Prerequisites</h5>
                      <div style={{ fontSize: '0.9rem', color: '#eef2ff', fontWeight: 600 }}>
                        {conceptDetails.prerequisites && conceptDetails.prerequisites.length > 0 
                          ? conceptDetails.prerequisites.map(p => p.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())).join(' · ') 
                          : 'None (Direct Foundation Topic)'}
                      </div>
                    </div>
                    <div>
                      <h5 style={{ fontSize: '0.72rem', color: '#64748b', textTransform: 'uppercase', marginBottom: '0.5rem', letterSpacing: '1px' }}>Study Load Complexity</h5>
                      <div style={{ fontSize: '0.9rem', color: '#eef2ff', fontWeight: 600 }}>
                        {['', '⭐ Entry-level Baseline', '⭐⭐ Foundational Concepts', '⭐⭐⭐ Intermediate Complexity', '⭐⭐⭐⭐ Advanced Analysis', '⭐⭐⭐⭐⭐ Specialist/Expert Level'][conceptDetails.difficulty] || '⭐⭐ Foundational Concepts'}
                      </div>
                    </div>
                  </div>

                  {/* Action Buttons: Socratic Chat and Circuit Lab */}
                  <div style={{ marginTop: 'auto', paddingTop: '2rem', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem', width: '100%', maxWidth: '440px', margin: '0 auto' }}>
                    <button
                      onClick={() => handleStartSession('discovery')}
                      style={{
                        width: '100%',
                        padding: '1.1rem 2rem',
                        background: 'linear-gradient(135deg, #4d9eff 0%, #8b5cf6 50%, #c084fc 100%)',
                        border: 'none',
                        borderRadius: '16px',
                        color: '#fff',
                        fontSize: '1.05rem',
                        fontWeight: 800,
                        cursor: 'pointer',
                        transition: 'all 0.3s ease',
                        boxShadow: '0 8px 32px rgba(77, 158, 255, 0.25), 0 2px 8px rgba(139, 92, 246, 0.2)',
                        letterSpacing: '0.3px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '0.6rem',
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.transform = 'translateY(-2px) scale(1.01)';
                        e.currentTarget.style.boxShadow = '0 12px 40px rgba(77, 158, 255, 0.35), 0 4px 12px rgba(139, 92, 246, 0.3)';
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.transform = 'none';
                        e.currentTarget.style.boxShadow = '0 8px 32px rgba(77, 158, 255, 0.25), 0 2px 8px rgba(139, 92, 246, 0.2)';
                      }}
                    >
                      <span style={{ fontSize: '1.2rem' }}>⚡</span>
                      Start Learning with Nova
                    </button>

                    <button
                      onClick={() => navigate(`/simulate/${conceptId}`)}
                      style={{
                        width: '100%',
                        padding: '0.85rem 1.5rem',
                        background: 'rgba(56, 189, 248, 0.1)',
                        border: '1px solid rgba(56, 189, 248, 0.4)',
                        borderRadius: '14px',
                        color: '#38bdf8',
                        fontSize: '0.95rem',
                        fontWeight: 700,
                        cursor: 'pointer',
                        transition: 'all 0.2s ease',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '0.5rem',
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.background = 'rgba(56, 189, 248, 0.2)';
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.background = 'rgba(56, 189, 248, 0.1)';
                      }}
                    >
                      <span>🔬</span>
                      Launch Interactive Circuit Lab
                    </button>

                    <p style={{ color: '#4a5568', fontSize: '0.78rem', textAlign: 'center', maxWidth: '340px', lineHeight: 1.5, marginTop: '4px' }}>
                      Construct virtual circuits, hypothesize outcomes, and test against authoritative physics.
                    </p>
                  </div>
                </>
              ) : (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 1, color: '#555' }}>
                  Retrieving topic briefing profile...
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default LearningPage;
