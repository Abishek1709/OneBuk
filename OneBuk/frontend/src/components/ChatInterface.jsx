import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import GovernorTraceInspector from './GovernorTraceInspector';

// ─────────────────────────────────────────────
//  Nova Persona Config — driven by student mood
//  Never expose "mode names" to the student;
//  only show personality attitude descriptions.
// ─────────────────────────────────────────────
const NOVA_PERSONA = {
  frustrated: {
    avatar: '😊',
    tagline: 'Patiently walking with you',
    aura: {
      // Warm lavender — calming, not alarming
      boxShadow: '0 0 0 1.5px rgba(168, 85, 247, 0.25), inset 0 0 60px rgba(168, 85, 247, 0.07)',
      borderColor: 'rgba(168, 85, 247, 0.2)',
    },
    pill: { background: 'rgba(168, 85, 247, 0.12)', color: '#c084fc' },
  },
  okay: {
    avatar: '📚',
    tagline: 'Connecting the dots together',
    aura: {
      // Warm sunset amber — engaged but relaxed
      boxShadow: '0 0 0 1.5px rgba(251, 191, 36, 0.2), inset 0 0 60px rgba(251, 191, 36, 0.05)',
      borderColor: 'rgba(251, 191, 36, 0.18)',
    },
    pill: { background: 'rgba(251, 191, 36, 0.1)', color: '#fbbf24' },
  },
  ready: {
    avatar: '⚡',
    tagline: 'Pushing your boundaries',
    aura: {
      // Neon green — energised, in flow
      boxShadow: '0 0 0 1.5px rgba(16, 185, 129, 0.25), inset 0 0 60px rgba(16, 185, 129, 0.07)',
      borderColor: 'rgba(16, 185, 129, 0.2)',
    },
    pill: { background: 'rgba(16, 185, 129, 0.1)', color: '#10b981' },
  },
  // Default when mood hasn't been set yet
  default: {
    avatar: '🤔',
    tagline: 'Here to help you think',
    aura: {},
    pill: { background: 'rgba(255,255,255,0.05)', color: '#7c8fba' },
  },
};

// ─────────────────────────────────────────────
//  Helpers
// ─────────────────────────────────────────────
const getPersona = (mood) => NOVA_PERSONA[mood] || NOVA_PERSONA.default;

const ChatInterface = ({ sessionId, conceptId = 'EC_01', signals = {}, mood = '' }) => {
  const studentId = localStorage.getItem('student_id') || '1';
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [showTraceInspector, setShowTraceInspector] = useState(false);
  const scrollRef = useRef();

  const persona = getPersona(mood);

  // Fetch chat history on mount / session change
  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const res = await axios.get(
          `/api/chat/session/${sessionId}/history`
        );
        setMessages(res.data.messages || []);
      } catch (e) {}
    };
    if (sessionId) fetchHistory();
  }, [sessionId]);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isStreaming) return;

    const userMsg = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsStreaming(true);

    try {
      const response = await fetch(
        '/api/chat/message/stream',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId, message: input, concept_id: conceptId }),
        }
      );

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantContent = '';
      setMessages((prev) => [...prev, { role: 'assistant', content: '' }]);

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        assistantContent += decoder.decode(value);
        setMessages((prev) => {
          const next = [...prev];
          next[next.length - 1] = {
            role: 'assistant',
            content: assistantContent,
          };
          return next;
        });
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: "Sorry, I couldn't process that. Please try again.",
        },
      ]);
    } finally {
      setIsStreaming(false);
    }
  };

  return (
    <div
      className="chat-container"
      style={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        transition: 'box-shadow 0.6s ease, border-color 0.6s ease',
        ...persona.aura,
      }}
    >
      {/* ── Nova Header ── */}
      <div
        style={{
          padding: '1rem 1.5rem',
          borderBottom: '1px solid var(--glass-border)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
          background: 'rgba(255,255,255,0.02)',
          flexShrink: 0,
        }}
      >
        {/* Avatar bubble */}
        <div
          style={{
            width: '40px',
            height: '40px',
            borderRadius: '50%',
            background: 'rgba(255,255,255,0.06)',
            border: `1px solid ${persona.aura.borderColor || 'rgba(255,255,255,0.08)'}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '1.2rem',
            transition: 'border-color 0.6s ease',
            flexShrink: 0,
          }}
        >
          {persona.avatar}
        </div>

        {/* Name + tagline */}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div
            style={{
              fontSize: '0.9rem',
              fontWeight: 700,
              color: '#eef2ff',
              letterSpacing: '0.3px',
            }}
          >
            Nova
          </div>
          <div
            style={{
              fontSize: '0.75rem',
              color: '#7c8fba',
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              transition: 'color 0.4s ease',
            }}
          >
            {persona.tagline}
          </div>
        </div>

        {/* Governor Trace Inspector Button */}
        <button
          onClick={() => setShowTraceInspector(true)}
          style={{
            fontSize: '0.72rem',
            fontWeight: 700,
            padding: '4px 10px',
            borderRadius: '8px',
            background: 'rgba(147, 51, 234, 0.15)',
            border: '1px solid rgba(147, 51, 234, 0.3)',
            color: '#c084fc',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '5px',
            flexShrink: 0,
            transition: 'all 0.2s ease'
          }}
          title="Inspect Authoritative Governor Decisions"
        >
          <span>⚖️</span> Traces
        </button>

        {/* Live indicator pill */}
        {isStreaming ? (
          <div
            style={{
              fontSize: '0.7rem',
              fontWeight: 600,
              padding: '3px 10px',
              borderRadius: '20px',
              background: 'rgba(16,185,129,0.12)',
              color: '#10b981',
              letterSpacing: '0.3px',
              flexShrink: 0,
            }}
          >
            ● Thinking
          </div>
        ) : mood ? (
          <div
            style={{
              fontSize: '0.7rem',
              fontWeight: 600,
              padding: '3px 10px',
              borderRadius: '20px',
              ...persona.pill,
              letterSpacing: '0.3px',
              flexShrink: 0,
              textTransform: 'capitalize',
            }}
          >
            ● {mood}
          </div>
        ) : null}
      </div>

      {/* ── Messages ── */}
      <div
        ref={scrollRef}
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '2rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1.2rem',
        }}
      >
        {messages.length === 0 && (
          <div
            style={{
              textAlign: 'center',
              color: '#555',
              marginTop: '4rem',
              userSelect: 'none',
            }}
          >
            <div style={{ fontSize: '2rem', marginBottom: '0.75rem' }}>
              {persona.avatar}
            </div>
            <p style={{ fontSize: '1rem', marginBottom: '0.4rem', color: '#7c8fba' }}>
              Nova is ready
            </p>
            <p style={{ fontSize: '0.85rem', color: '#444' }}>
              Ask anything — or just start reasoning out loud.
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div
            key={i}
            style={{
              alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '85%',
              background:
                msg.role === 'user'
                  ? 'var(--accent-neon)'
                  : 'rgba(255,255,255,0.05)',
              color: msg.role === 'user' ? '#000' : '#fff',
              padding: '1rem 1.5rem',
              borderRadius: '16px',
              borderBottomRightRadius: msg.role === 'user' ? '4px' : '16px',
              borderBottomLeftRadius:
                msg.role === 'assistant' ? '4px' : '16px',
              fontSize: '1rem',
              lineHeight: 1.6,
              whiteSpace: 'pre-wrap',
            }}
          >
            {msg.content}
          </div>
        ))}

        {isStreaming && (
          <div
            style={{
              alignSelf: 'flex-start',
              color: '#7c8fba',
              fontSize: '0.85rem',
              display: 'flex',
              gap: '0.5rem',
              alignItems: 'center',
            }}
          >
            <span className="pulse-dot" />
            Nova is thinking...
          </div>
        )}
      </div>

      {/* ── Input Bar ── */}
      <div
        style={{
          padding: '1.25rem 1.5rem',
          borderTop: '1px solid var(--glass-border)',
          display: 'flex',
          gap: '0.75rem',
          background: 'rgba(255,255,255,0.015)',
          flexShrink: 0,
        }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Share your reasoning..."
          style={{
            flex: 1,
            padding: '0.9rem 1.2rem',
            borderRadius: '12px',
            border: '1px solid var(--glass-border)',
            background: 'rgba(255,255,255,0.03)',
            color: '#fff',
            fontSize: '1rem',
            outline: 'none',
            transition: 'border-color 0.3s ease',
          }}
          disabled={isStreaming}
        />
        <button
          onClick={handleSend}
          className="btn-primary"
          style={{ padding: '0.8rem 1.5rem', flexShrink: 0 }}
          disabled={isStreaming || !input.trim()}
        >
          Send
        </button>
      </div>

      {/* Governor Decision Trace Inspector Modal */}
      <GovernorTraceInspector
        studentId={studentId}
        isOpen={showTraceInspector}
        onClose={() => setShowTraceInspector(false)}
      />
    </div>
  );
};

export default ChatInterface;
