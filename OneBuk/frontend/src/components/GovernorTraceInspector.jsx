import React, { useState, useEffect } from 'react';
import axios from 'axios';

export default function GovernorTraceInspector({ studentId = 1, isOpen, onClose }) {
  const [traces, setTraces] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedTrace, setSelectedTrace] = useState(null);

  const fetchTraces = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`/api/v1/governor/traces/${studentId}?limit=15`);
      if (res.data && Array.isArray(res.data.traces)) {
        setTraces(res.data.traces);
        if (res.data.traces.length > 0 && !selectedTrace) {
          setSelectedTrace(res.data.traces[0]);
        }
      }
    } catch (err) {
      console.error('Failed to fetch Governor decision traces:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchTraces();
    }
  }, [studentId, isOpen]);

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(5, 10, 20, 0.85)',
      backdropFilter: 'blur(14px)',
      zIndex: 170,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1.5rem'
    }}>
      <div style={{
        background: '#0a0f1d',
        border: '1px solid rgba(147, 51, 234, 0.35)',
        borderRadius: '24px',
        width: '100%',
        maxWidth: '850px',
        height: '80vh',
        display: 'flex',
        flexDirection: 'column',
        boxShadow: '0 30px 80px rgba(0, 0, 0, 0.8), 0 0 40px rgba(147, 51, 234, 0.15)',
        overflow: 'hidden'
      }}>
        {/* Header */}
        <div style={{
          padding: '1.2rem 1.8rem',
          borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
          background: 'rgba(255, 255, 255, 0.02)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '1.4rem' }}>⚖️</span>
            <div>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 800, margin: 0, color: '#eef2ff' }}>
                Governor Decision Trace Inspector
              </h2>
              <p style={{ margin: 0, color: '#7c8fba', fontSize: '0.75rem' }}>
                Deterministic Pedagogical Decisions & Explainability Audit Log
              </p>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <button
              onClick={fetchTraces}
              style={{
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '8px',
                padding: '5px 12px',
                color: '#c084fc',
                fontSize: '0.75rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              ↻ Refresh
            </button>
            <button
              onClick={onClose}
              style={{
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                borderRadius: '50%',
                width: '30px',
                height: '30px',
                color: '#fff',
                fontSize: '1rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              ×
            </button>
          </div>
        </div>

        {/* Content Body: Two Pane (Traces List + Detail Inspector) */}
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', flex: 1, minHeight: 0 }}>
          {/* Left Pane: Decision Trace Items */}
          <div style={{
            borderRight: '1px solid rgba(255, 255, 255, 0.06)',
            overflowY: 'auto',
            padding: '1rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '8px'
          }}>
            {loading ? (
              <div style={{ textAlign: 'center', padding: '2rem 0', color: '#7c8fba', fontSize: '0.85rem' }}>
                Loading traces...
              </div>
            ) : traces.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '2rem 0', color: '#7c8fba', fontSize: '0.85rem' }}>
                No Governor decisions recorded yet for this student.
              </div>
            ) : (
              traces.map((t) => {
                const isSelected = selectedTrace?.decision_id === t.decision_id;
                const confPct = Math.round((t.confidence || 0) * 100);
                return (
                  <div
                    key={t.decision_id}
                    onClick={() => setSelectedTrace(t)}
                    style={{
                      background: isSelected ? 'rgba(147, 51, 234, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                      border: `1px solid ${isSelected ? '#c084fc' : 'rgba(255, 255, 255, 0.06)'}`,
                      borderRadius: '12px',
                      padding: '10px 12px',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                      <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#eef2ff' }}>
                        {t.action || 'DIRECTIVE'}
                      </span>
                      <span style={{ fontSize: '0.7rem', color: '#10b981', fontWeight: 600 }}>
                        {confPct}% conf
                      </span>
                    </div>
                    <div style={{ fontSize: '0.7rem', color: '#7c8fba', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {t.decision_id}
                    </div>
                    <div style={{ fontSize: '0.68rem', color: '#555', marginTop: '2px' }}>
                      {t.timestamp}
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right Pane: Trace Detail Inspector */}
          <div style={{ overflowY: 'auto', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {selectedTrace ? (
              <>
                <div style={{ background: 'rgba(255, 255, 255, 0.02)', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '14px', padding: '14px 18px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#c084fc', textTransform: 'uppercase' }}>
                      Executed Directive
                    </span>
                    <span style={{ fontSize: '0.75rem', color: '#7c8fba' }}>
                      ID: {selectedTrace.decision_id}
                    </span>
                  </div>
                  <div style={{ fontSize: '1.1rem', fontWeight: 800, color: '#eef2ff' }}>
                    {selectedTrace.action}
                  </div>
                  <div style={{ fontSize: '0.8rem', color: '#10b981', marginTop: '4px', fontWeight: 600 }}>
                    Confidence Score: {selectedTrace.confidence}
                  </div>
                </div>

                {/* Pedagogical Rationales */}
                <div>
                  <h4 style={{ fontSize: '0.8rem', color: '#7c8fba', textTransform: 'uppercase', marginBottom: '8px', letterSpacing: '0.6px' }}>
                    Pedagogical Rationales
                  </h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {selectedTrace.rationale && selectedTrace.rationale.length > 0 ? (
                      selectedTrace.rationale.map((r, idx) => (
                        <div key={idx} style={{ background: 'rgba(255, 255, 255, 0.03)', border: '1px solid rgba(255, 255, 255, 0.06)', borderRadius: '10px', padding: '8px 12px', fontSize: '0.82rem', color: '#eef2ff' }}>
                          • {r}
                        </div>
                      ))
                    ) : (
                      <div style={{ fontSize: '0.8rem', color: '#555' }}>Default pedagogical policy applied.</div>
                    )}
                  </div>
                </div>

                {/* Full JSON Cycle Trace */}
                {selectedTrace.cycle_trace && (
                  <div>
                    <h4 style={{ fontSize: '0.8rem', color: '#7c8fba', textTransform: 'uppercase', marginBottom: '8px', letterSpacing: '0.6px' }}>
                      Cycle Trace Telemetry (JSON)
                    </h4>
                    <pre style={{
                      background: 'rgba(0, 0, 0, 0.5)',
                      border: '1px solid rgba(255, 255, 255, 0.08)',
                      borderRadius: '12px',
                      padding: '12px',
                      fontSize: '0.75rem',
                      color: '#a7f3d0',
                      overflowX: 'auto',
                      maxHeight: '220px'
                    }}>
                      {JSON.stringify(selectedTrace.cycle_trace, null, 2)}
                    </pre>
                  </div>
                )}
              </>
            ) : (
              <div style={{ textAlign: 'center', padding: '4rem 0', color: '#7c8fba' }}>
                Select a decision trace to inspect rationales and cycle telemetry.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
