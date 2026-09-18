import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, Cpu, BookOpen, Sparkles, HelpCircle } from 'lucide-react';
import ChatInterface from '../../components/ChatInterface';

export default function WorkstationLearn() {
  const { conceptId = 'EC_05' } = useParams();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';

  const [conceptDetails, setConceptDetails] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [sessionStarted, setSessionStarted] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchConceptAndStart = async () => {
      setLoading(true);
      try {
        const res = await axios.get(`/api/graph/node/${conceptId}`).catch(() => ({
          data: {
            concept_id: conceptId,
            name: "Ohm's Law & Electric Resistance",
            description: "The potential difference across the ends of a conductor in an electric circuit is directly proportional to the current flowing through it, provided its temperature remains the same (V = I * R).",
            key_formula: "V = I * R  |  I = V / R",
            prerequisites: ["EC_01", "EC_02"]
          }
        }));
        setConceptDetails(res.data);

        // Start chat session automatically for seamless learning
        const chatRes = await axios.post('/api/chat/session/start', {
          concept_id: conceptId,
          agent: 'socratic'
        }).catch(() => ({ data: { session_id: `sess_auto_${conceptId}` } }));

        setSessionId(chatRes.data.session_id);
        setSessionStarted(true);
      } catch (err) {
        console.warn('Learn init error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchConceptAndStart();
  }, [conceptId]);

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'minmax(320px, 380px) 1fr',
      height: 'calc(100vh - 60px)',
      background: 'var(--ob-bg-canvas)',
      overflow: 'hidden'
    }}>
      {/* Left Sidebar: Concept Briefing & Curricular Foundation */}
      <aside style={{
        borderRight: '1px solid var(--ob-border-subtle)',
        background: 'var(--ob-bg-surface)',
        padding: '1.8rem',
        overflowY: 'auto',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.5rem'
      }}>
        {/* Navigation Breadcrumb */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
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
            <span>Workstation Home</span>
          </button>

          <button
            onClick={() => navigate(`/simulate/${conceptId}`)}
            className="ob-btn-secondary"
            style={{ padding: '6px 12px', fontSize: '0.78rem', minHeight: '32px', gap: '4px' }}
          >
            <Cpu size={14} color="#38bdf8" />
            <span>Open in Lab</span>
          </button>
        </div>

        {/* Concept Title & Meta */}
        <div>
          <span className="ob-badge" style={{ background: 'rgba(56, 189, 248, 0.12)', color: '#38bdf8', marginBottom: '0.6rem' }}>
            Curriculum Concept {conceptId}
          </span>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: '0 0 0.4rem 0', lineHeight: 1.25 }}>
            {conceptDetails?.name || conceptDetails?.label || conceptId}
          </h2>
          <div style={{ fontSize: '0.75rem', color: 'var(--ob-text-muted)' }}>
            NCERT Class 10 Physics · Chapter 12: Electricity
          </div>
        </div>

        {/* Scientific Principle Card */}
        <div style={{
          padding: '1.2rem',
          background: 'rgba(255, 255, 255, 0.02)',
          borderRadius: 'var(--ob-radius-md)',
          border: '1px solid var(--ob-border-subtle)',
          display: 'flex',
          flexDirection: 'column',
          gap: '0.6rem'
        }}>
          <div style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--ob-text-muted)' }}>
            Authoritative Definition
          </div>
          <p style={{ fontSize: '0.88rem', color: 'var(--ob-text-primary)', lineHeight: 1.6, margin: 0 }}>
            {conceptDetails?.description || "Physical principles governing electric charge, resistance, and potential difference across conductors."}
          </p>
        </div>

        {/* Core Mathematical Relationship */}
        {conceptDetails?.key_formula && (
          <div style={{
            padding: '1.2rem',
            background: 'rgba(56, 189, 248, 0.04)',
            borderRadius: 'var(--ob-radius-md)',
            border: '1px solid rgba(56, 189, 248, 0.18)',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.6rem'
          }}>
            <div style={{ fontSize: '0.72rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px', color: '#38bdf8' }}>
              Canonical Relationship
            </div>
            <div style={{
              fontSize: '1.15rem',
              fontWeight: 800,
              fontFamily: 'monospace',
              color: '#38bdf8',
              letterSpacing: '0.5px'
            }}>
              {conceptDetails.key_formula}
            </div>
          </div>
        )}

        {/* Guided Learning Prompts */}
        <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid var(--ob-border-subtle)' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--ob-text-muted)', marginBottom: '0.6rem', textTransform: 'uppercase' }}>
            Inquiry Suggestions
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {[
              "Why does current increase when voltage goes up?",
              "What does electrical resistance physically mean?",
              "What happens if I connect two resistors in series?"
            ].map(q => (
              <button
                key={q}
                onClick={() => {
                  const inputEl = document.querySelector('input[placeholder*="Ask"]');
                  if (inputEl) {
                    inputEl.value = q;
                    inputEl.dispatchEvent(new Event('input', { bubbles: true }));
                  }
                }}
                style={{
                  textAlign: 'left',
                  padding: '8px 10px',
                  background: 'rgba(255, 255, 255, 0.02)',
                  border: '1px solid var(--ob-border-subtle)',
                  borderRadius: 'var(--ob-radius-sm)',
                  fontSize: '0.78rem',
                  color: 'var(--ob-text-secondary)',
                  cursor: 'pointer',
                  lineHeight: 1.4,
                  transition: 'all 0.2s'
                }}
              >
                "{q}"
              </button>
            ))}
          </div>
        </div>
      </aside>

      {/* Right Main Panel: Socratic Coach Dialogue */}
      <main style={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        background: 'var(--ob-bg-canvas)',
        overflow: 'hidden'
      }}>
        {sessionStarted && sessionId ? (
          <ChatInterface sessionId={sessionId} conceptId={conceptId} />
        ) : (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--ob-text-muted)' }}>
            Connecting to Socratic Coach...
          </div>
        )}
      </main>
    </div>
  );
}
