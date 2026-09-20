import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, CheckCircle2, Circle, AlertCircle, Clock, Sparkles, Sliders } from 'lucide-react';
import GovernorTraceInspector from '../../components/GovernorTraceInspector';

export default function WorkstationProgress() {
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';

  const [brain, setBrain] = useState(null);
  const [concepts, setConcepts] = useState([]);
  const [activeFilter, setActiveFilter] = useState('ALL');
  const [showTraceModal, setShowTraceModal] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchProgressData = async () => {
      setLoading(true);
      try {
        const brainRes = await axios.get(`/api/v1/brain/${studentId}`).catch(() => ({
          data: {
            name: studentName,
            overall_mastery: 0.74,
            radar_5d: {
              'Intuitive Conceptual': 0.85,
              'Formal Analytical': 0.70,
              'Procedural / Circuit': 0.80,
              'Causal Reasoning': 0.65,
              'Transfer': 0.60
            },
            status_counts: { mastered: 4, learning: 3, review_due: 1, unseen: 2 }
          }
        }));
        setBrain(brainRes.data);

        const graphRes = await axios.get(`/api/graph?student_id=${studentId}`).catch(() => ({
          data: {
            nodes: [
              { id: 'EC_01', label: 'Electric Charge', topic: 'Physics', mastery: 0.95, difficulty: 1 },
              { id: 'EC_02', label: 'Electric Current', topic: 'Physics', mastery: 0.88, difficulty: 2 },
              { id: 'EC_03', label: 'Potential Difference', topic: 'Physics', mastery: 0.82, difficulty: 2 },
              { id: 'EC_04', label: 'Circuit Diagrams', topic: 'Physics', mastery: 0.80, difficulty: 2 },
              { id: 'EC_05', label: "Ohm's Law", topic: 'Physics', mastery: 0.65, difficulty: 3 },
              { id: 'EC_06', label: 'Series Resistance', topic: 'Physics', mastery: 0.50, difficulty: 3 },
              { id: 'EC_07', label: 'Parallel Resistance', topic: 'Physics', mastery: 0.35, difficulty: 4 },
              { id: 'EC_08', label: 'Heating Effect', topic: 'Physics', mastery: 0.10, difficulty: 4 }
            ]
          }
        }));
        setConcepts(graphRes.data.nodes || []);
      } catch (err) {
        console.warn('Progress fetch error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchProgressData();
  }, [studentId]);

  const radar = brain?.radar_5d || {
    'Intuitive Conceptual': 0.85,
    'Formal Analytical': 0.70,
    'Procedural / Circuit': 0.80,
    'Causal Reasoning': 0.65,
    'Transfer': 0.60
  };

  const dimensions = [
    { key: 'Intuitive Conceptual', label: 'Conceptual Principles', desc: 'Understanding physical principles & qualitative mental models', val: radar['Intuitive Conceptual'] ?? 0.8, color: '#38bdf8' },
    { key: 'Formal Analytical', label: 'Analytical & Formulas', desc: 'Solving equations, calculating resistance and current', val: radar['Formal Analytical'] ?? 0.7, color: '#818cf8' },
    { key: 'Procedural / Circuit', label: 'Laboratory & Circuit Skills', desc: 'Assembling circuits, switches, LED indicators & multimeters', val: radar['Procedural / Circuit'] ?? 0.8, color: '#10b981' },
    { key: 'Causal Reasoning', label: 'Causal Thinking', desc: 'Tracing what happens when variables change across branches', val: radar['Causal Reasoning'] ?? 0.65, color: '#f59e0b' },
    { key: 'Transfer', label: 'Real-World Transfer', desc: 'Applying principles to novel domestic appliances and challenges', val: radar['Transfer'] ?? 0.6, color: '#c084fc' }
  ];

  const filteredConcepts = concepts.filter(c => {
    const mastery = Math.round((c.mastery || 0) * 100);
    if (activeFilter === 'MASTERED') return mastery >= 80;
    if (activeFilter === 'GROWING') return mastery >= 30 && mastery < 80;
    if (activeFilter === 'READY') return mastery < 30;
    return true;
  });

  const rawMastery = brain?.overall_mastery;
  const overallMasteryPct = rawMastery !== undefined
    ? Math.round(rawMastery > 1.0 ? rawMastery : rawMastery * 100)
    : 74;

  return (
    <div style={{
      maxWidth: '1080px',
      margin: '0 auto',
      padding: '2.5rem 1.5rem 5rem 1.5rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '2.5rem'
    }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <span className="ob-badge" style={{ background: 'rgba(56, 189, 248, 0.12)', color: '#38bdf8', marginBottom: '0.6rem' }}>
            Longitudinal Cognitive Twin
          </span>
          <h1 style={{ fontSize: '2.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
            {studentName}'s Learning Constellation
          </h1>
          <p style={{ fontSize: '0.95rem', color: 'var(--ob-text-secondary)', marginTop: '4px', margin: 0 }}>
            A comprehensive picture of how your understanding is strengthening across key dimensions.
          </p>
        </div>

        {/* Teacher / Audit Inspector Mode Trigger */}
        <button
          onClick={() => setShowTraceModal(true)}
          className="ob-btn-secondary"
          style={{ padding: '8px 16px', fontSize: '0.8rem', gap: '6px' }}
        >
          <Sliders size={14} />
          <span>Audit Inspector</span>
        </button>
      </div>

      {/* 1. Overall Mastery Hero Summary */}
      <div className="ob-card" style={{
        padding: '2rem 2.5rem',
        background: 'radial-gradient(circle at 90% 10%, rgba(56, 189, 248, 0.1) 0%, rgba(17, 24, 39, 0.95) 70%)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '2rem',
        flexWrap: 'wrap'
      }}>
        <div>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px', color: '#38bdf8', marginBottom: '6px' }}>
            Overall Curricular Growth
          </div>
          <div style={{ fontSize: '2.8rem', fontWeight: 800, color: 'var(--ob-text-primary)', letterSpacing: '-1px' }}>
            {overallMasteryPct}% <span style={{ fontSize: '1rem', fontWeight: 500, color: 'var(--ob-text-secondary)' }}>Mastery Foundation</span>
          </div>
          <p style={{ fontSize: '0.9rem', color: 'var(--ob-text-secondary)', margin: '8px 0 0 0', maxWidth: '560px', lineHeight: 1.5 }}>
            You have achieved strong stability in fundamental electrical charge and current flow. Your active frontier is currently focused on parallel branch calculations.
          </p>
        </div>

        {/* Status Counters (Partition of 10 NCERT concepts + Spaced Review count) */}
        <div style={{ display: 'flex', gap: '0.9rem', flexWrap: 'wrap' }}>
          {[
            { label: 'Mastered', count: brain?.status_counts?.mastered ?? 2, color: '#10b981', sub: 'of 10 concepts' },
            { label: 'In Progress', count: brain?.status_counts?.learning ?? 1, color: '#f59e0b', sub: 'active frontier' },
            { label: 'Ready', count: brain?.status_counts?.unseen ?? 7, color: '#38bdf8', sub: 'unlocked next' },
            { label: 'Spaced Review', count: brain?.status_counts?.review_due ?? 2, color: '#fb923c', sub: 'retention alert' }
          ].map(s => (
            <div key={s.label} style={{ minWidth: '95px', textAlign: 'center', padding: '10px 12px', background: 'rgba(255,255,255,0.02)', borderRadius: 'var(--ob-radius-md)', border: '1px solid var(--ob-border-subtle)' }}>
              <div style={{ fontSize: '1.4rem', fontWeight: 800, color: s.color }}>{s.count}</div>
              <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-primary)', fontWeight: 700 }}>{s.label}</div>
              <div style={{ fontSize: '0.62rem', color: 'var(--ob-text-muted)' }}>{s.sub}</div>
            </div>
          ))}
        </div>
      </div>

      {/* 2. The 5 Dimensions of Cognitive Understanding */}
      <div>
        <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', marginBottom: '1rem' }}>
          The 5 Dimensions of Scientific Understanding
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          {dimensions.map(d => {
            const pct = Math.round(d.val * 100);
            return (
              <div key={d.key} className="ob-card" style={{ padding: '1.2rem 1.6rem', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--ob-text-primary)', marginRight: '10px' }}>
                      {d.label}
                    </span>
                    <span style={{ fontSize: '0.8rem', color: 'var(--ob-text-muted)' }}>
                      — {d.desc}
                    </span>
                  </div>
                  <span style={{ fontSize: '1.1rem', fontWeight: 800, color: d.color }}>
                    {pct}%
                  </span>
                </div>

                {/* Smooth Progress Bar */}
                <div style={{ height: '6px', background: 'rgba(255,255,255,0.05)', borderRadius: '3px', overflow: 'hidden' }}>
                  <div style={{
                    width: `${pct}%`,
                    height: '100%',
                    background: d.color,
                    borderRadius: '3px',
                    transition: 'width 0.8s cubic-bezier(0.16, 1, 0.3, 1)'
                  }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Concept Horizon with Status Filters */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem', flexWrap: 'wrap', gap: '1rem' }}>
          <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
            Curriculum Concept Horizon
          </h3>

          {/* Filter Pills */}
          <div style={{ display: 'flex', gap: '6px' }}>
            {['ALL', 'MASTERED', 'GROWING', 'READY'].map(f => (
              <button
                key={f}
                onClick={() => setActiveFilter(f)}
                style={{
                  padding: '5px 12px',
                  borderRadius: 'var(--ob-radius-full)',
                  fontSize: '0.75rem',
                  fontWeight: activeFilter === f ? 700 : 500,
                  background: activeFilter === f ? 'rgba(56, 189, 248, 0.18)' : 'rgba(255,255,255,0.03)',
                  border: activeFilter === f ? '1px solid rgba(56, 189, 248, 0.35)' : '1px solid var(--ob-border-subtle)',
                  color: activeFilter === f ? '#fff' : 'var(--ob-text-secondary)',
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                {f === 'ALL' ? 'All Concepts' : f === 'MASTERED' ? 'Mastered (80%+)' : f === 'GROWING' ? 'Growing (30-79%)' : 'Ready (<30%)'}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1rem' }}>
          {filteredConcepts.map(c => {
            const mastery = Math.round((c.mastery || 0) * 100);
            const isMastered = mastery >= 80;
            const isGrowing = mastery >= 30 && mastery < 80;

            return (
              <div
                key={c.id}
                className="ob-card ob-card-interactive"
                onClick={() => navigate(`/learn/${c.id}`)}
                style={{ padding: '1.4rem', display: 'flex', flexDirection: 'column', gap: '0.8rem' }}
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
                  <div style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--ob-text-primary)', marginBottom: '4px' }}>
                    {c.label || c.id}
                  </div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-muted)' }}>
                    NCERT Class 10 · Complexity Level {c.difficulty || 2}
                  </div>
                </div>

                <div style={{ marginTop: 'auto', paddingTop: '0.6rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--ob-text-muted)', marginBottom: '4px' }}>
                    <span>Retention / Mastery</span>
                    <span style={{ fontWeight: 700, color: 'var(--ob-text-primary)' }}>{mastery}%</span>
                  </div>
                  <div style={{ height: '4px', background: 'rgba(255,255,255,0.05)', borderRadius: '2px', overflow: 'hidden' }}>
                    <div style={{
                      width: `${mastery}%`,
                      height: '100%',
                      background: isMastered ? '#10b981' : isGrowing ? '#f59e0b' : '#38bdf8'
                    }} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Teacher / Governor Decision Trace Inspector Modal */}
      {showTraceModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(5, 8, 15, 0.85)',
          backdropFilter: 'blur(12px)',
          zIndex: 200,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1.5rem'
        }}>
          <div className="ob-card" style={{ maxWidth: '780px', width: '100%', maxHeight: '85vh', overflowY: 'auto', padding: '2rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
                🔍 Teacher & Audit Inspector: Governor Decision Traces
              </h3>
              <button
                onClick={() => setShowTraceModal(false)}
                style={{ background: 'none', border: 'none', color: 'var(--ob-text-muted)', fontSize: '1.2rem', cursor: 'pointer' }}
              >
                ✕
              </button>
            </div>
            <p style={{ fontSize: '0.85rem', color: 'var(--ob-text-secondary)', marginBottom: '1.5rem' }}>
              Machine-readable audit log showing the Governor's pedagogical arbitrations, intent classification, and RAG retrieval provenance.
            </p>

            <GovernorTraceInspector studentId={studentId} />
          </div>
        </div>
      )}
    </div>
  );
}
