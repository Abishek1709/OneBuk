import React, { useState, useEffect } from 'react';
import axios from 'axios';

export default function SpacedRetrievalModal({ isOpen, warmupData, studentId = 1, onClose, onSuccess }) {
  const [selectedIndex, setSelectedIndex] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [timeLeft, setTimeLeft] = useState(30);

  useEffect(() => {
    if (!isOpen) {
      setSelectedIndex(null);
      setFeedback(null);
      setTimeLeft(30);
      return;
    }
    const timer = setInterval(() => {
      setTimeLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [isOpen]);

  if (!isOpen || !warmupData) return null;

  const q = warmupData.warmup_question || {
    question_id: 'warmup_default',
    concept_id: warmupData.concept_id || 'EC_01',
    concept_name: warmupData.target_concept_name || 'Ohm\'s Law',
    prompt: `Quick 30-Second Retrieval Warmup: Which statement correctly defines '${warmupData.target_concept_name || 'Ohm\'s Law'}'?`,
    options: [
      "Current through a conductor between two points is directly proportional to voltage across the two points.",
      "Total voltage across all elements in any loop must equal the power dissipated in watts.",
      "Resistance scales exponentially with current under all standard thermal conditions.",
      "Electrical current is consumed and depleted as charges circulate around the circuit."
    ],
    correct_index: 0
  };

  const handleSubmit = async () => {
    if (selectedIndex === null || isSubmitting) return;
    setIsSubmitting(true);

    const isCorrect = selectedIndex === (q.correct_index ?? 0);
    const selectedText = q.options[selectedIndex];
    const responseTime = 30 - timeLeft;

    try {
      const res = await axios.post(`/api/v1/sessions/${studentId}/warmup-response`, {
        session_id: warmupData.session_id || localStorage.getItem('session_id') || 'sess_default',
        concept_id: q.concept_id,
        question_id: q.question_id,
        selected_text: selectedText,
        is_correct: isCorrect,
        response_time_seconds: responseTime
      });
      setFeedback({
        status: res.data.status || (isCorrect ? 'WARMUP_PASSED' : 'WARMUP_RETRY'),
        message: res.data.reinforcement_message || (isCorrect ? 'Memory stability reinforced! Knowledge graph updated.' : 'Needs review. Socratic coach guidance queued.'),
        isCorrect
      });
      if (onSuccess) onSuccess();
    } catch (err) {
      console.error('Failed to submit warmup response:', err);
      setFeedback({
        status: isCorrect ? 'WARMUP_PASSED' : 'WARMUP_RETRY',
        message: isCorrect ? 'Answer recorded! Memory stability boosted.' : 'Recorded. Review recommended.',
        isCorrect
      });
      if (onSuccess) onSuccess();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      inset: 0,
      background: 'rgba(5, 10, 20, 0.88)',
      backdropFilter: 'blur(16px)',
      zIndex: 160,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '1rem'
    }}>
      <div style={{
        background: '#0e1424',
        border: '1px solid rgba(245, 168, 34, 0.35)',
        borderRadius: '24px',
        width: '100%',
        maxWidth: '560px',
        boxShadow: '0 30px 70px rgba(0, 0, 0, 0.7), 0 0 50px rgba(245, 168, 34, 0.12)',
        padding: '2.2rem',
        position: 'relative'
      }}>
        {/* Header Badge */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem' }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'rgba(245, 168, 34, 0.12)', border: '1px solid rgba(245, 168, 34, 0.3)', borderRadius: '999px', padding: '5px 14px', fontSize: '0.75rem', fontWeight: 700, color: '#f5a822', textTransform: 'uppercase', letterSpacing: '0.6px' }}>
            <span>⏳ Spaced Retrieval Warmup</span>
          </div>
          <div style={{ fontSize: '0.85rem', fontWeight: 700, color: timeLeft <= 5 ? '#f04f6a' : '#7c8fba' }}>
            ⏱ {timeLeft}s remaining
          </div>
        </div>

        {/* Timer Bar */}
        <div style={{ width: '100%', height: '4px', background: 'rgba(255,255,255,0.06)', borderRadius: '2px', overflow: 'hidden', marginBottom: '1.5rem' }}>
          <div style={{
            height: '100%',
            width: `${(timeLeft / 30) * 100}%`,
            background: timeLeft <= 5 ? '#f04f6a' : 'linear-gradient(90deg, #f5a822, #1fdb96)',
            transition: 'width 1s linear'
          }} />
        </div>

        {/* Question Prompt */}
        <h3 style={{ fontSize: '1.15rem', fontWeight: 700, lineHeight: 1.4, color: '#eef2ff', marginBottom: '1.4rem' }}>
          {q.prompt}
        </h3>

        {/* Feedback Display if already submitted */}
        {feedback ? (
          <div style={{
            background: feedback.isCorrect ? 'rgba(31, 219, 150, 0.1)' : 'rgba(245, 168, 34, 0.1)',
            border: `1px solid ${feedback.isCorrect ? 'rgba(31, 219, 150, 0.3)' : 'rgba(245, 168, 34, 0.3)'}`,
            borderRadius: '14px',
            padding: '1.2rem',
            marginBottom: '1.5rem',
            textAlign: 'center'
          }}>
            <div style={{ fontSize: '1.8rem', marginBottom: '0.4rem' }}>
              {feedback.isCorrect ? '🎯' : '💡'}
            </div>
            <div style={{ fontSize: '1rem', fontWeight: 700, color: feedback.isCorrect ? '#1fdb96' : '#f5a822', marginBottom: '0.4rem' }}>
              {feedback.status}
            </div>
            <div style={{ fontSize: '0.85rem', color: '#eef2ff', lineHeight: 1.5 }}>
              {feedback.message}
            </div>
            <button
              onClick={onClose}
              style={{
                marginTop: '1.2rem',
                padding: '10px 24px',
                background: 'linear-gradient(135deg, #4d9eff, #1fdb96)',
                border: 'none',
                borderRadius: '10px',
                color: '#fff',
                fontWeight: 700,
                fontSize: '0.9rem',
                cursor: 'pointer'
              }}
            >
              Continue to Study Session →
            </button>
          </div>
        ) : (
          /* Options List */
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginBottom: '1.8rem' }}>
            {q.options.map((opt, idx) => {
              const isSelected = selectedIndex === idx;
              return (
                <div
                  key={idx}
                  onClick={() => setSelectedIndex(idx)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    padding: '12px 16px',
                    background: isSelected ? 'rgba(77, 158, 255, 0.12)' : 'rgba(255, 255, 255, 0.03)',
                    border: `1px solid ${isSelected ? '#4d9eff' : 'rgba(255, 255, 255, 0.08)'}`,
                    borderRadius: '12px',
                    cursor: 'pointer',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <div style={{
                    width: '20px',
                    height: '20px',
                    borderRadius: '50%',
                    border: `2px solid ${isSelected ? '#4d9eff' : 'rgba(255, 255, 255, 0.2)'}`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    {isSelected && <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#4d9eff' }} />}
                  </div>
                  <div style={{ fontSize: '0.88rem', color: isSelected ? '#fff' : '#c3cfe2', lineHeight: 1.45 }}>
                    {opt}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {!feedback && (
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={onClose}
              style={{
                flex: 1,
                padding: '12px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '12px',
                color: '#7c8fba',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: 'pointer'
              }}
            >
              Skip Warmup
            </button>
            <button
              onClick={handleSubmit}
              disabled={selectedIndex === null || isSubmitting}
              style={{
                flex: 2,
                padding: '12px',
                background: selectedIndex === null ? 'rgba(255, 255, 255, 0.05)' : 'linear-gradient(135deg, #f5a822, #1fdb96)',
                border: 'none',
                borderRadius: '12px',
                color: selectedIndex === null ? '#555' : '#05180f',
                fontWeight: 800,
                fontSize: '0.9rem',
                cursor: selectedIndex === null ? 'not-allowed' : 'pointer'
              }}
            >
              {isSubmitting ? 'Reinforcing...' : 'Submit Retrieval Answer →'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
