import React from 'react';

export default function PredictionFeedback({ traceData, onDismiss }) {
  if (!traceData) return null;

  const observation = traceData.observation || {};
  const evidence = traceData.evidence || {};
  const metadata = evidence.metadata || {};
  const solverOutput = metadata.solver_output || {};
  const coachMessage = traceData.coach_message || '';
  const intervention = traceData.intervention || {};

  const isConfirmed = metadata.prediction_confirmed;
  const isShort = solverOutput.is_short_circuit;
  const signalType = evidence.signal_type || '';

  return (
    <div style={{
      background: 'linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(30, 41, 59, 0.95) 100%)',
      border: isShort ? '2px solid #ef4444' : isConfirmed ? '2px solid #22c55e' : '2px solid #eab308',
      borderRadius: '16px',
      padding: '1.25rem 1.5rem',
      marginTop: '1.25rem',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      color: '#f8fafc',
      backdropFilter: 'blur(10px)',
      width: '100%',
      maxWidth: '800px'
    }}>
      {/* Header Badge */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <span style={{ fontSize: '1.4rem' }}>
            {isShort ? '🚨' : isConfirmed ? '🎯' : '💡'}
          </span>
          <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: '800', color: isShort ? '#f87171' : isConfirmed ? '#4ade80' : '#fde047' }}>
            {isShort ? 'Hazard Alert: Short Circuit Detected' : isConfirmed ? 'Prediction Confirmed by Physics Solver!' : 'Empirical Discovery (Prediction Disproven)'}
          </h3>
        </div>
        <span style={{
          fontSize: '0.75rem',
          fontWeight: '700',
          padding: '3px 10px',
          borderRadius: '12px',
          background: isConfirmed ? 'rgba(34, 197, 94, 0.2)' : 'rgba(234, 179, 8, 0.2)',
          color: isConfirmed ? '#86efac' : '#fef08a'
        }}>
          Signal: {signalType}
        </span>
      </div>

      {/* Observation Text */}
      <p style={{ margin: '0 0 1rem 0', fontSize: '0.9rem', color: '#cbd5e1', lineHeight: 1.5 }}>
        {evidence.observation || 'The circuit was solved with Modified Nodal Analysis.'}
      </p>

      {/* Grid: Learner Prediction vs MNA Physics Reality */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
        <div style={{ background: 'rgba(0,0,0,0.3)', padding: '0.75rem 1rem', borderRadius: '10px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '700', marginBottom: '4px' }}>
            Your Scientific Hypothesis
          </div>
          <div style={{ fontSize: '0.95rem', fontWeight: '600', color: '#38bdf8' }}>
            Outcome: {metadata.prediction?.predicted_outcome || 'Tested without explicit prediction'}
          </div>
          {metadata.explanation && (
            <div style={{ fontSize: '0.8rem', color: '#93c5fd', marginTop: '4px', fontStyle: 'italic' }}>
              "{metadata.explanation}"
            </div>
          )}
        </div>

        <div style={{ background: 'rgba(0,0,0,0.3)', padding: '0.75rem 1rem', borderRadius: '10px', border: '1px solid rgba(255,255,255,0.06)' }}>
          <div style={{ fontSize: '0.75rem', color: '#94a3b8', textTransform: 'uppercase', fontWeight: '700', marginBottom: '4px' }}>
            Authoritative MNA Measurement
          </div>
          <div style={{ fontSize: '0.95rem', fontWeight: '600', color: '#4ade80' }}>
            Total Current: {solverOutput.total_current ?? 0} A | Req: {solverOutput.equivalent_resistance ?? 0} Ω
          </div>
          <div style={{ fontSize: '0.8rem', color: '#cbd5e1', marginTop: '4px' }}>
            KCL Verified: {solverOutput.kcl_verified ? '✅ Verified (ΣI = 0)' : '⚠️ Unverified'} | Nodes: {Object.keys(solverOutput.node_voltages || {}).length}
          </div>
        </div>
      </div>

      {/* Authoritative Socratic Coach Dialogue */}
      {coachMessage && (
        <div style={{
          background: 'linear-gradient(135deg, rgba(2, 132, 199, 0.15) 0%, rgba(3, 105, 161, 0.1) 100%)',
          border: '1px solid rgba(56, 189, 248, 0.3)',
          borderRadius: '12px',
          padding: '1rem',
          marginBottom: '1rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
            <span style={{ fontSize: '1.1rem' }}>🤖</span>
            <span style={{ fontWeight: '800', fontSize: '0.85rem', color: '#38bdf8', letterSpacing: '0.05em' }}>
              NOVA (SOCRATIC COACH) — AUTHORITATIVE GUIDANCE
            </span>
            <span style={{ fontSize: '0.7rem', color: '#94a3b8', marginLeft: 'auto', background: 'rgba(255,255,255,0.05)', padding: '2px 8px', borderRadius: '10px' }}>
              {intervention.strategy || 'COGNITIVE_SCAFFOLDING'}
            </span>
          </div>
          <div style={{ fontSize: '0.9rem', color: '#f1f5f9', lineHeight: 1.5 }}>
            {coachMessage}
          </div>
        </div>
      )}

      {/* Cognitive Twin Delta */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderTop: '1px solid rgba(255,255,255,0.1)', paddingTop: '0.75rem' }}>
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: '600' }}>Cognitive Twin Growth:</span>
          <span style={{ background: 'rgba(34, 197, 94, 0.15)', color: '#86efac', padding: '2px 8px', borderRadius: '6px', fontSize: '0.75rem', fontWeight: '700' }}>
            +25% Experimental Mastery
          </span>
          {isConfirmed && (
            <span style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#7dd3fc', padding: '2px 8px', borderRadius: '6px', fontSize: '0.75rem', fontWeight: '700' }}>
              +15% Causal Reasoning
            </span>
          )}
          <span style={{ background: 'rgba(168, 85, 247, 0.15)', color: '#d8b4fe', padding: '2px 8px', borderRadius: '6px', fontSize: '0.75rem', fontWeight: '700' }}>
            +20% Application Mastery
          </span>
        </div>
        {onDismiss && (
          <button
            onClick={onDismiss}
            style={{
              background: 'transparent',
              border: '1px solid rgba(255,255,255,0.2)',
              color: '#cbd5e1',
              borderRadius: '8px',
              padding: '4px 12px',
              fontSize: '0.8rem',
              cursor: 'pointer'
            }}
          >
            Continue Exploring
          </button>
        )}
      </div>
    </div>
  );
}
