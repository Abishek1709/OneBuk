import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, BookOpen, Sparkles, RefreshCw } from 'lucide-react';
import CircuitLabEngine from '../simulation_lab/engines/CircuitLabEngine';

export default function WorkstationLab() {
  const { conceptId = 'EC_05' } = useParams();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';

  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSchema = async () => {
      setLoading(true);
      try {
        const res = await axios.get(`/api/simulation/${conceptId}`).catch(() => ({
          data: {
            title: "Ohm's Law & Circuit Laboratory",
            description: "Assemble variable resistors and power sources to verify current and potential division.",
            concept_id: conceptId,
            task_id: `SIM_${conceptId}_01`,
            simulation_type: "circuit",
            target_current: 0.09
          }
        }));
        setSchema(res.data);
      } catch (err) {
        console.warn('Simulation schema fetch error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchSchema();
  }, [conceptId]);

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 60px)',
      background: 'var(--ob-bg-canvas)',
      overflow: 'hidden'
    }}>
      {/* Top Laboratory Bar */}
      <div style={{
        height: '52px',
        background: 'var(--ob-bg-surface)',
        borderBottom: '1px solid var(--ob-border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.5rem',
        flexShrink: 0
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'none',
              border: 'none',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              fontSize: '0.85rem',
              fontWeight: 600,
              padding: 0
            }}
          >
            <ArrowLeft size={16} />
            <span>Home</span>
          </button>
          <span style={{ color: 'var(--ob-border-subtle)' }}>|</span>
          <span style={{ fontSize: '0.9rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
            🔬 Interactive Circuit Lab: {conceptId}
          </span>
        </div>

        {/* 5-Step Guided Progress Dots */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {['1. Hypothesis', '2. Build', '3. Measure', '4. Reflect'].map((st, i) => (
            <span
              key={st}
              style={{
                fontSize: '0.72rem',
                fontWeight: 700,
                color: i === 1 ? '#38bdf8' : 'var(--ob-text-muted)',
                background: i === 1 ? 'rgba(56, 189, 248, 0.12)' : 'rgba(255,255,255,0.02)',
                padding: '3px 8px',
                borderRadius: 'var(--ob-radius-full)',
                border: i === 1 ? '1px solid rgba(56, 189, 248, 0.25)' : '1px solid var(--ob-border-subtle)'
              }}
            >
              {st}
            </span>
          ))}
        </div>

        {/* Switch to Concept Briefing */}
        <button
          onClick={() => navigate(`/learn/${conceptId}`)}
          className="ob-btn-secondary"
          style={{ padding: '6px 14px', fontSize: '0.8rem', minHeight: '34px', gap: '6px' }}
        >
          <BookOpen size={14} color="#38bdf8" />
          <span>Discuss with Coach</span>
        </button>
      </div>

      {/* Main Circuit Lab Engine Canvas */}
      <div style={{ flex: 1, overflowY: 'auto', position: 'relative' }}>
        {loading ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--ob-text-muted)' }}>
            Initializing tactile physics engine...
          </div>
        ) : (
          <CircuitLabEngine schema={schema} conceptId={conceptId} />
        )}
      </div>
    </div>
  );
}
