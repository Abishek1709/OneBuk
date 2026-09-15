import React, { useEffect, useState } from 'react';
import axios from 'axios';

const DIMENSIONS = [
  { key: 'Intuitive Conceptual', label: 'Intuitive Conceptual', short: 'Intuitive', angle: -Math.PI / 2 },
  { key: 'Formal Analytical', label: 'Formal Analytical', short: 'Analytical', angle: -Math.PI / 2 + (2 * Math.PI) / 5 },
  { key: 'Procedural / Circuit', label: 'Procedural / Circuit', short: 'Procedural', angle: -Math.PI / 2 + (4 * Math.PI) / 5 },
  { key: 'Causal Reasoning', label: 'Causal Reasoning', short: 'Causal', angle: -Math.PI / 2 + (6 * Math.PI) / 5 },
  { key: 'Transfer', label: 'Transfer', short: 'Transfer', angle: -Math.PI / 2 + (8 * Math.PI) / 5 },
];

export default function CognitiveTwinRadar({ studentId = 1, isOpen, onClose }) {
  const [brain, setBrain] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isOpen) return;
    const fetchBrain = async () => {
      setLoading(true);
      try {
        const res = await axios.get(`/api/v1/brain/${studentId}`);
        setBrain(res.data);
      } catch (err) {
        console.error('Failed to fetch cognitive twin data:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchBrain();
  }, [studentId, isOpen]);

  if (!isOpen) return null;

  const radarValues = brain?.radar_5d || {
    'Intuitive Conceptual': 0.7,
    'Formal Analytical': 0.65,
    'Procedural / Circuit': 0.8,
    'Causal Reasoning': 0.6,
    'Transfer': 0.55
  };

  const center = 130;
  const radius = 95;

  // Compute vertices for polygon
  const polygonPoints = DIMENSIONS.map(d => {
    const val = Math.max(0.1, Math.min(1.0, radarValues[d.key] ?? 0.5));
    const r = radius * val;
    const x = center + r * Math.cos(d.angle);
    const y = center + r * Math.sin(d.angle);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');

  // Pentagon grid rings at 25%, 50%, 75%, 100%
  const gridRings = [0.25, 0.5, 0.75, 1.0].map(pct => {
    const pts = DIMENSIONS.map(d => {
      const r = radius * pct;
      const x = center + r * Math.cos(d.angle);
      const y = center + r * Math.sin(d.angle);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
    return { pct, points: pts };
  });

  const rawMastery = brain?.overall_mastery ?? 0;
  const overallMastery = Math.round(rawMastery > 1.0 ? rawMastery : rawMastery * 100);
  const statusCounts = brain?.status_counts || { mastered: 0, learning: 0, review_due: 0, unseen: 0 };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(5, 10, 20, 0.85)',
      backdropFilter: 'blur(14px)',
      zIndex: 150,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1rem'
    }}>
      <div style={{
        background: '#0e1424',
        border: '1px solid rgba(77, 158, 255, 0.25)',
        borderRadius: '24px',
        width: '100%',
        maxWidth: '680px',
        maxHeight: '90vh',
        overflowY: 'auto',
        boxShadow: '0 25px 60px rgba(0, 0, 0, 0.7), 0 0 40px rgba(77, 158, 255, 0.1)',
        padding: '2rem'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span style={{ fontSize: '1.4rem' }}>🧠</span>
              <h2 style={{ fontSize: '1.4rem', fontWeight: 800, margin: 0, color: '#eef2ff' }}>
                Cognitive Twin: {brain?.name || 'Elena Rostova'}
              </h2>
            </div>
            <p style={{ margin: 0, color: '#7c8fba', fontSize: '0.85rem' }}>
              Authoritative 5-Dimensional Student Brain & Memory State
            </p>
          </div>
          <button
            onClick={onClose}
            style={{
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '50%',
              width: '32px',
              height: '32px',
              color: '#fff',
              fontSize: '1.1rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            ×
          </button>
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: '3rem 0', color: '#7c8fba' }}>
            Loading cognitive twin telemetry...
          </div>
        ) : (
          <div>
            {/* Top Stat Ribbon */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(4, 1fr)',
              gap: '10px',
              marginBottom: '1.5rem'
            }}>
              <div style={{ background: 'rgba(31, 219, 150, 0.08)', border: '1px solid rgba(31, 219, 150, 0.2)', borderRadius: '12px', padding: '10px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800, color: '#1fdb96' }}>{statusCounts.mastered}</div>
                <div style={{ fontSize: '0.7rem', color: '#7c8fba', textTransform: 'uppercase', fontWeight: 600 }}>Mastered</div>
              </div>
              <div style={{ background: 'rgba(77, 158, 255, 0.08)', border: '1px solid rgba(77, 158, 255, 0.2)', borderRadius: '12px', padding: '10px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800, color: '#4d9eff' }}>{statusCounts.learning}</div>
                <div style={{ fontSize: '0.7rem', color: '#7c8fba', textTransform: 'uppercase', fontWeight: 600 }}>In Progress</div>
              </div>
              <div style={{ background: 'rgba(245, 168, 34, 0.08)', border: '1px solid rgba(245, 168, 34, 0.2)', borderRadius: '12px', padding: '10px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800, color: '#f5a822' }}>{statusCounts.review_due}</div>
                <div style={{ fontSize: '0.7rem', color: '#7c8fba', textTransform: 'uppercase', fontWeight: 600 }}>Due Review</div>
              </div>
              <div style={{ background: 'rgba(124, 143, 186, 0.08)', border: '1px solid rgba(124, 143, 186, 0.2)', borderRadius: '12px', padding: '10px', textAlign: 'center' }}>
                <div style={{ fontSize: '1.2rem', fontWeight: 800, color: '#7c8fba' }}>{overallMastery}%</div>
                <div style={{ fontSize: '0.7rem', color: '#7c8fba', textTransform: 'uppercase', fontWeight: 600 }}>Overall Index</div>
              </div>
            </div>

            {/* Radar Visualizer & Breakdown */}
            <div style={{ display: 'grid', gridTemplateColumns: '270px 1fr', gap: '20px', alignItems: 'center' }}>
              {/* SVG 5D Radar Chart */}
              <div style={{ display: 'flex', justifyContent: 'center' }}>
                <svg width="260" height="260" viewBox="0 0 260 260">
                  {/* Background grid rings */}
                  {gridRings.map((ring, idx) => (
                    <polygon
                      key={idx}
                      points={ring.points}
                      fill="none"
                      stroke="rgba(255, 255, 255, 0.08)"
                      strokeWidth="1"
                    />
                  ))}
                  {/* Axis lines */}
                  {DIMENSIONS.map((d, idx) => {
                    const x = center + radius * Math.cos(d.angle);
                    const y = center + radius * Math.sin(d.angle);
                    return (
                      <line
                        key={idx}
                        x1={center}
                        y1={center}
                        x2={x}
                        y2={y}
                        stroke="rgba(255, 255, 255, 0.12)"
                        strokeWidth="1"
                        strokeDasharray="2,2"
                      />
                    );
                  })}
                  {/* Data Polygon */}
                  <polygon
                    points={polygonPoints}
                    fill="rgba(31, 219, 150, 0.28)"
                    stroke="#1fdb96"
                    strokeWidth="2.5"
                  />
                  {/* Vertex Points */}
                  {DIMENSIONS.map((d, idx) => {
                    const val = Math.max(0.1, Math.min(1.0, radarValues[d.key] ?? 0.5));
                    const r = radius * val;
                    const x = center + r * Math.cos(d.angle);
                    const y = center + r * Math.sin(d.angle);
                    return (
                      <circle
                        key={idx}
                        cx={x}
                        cy={y}
                        r="4"
                        fill="#1fdb96"
                        stroke="#0e1424"
                        strokeWidth="1.5"
                      />
                    );
                  })}
                  {/* Dimension labels */}
                  {DIMENSIONS.map((d, idx) => {
                    const labelR = radius + 22;
                    const x = center + labelR * Math.cos(d.angle);
                    const y = center + labelR * Math.sin(d.angle);
                    return (
                      <text
                        key={idx}
                        x={x}
                        y={y + 3}
                        fill="#7c8fba"
                        fontSize="9"
                        fontWeight="700"
                        textAnchor="middle"
                      >
                        {d.short}
                      </text>
                    );
                  })}
                </svg>
              </div>

              {/* Dimension Breakdown Sliders / Bars */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {DIMENSIONS.map((d) => {
                  const val = radarValues[d.key] ?? 0.5;
                  const pct = Math.round(val * 100);
                  const barColor = pct >= 80 ? '#1fdb96' : pct >= 50 ? '#4d9eff' : '#f5a822';
                  return (
                    <div key={d.key} style={{ background: 'rgba(255,255,255,0.02)', padding: '8px 12px', borderRadius: '10px', border: '1px solid rgba(255,255,255,0.04)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', marginBottom: '4px' }}>
                        <span style={{ fontWeight: 600, color: '#eef2ff' }}>{d.label}</span>
                        <span style={{ fontWeight: 700, color: barColor }}>{pct}%</span>
                      </div>
                      <div style={{ width: '100%', height: '5px', background: 'rgba(255,255,255,0.06)', borderRadius: '3px', overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${pct}%`, background: barColor, borderRadius: '3px', transition: 'width 0.6s ease' }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Cognitive Architecture Note */}
            <div style={{ marginTop: '1.5rem', padding: '12px 16px', background: 'rgba(77, 158, 255, 0.05)', borderRadius: '12px', border: '1px solid rgba(77, 158, 255, 0.15)', fontSize: '0.75rem', color: '#7c8fba', lineHeight: 1.5 }}>
              <span style={{ color: '#4d9eff', fontWeight: 700 }}>⚡ Multidimensional Memory Engine:</span>
              {' '}Mastery is not collapsed into a single scalar. The Governor monitors distinct conceptual, analytical, and circuit reasoning competencies alongside configurable Ebbinghaus stability parameters.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
