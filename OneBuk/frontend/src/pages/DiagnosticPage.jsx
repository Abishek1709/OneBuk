import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const DiagnosticPage = () => {
  const navigate = useNavigate();
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchQuestions = async () => {
      try {
        const res = await axios.get('/api/diagnostic/questions');
        setQuestions(res.data.questions || []);
      } catch (err) {
        setError("Failed to load diagnostic questions. Is the backend running?");
      } finally {
        setLoading(false);
      }
    };
    fetchQuestions();
  }, []);

  const handleSelect = (qId, option) => {
    setAnswers(prev => ({ ...prev, [qId]: option }));
  };

  const handleSubmit = async () => {
    if (Object.keys(answers).length < questions.length) {
      alert(`Please answer all ${questions.length} questions.`);
      return;
    }
    setSubmitting(true);
    try {
      await axios.post('/api/diagnostic/submit', { answers });
      navigate('/brainmap');
    } catch (err) {
      alert("Submission failed. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <div style={{ padding: '3rem', textAlign: 'center', color: '#666' }}>Loading Diagnostic Probe...</div>;
  if (error) return <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--error)' }}>{error}</div>;

  return (
    <div style={{ padding: '3rem', maxWidth: '800px', margin: '0 auto' }}>
      <header style={{ marginBottom: '3rem', textAlign: 'center' }}>
        <h1 style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>Initial Diagnostic</h1>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6 }}>
          Answer these conceptual questions to build your <strong style={{ color: 'var(--accent-neon)' }}>Learner Narrative</strong>. 
          Be honest — wrong answers help the AI identify your learning path.
        </p>
      </header>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
        {questions.map((q, i) => (
          <div key={q.id} className="glass-panel" style={{ padding: '2rem' }}>
            <p style={{ fontSize: '1.1rem', marginBottom: '1.5rem', fontWeight: 600 }}>
              {i + 1}. {q.question}
            </p>
            <div style={{ display: 'grid', gap: '0.75rem' }}>
              {(Array.isArray(q.options)
                ? q.options.map((text, idx) => [String.fromCharCode(65 + idx), text])
                : Object.entries(q.options || {})
              ).map(([letter, text]) => (
                <button
                  key={letter}
                  onClick={() => handleSelect(q.id, letter)}
                  style={{
                    textAlign: 'left',
                    padding: '1rem 1.25rem',
                    borderRadius: '10px',
                    border: '1px solid ' + (answers[q.id] === letter ? 'var(--accent-neon)' : 'var(--glass-border)'),
                    background: answers[q.id] === letter ? 'var(--accent-neon)' : 'rgba(255,255,255,0.02)',
                    color: answers[q.id] === letter ? '#000' : '#fff',
                    cursor: 'pointer',
                    transition: 'all 0.2s ease',
                    fontSize: '0.95rem'
                  }}
                >
                  <strong style={{ marginRight: '0.5rem' }}>{letter})</strong> {text}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>

      {questions.length > 0 && (
        <div style={{ display: 'flex', gap: '1rem', marginTop: '3rem', marginBottom: '5rem' }}>
          <button 
            onClick={handleSubmit} 
            className="btn-primary" 
            style={{ flex: 2, padding: '1.25rem', fontSize: '1.1rem' }}
            disabled={submitting}
          >
            {submitting ? "Analyzing..." : `Submit (${Object.keys(answers).length}/${questions.length} answered)`}
          </button>
          
          <button 
            onClick={() => window.location.href = '/graph'} 
            className="glass-panel"
            style={{ 
              flex: 1, 
              padding: '1.25rem', 
              fontSize: '1.1rem', 
              background: 'rgba(255,255,255,0.05)',
              border: '1px solid var(--glass-border)',
              color: '#fff',
              cursor: 'pointer',
              borderRadius: '12px'
            }}
          >
            Skip & Chat
          </button>
        </div>
      )}
    </div>
  );
};

export default DiagnosticPage;
