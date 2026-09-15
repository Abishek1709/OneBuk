import React, { useState, useEffect } from 'react';

export default function PredictionModal({ isOpen, onClose, onCommit, circuitSummary }) {
  const [predictedOutcome, setPredictedOutcome] = useState('LED_ON');
  const [predictedCurrent, setPredictedCurrent] = useState('NORMAL');
  const [explanation, setExplanation] = useState('');
  const [confidence, setConfidence] = useState(0.8);
  const [startTime, setStartTime] = useState(Date.now());

  useEffect(() => {
    if (isOpen) {
      setStartTime(Date.now());
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    const latencySeconds = Math.max(1.0, (Date.now() - startTime) / 1000);
    onCommit({
      predicted_outcome: predictedOutcome,
      predicted_current_range: predictedCurrent,
      explanation: explanation.trim(),
      confidence: confidence,
      response_latency_seconds: Number(latencySeconds.toFixed(1))
    });
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(5, 10, 20, 0.85)',
      backdropFilter: 'blur(12px)',
      zIndex: 200,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1rem'
    }}>
      <div style={{
        background: '#0f172a',
        border: '1px solid #38bdf8',
        borderRadius: '20px',
        padding: '2rem',
        maxWidth: '540px',
        width: '100%',
        boxShadow: '0 20px 60px rgba(2, 132, 199, 0.3)',
        color: '#f8fafc'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '1.5rem' }}>🎯</span>
            <h2 style={{ margin: 0, fontSize: '1.25rem', fontWeight: '800', color: '#38bdf8' }}>
              Scientific Hypothesis Protocol
            </h2>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'transparent', border: 'none', color: '#94a3b8', fontSize: '1.2rem', cursor: 'pointer' }}
          >
            ✕
          </button>
        </div>

        <p style={{ fontSize: '0.875rem', color: '#94a3b8', margin: '0 0 1.25rem 0', lineHeight: 1.5 }}>
          Before the authoritative physics solver evaluates your circuit, form your hypothesis. Genuine scientific learning happens when you predict, observe, and reconcile!
        </p>

        {circuitSummary && (
          <div style={{ background: 'rgba(56, 189, 248, 0.08)', border: '1px solid rgba(56, 189, 248, 0.2)', borderRadius: '10px', padding: '0.75rem 1rem', marginBottom: '1.25rem', fontSize: '0.8rem', color: '#bae6fd' }}>
            <span style={{ fontWeight: 'bold' }}>Current Circuit Setup:</span> {circuitSummary}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {/* Question 1: Predicted Outcome */}
          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: '700', color: '#e2e8f0', marginBottom: '0.5rem' }}>
              1. What will happen when the circuit is energized?
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              {[
                { id: 'LED_ON', label: '💡 LED will turn ON normally', desc: 'Current within safe operating limits' },
                { id: 'NO_CURRENT', label: '⭕ Circuit stays OFF / Open', desc: 'Switch open or disconnected loop' },
                { id: 'SHORT_CIRCUIT', label: '⚠️ Short Circuit hazard!', desc: 'Direct low-resistance path to EMF' },
                { id: 'OVERLOAD', label: '💥 LED will blow out', desc: 'Current exceeds 50mA rating' }
              ].map(opt => (
                <button
                  type="button"
                  key={opt.id}
                  onClick={() => setPredictedOutcome(opt.id)}
                  style={{
                    textAlign: 'left',
                    padding: '0.75rem',
                    borderRadius: '10px',
                    border: predictedOutcome === opt.id ? '2px solid #38bdf8' : '1px solid rgba(255,255,255,0.1)',
                    background: predictedOutcome === opt.id ? 'rgba(56, 189, 248, 0.15)' : 'rgba(255,255,255,0.03)',
                    color: '#fff',
                    cursor: 'pointer',
                    transition: 'all 0.15s'
                  }}
                >
                  <div style={{ fontSize: '0.85rem', fontWeight: 'bold' }}>{opt.label}</div>
                  <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '2px' }}>{opt.desc}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Question 2: Causal Explanation */}
          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: '700', color: '#e2e8f0', marginBottom: '0.5rem' }}>
              2. Scientific Rationale (Explain your reasoning):
            </label>
            <textarea
              required
              rows={2}
              value={explanation}
              onChange={e => setExplanation(e.target.value)}
              placeholder="e.g. Because the switch is closed and the 100Ω resistor limits current to I = V/R ≈ 90mA..."
              style={{
                width: '100%',
                background: 'rgba(0,0,0,0.4)',
                border: '1px solid rgba(255,255,255,0.2)',
                borderRadius: '8px',
                padding: '0.6rem 0.75rem',
                color: '#fff',
                fontSize: '0.85rem',
                fontFamily: 'inherit',
                outline: 'none',
                resize: 'none'
              }}
            />
          </div>

          {/* Confidence Slider */}
          <div style={{ marginBottom: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: '#cbd5e1', marginBottom: '0.25rem' }}>
              <span>Confidence Level:</span>
              <span style={{ fontWeight: 'bold', color: '#38bdf8' }}>{Math.round(confidence * 100)}%</span>
            </div>
            <input
              type="range"
              min="0.1"
              max="1.0"
              step="0.05"
              value={confidence}
              onChange={e => setConfidence(parseFloat(e.target.value))}
              style={{ width: '100%', accentColor: '#38bdf8', cursor: 'pointer' }}
            />
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
            <button
              type="button"
              onClick={onClose}
              style={{
                padding: '0.6rem 1.25rem',
                background: 'transparent',
                border: '1px solid #64748b',
                color: '#cbd5e1',
                borderRadius: '10px',
                fontWeight: '600',
                cursor: 'pointer'
              }}
            >
              Adjust Circuit First
            </button>
            <button
              type="submit"
              style={{
                padding: '0.6rem 1.5rem',
                background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
                border: 'none',
                color: '#fff',
                borderRadius: '10px',
                fontWeight: '700',
                cursor: 'pointer',
                boxShadow: '0 4px 14px rgba(2, 132, 199, 0.4)',
                display: 'flex',
                alignItems: 'center',
                gap: '0.4rem'
              }}
            >
              <span>⚡</span> Commit & Run MNA Solver
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
