import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import GovernorTraceInspector from './GovernorTraceInspector';
import VoltMascot from './VoltMascot';
import LivingAiOrb from './LivingAiOrb';
import TactilePillWidget from './TactilePillWidget';
import { useTopic } from '../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import AdaptiveResponseRenderer from './AdaptiveResponseRenderer';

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

const parseMessageContent = (content) => {
  if (!content) return { text: '', citations: [] };
  const citationMarker = '📚 Curricular References:';
  const idx = content.indexOf(citationMarker);
  if (idx === -1) {
    return { text: content, citations: [] };
  }
  const text = content.slice(0, idx).trim();
  const citationLines = content
    .slice(idx + citationMarker.length)
    .split('\n')
    .map((l) => l.trim().replace(/^-\s*/, ''))
    .filter(Boolean);
  return { text, citations: citationLines };
};

const CurricularCitationCard = ({ citation }) => {
  const [expanded, setExpanded] = useState(false);
  const cleanCitation = citation.replace(/^\[/, '').replace(/\]$/, '');
  const parts = cleanCitation.split(' - ');
  const book = parts[0] || 'NCERT Textbook';
  const rest = parts.slice(1).join(' - ') || cleanCitation;

  return (
    <div
      onClick={() => setExpanded(!expanded)}
      style={{
        cursor: 'pointer',
        marginTop: '0.5rem',
        background: 'rgba(56, 189, 248, 0.08)',
        border: '1px solid rgba(56, 189, 248, 0.25)',
        borderRadius: '12px',
        padding: '0.6rem 0.9rem',
        transition: 'all 0.2s ease',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
          <span style={{ fontSize: '0.95rem' }}>📖</span>
          <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#38bdf8' }}>{book}</span>
          <span style={{ fontSize: '0.75rem', color: '#94a3b8', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            • {rest}
          </span>
        </div>
        <span style={{ fontSize: '0.68rem', color: '#34d399', fontWeight: 700, background: 'rgba(16, 185, 129, 0.1)', padding: '2px 6px', borderRadius: '6px', flexShrink: 0 }}>
          ✓ Verified
        </span>
      </div>
      {expanded && (
        <div style={{ marginTop: '0.4rem', paddingTop: '0.4rem', borderTop: '1px dashed rgba(56, 189, 248, 0.2)', fontSize: '0.75rem', color: '#94a3b8', lineHeight: 1.4 }}>
          Exact Curricular Reference: <code style={{ color: '#e2e8f0', background: 'rgba(0,0,0,0.3)', padding: '2px 4px', borderRadius: '4px' }}>{cleanCitation}</code>
          <br />
          Indexed by OneBuk Knowledge Pack Compiler via deterministic AST extraction.
        </div>
      )}
    </div>
  );
};

const ChatInterface = ({ sessionId, conceptId = 'EC_01', signals = {}, mood = '', onActionClick = null }) => {
  const studentId = localStorage.getItem('student_id') || '1';
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [dismissedActions, setDismissedActions] = useState({});
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [showTraceInspector, setShowTraceInspector] = useState(false);
  const [activeRole, setActiveRole] = useState('COACH');
  const scrollRef = useRef();
  const abortControllerRef = useRef(null);

  // Cleanly abort in-flight stream on session or concept switch
  useEffect(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsStreaming(false);
    }
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, [sessionId, conceptId]);

  const persona = getPersona(mood);
  const [companionChar, setCompanionChar] = useState(() => localStorage.getItem('companion_character') || 'lego');

  useEffect(() => {
    const handleCharChange = () => {
      setCompanionChar(localStorage.getItem('companion_character') || 'lego');
    };
    window.addEventListener('companion_changed', handleCharChange);
    return () => window.removeEventListener('companion_changed', handleCharChange);
  }, []);

  const companionInfo = companionChar === 'peter_pan'
    ? { name: 'Pip', role: 'Astral Sprite Companion', greeting: "I'm Pip! Let's explore the starlight clues together." }
    : companionChar === 'lego'
    ? { name: 'Brickley', role: 'Lego Scholar Companion', greeting: "I'm Brickley! Ready to build knowledge block-by-block." }
    : companionChar === 'robot'
    ? { name: 'Volt', role: 'Cybernetic AI Mentor', greeting: "I'm Volt! Let's calculate circuit dynamics and physical laws." }
    : { name: 'Lumi', role: 'Celestial Dragon Companion', greeting: "I'm Lumi! Share your thoughts and let's explore together." };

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

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const controller = new AbortController();
    abortControllerRef.current = controller;

    const userMsg = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsStreaming(true);

    try {
      let circuitState = null;
      try {
        const isCircuitContext = conceptId?.startsWith('EC') || activeContext?.topicId?.includes('electr') || activeContext?.topicId?.includes('circuit');
        if (isCircuitContext) {
          const circuitKeywords = /\b(circuit|lab|bench|bulb|battery|voltage|resistor|switch|wire|component|led|fuse|burn|bust|blow|melt|reading|current|ammeter|voltmeter|power|short)\b/i;
          if (circuitKeywords.test(input)) {
            const storedCircuit = localStorage.getItem('last_circuit_state');
            if (storedCircuit) circuitState = JSON.parse(storedCircuit);
          }
        }
      } catch (e) {}

      const response = await fetch(
        '/api/chat/message/stream',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            session_id: sessionId,
            message: input,
            concept_id: conceptId,
            book_id: activeContext?.bookId || null,
            topic_id: activeContext?.topicId || null,
            student_id: parseInt(studentId, 10),
            format: 'sse',
            circuit_state: circuitState
          }),
          signal: controller.signal
        }
      );

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantContent = '';
      let stage1Grounding = null;
      let sseBuffer = '';

      setMessages((prev) => [...prev, { role: 'assistant', content: '', stage1: null }]);

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        sseBuffer += decoder.decode(value, { stream: true });

        const lines = sseBuffer.split('\n');
        sseBuffer = lines.pop(); // Retain partial line

        let currentEvent = 'message';
        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed) continue;
          if (trimmed.startsWith('event:')) {
            currentEvent = trimmed.replace('event:', '').trim();
          } else if (trimmed.startsWith('data:')) {
            const dataStr = trimmed.slice(5).trim();
            try {
              const data = JSON.parse(dataStr);
              if (currentEvent === 'stage1_grounding') {
                stage1Grounding = data;
                if (data.dialogue_role) setActiveRole(data.dialogue_role);
                setMessages((prev) => {
                  const next = [...prev];
                  next[next.length - 1] = {
                    ...next[next.length - 1],
                    stage1: stage1Grounding,
                    intent_category: data.intent_category,
                    output_pattern: data.output_pattern,
                  };
                  return next;
                });
              } else if (currentEvent === 'token') {
                const tok = data.token || '';
                assistantContent += tok;
                setMessages((prev) => {
                  const next = [...prev];
                  next[next.length - 1] = {
                    ...next[next.length - 1],
                    content: assistantContent,
                  };
                  return next;
                });
              } else if (currentEvent === 'done') {
                if (data.coach_response) {
                  assistantContent = data.coach_response;
                  setMessages((prev) => {
                    const next = [...prev];
                    next[next.length - 1] = {
                      ...next[next.length - 1],
                      content: assistantContent,
                      turn_contract: data.turn_contract || null,
                      telemetry: data.telemetry
                    };
                    return next;
                  });
                }
              }
            } catch (err) {
              // Fallback for raw text chunks
              assistantContent += dataStr;
              setMessages((prev) => {
                const next = [...prev];
                next[next.length - 1] = {
                  ...next[next.length - 1],
                  content: assistantContent,
                };
                return next;
              });
            }
          }
        }
      }
    } catch (error) {
      if (error.name === 'AbortError') {
        // Stream aborted due to topic switch; drop gracefully
        return;
      }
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
      {/* ── Volt & Nova Liquid Glass Header ── */}
      <div
        className="ob-liquid-glass-subtle"
        style={{
          padding: '0.9rem 1.4rem',
          borderBottom: '1px solid rgba(255,255,255,0.08)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '0.75rem',
          flexShrink: 0,
          borderRadius: 0
        }}
      >
        {/* Companion Avatar & Identity */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: "flex", alignItems: "center" }}>
            <VoltMascot
              character={companionChar}
              variant="3d"
              size="sm"
              mood={mood}
              state={isStreaming ? 'thinking' : 'idle'}
              style={{ flexShrink: 0 }}
            />
          </div>

          <div style={{ minWidth: 0 }}>
            <div
              style={{
                fontSize: '0.95rem',
                fontWeight: 800,
                color: '#f8fafc',
                letterSpacing: '0.3px',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              <span>{companionInfo.name} & Nova</span>
              <span className="ob-badge" style={{ background: 'rgba(56, 189, 248, 0.12)', color: '#38bdf8', padding: '1px 7px', fontSize: '0.68rem' }}>
                {companionInfo.role}
              </span>
              <span className="ob-badge" style={{
                background: activeRole === 'MENTOR' ? 'rgba(34, 197, 94, 0.15)' : activeRole === 'EXAMINER' ? 'rgba(249, 115, 22, 0.15)' : 'rgba(56, 189, 248, 0.15)',
                color: activeRole === 'MENTOR' ? '#4ade80' : activeRole === 'EXAMINER' ? '#fb923c' : '#38bdf8',
                border: '1px solid currentColor',
                padding: '1px 8px',
                fontSize: '0.68rem',
                fontWeight: 700
              }}>
                {activeRole === 'MENTOR' ? '🌱 Mentor Mode' : activeRole === 'EXAMINER' ? '📝 Examiner Mode' : '🎯 Socratic Coach'}
              </span>
            </div>
            <div
              style={{
                fontSize: '0.75rem',
                color: 'var(--ob-text-secondary)',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {persona.tagline}
            </div>
          </div>
        </div>

        {/* Status Indicators & Traces */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexShrink: 0 }}>
          {isStreaming ? (
            <LivingAiOrb size="sm" isStreaming={true} label="Thinking" />
          ) : (
            <TactilePillWidget
              variant="cyan"
              label="Sync"
              value="100%"
              showGrip={true}
              active={true}
            />
          )}

          {/* Governor Trace Inspector Button */}
          <button
            onClick={() => setShowTraceInspector(true)}
            className="ob-pill-widget ob-pill-magenta"
            style={{
              padding: '5px 10px',
              fontSize: '0.74rem',
              cursor: 'pointer',
              border: '1px solid rgba(217, 70, 239, 0.4)'
            }}
            title="Inspect Authoritative Governor Decisions"
          >
            <span>⚖️</span>
            <span>Traces</span>
          </button>
        </div>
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
              marginTop: '3.5rem',
              userSelect: 'none',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center'
            }}
          >
            <VoltMascot
              character={companionChar}
              variant="3d"
              size="lg"
              mood={mood}
              state="idle"
              speechBubble={companionInfo.greeting}
            />
            <h3 style={{ fontSize: '1.25rem', fontWeight: 800, marginTop: '1.2rem', marginBottom: '0.4rem', color: '#f8fafc' }}>
              {companionInfo.name} is ready to reason
            </h3>
            <p style={{ fontSize: '0.88rem', color: 'var(--ob-text-secondary)', maxWidth: '380px', margin: 0, lineHeight: 1.5 }}>
              Ask questions, test a scientific hypothesis, or analyze circuit behavior step-by-step.
            </p>
          </div>
        )}

        {messages.map((msg, i) => {
          const isUser = msg.role === 'user';
          const { text, citations } = !isUser ? parseMessageContent(msg.content) : { text: msg.content, citations: [] };
          const isLatestAssistant = !isUser && i === messages.length - 1;
          const isAssistantStreaming = isLatestAssistant && isStreaming;

          return (
            <div
              key={i}
              className={isAssistantStreaming ? 'ob-chromatic-active' : ''}
              style={{
                alignSelf: isUser ? 'flex-end' : 'flex-start',
                maxWidth: '85%',
                background: isUser
                  ? 'var(--accent-neon)'
                  : 'rgba(15, 23, 42, 0.72)',
                backdropFilter: !isUser ? 'blur(28px) saturate(190%)' : undefined,
                WebkitBackdropFilter: !isUser ? 'blur(28px) saturate(190%)' : undefined,
                border: !isUser ? '1px solid rgba(255, 255, 255, 0.12)' : 'none',
                boxShadow: !isUser ? '0 12px 36px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.15)' : '0 4px 16px rgba(255, 170, 0, 0.25)',
                color: isUser ? '#000' : '#f8fafc',
                padding: '1.1rem 1.6rem',
                borderRadius: '20px',
                borderBottomRightRadius: isUser ? '4px' : '20px',
                borderBottomLeftRadius: !isUser ? '4px' : '20px',
                fontSize: '0.96rem',
                lineHeight: 1.65,
                transition: 'all 0.3s ease'
              }}
            >
              {!isUser && (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.6rem', paddingBottom: '0.4rem', borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <VoltMascot character={companionChar} variant="3d" size="sm" state={isAssistantStreaming ? 'explaining' : 'idle'} />
                    <span style={{ fontSize: '0.8rem', fontWeight: 800, color: '#38bdf8', letterSpacing: '0.4px' }}>{companionInfo.name}</span>
                  </div>
                  {isAssistantStreaming && (
                    <LivingAiOrb size="sm" isStreaming={true} label="Live Synthesis" />
                  )}
                </div>
              )}

              {/* ── Stage 1 Grounding: Immediate Pedagogical Grounding Card (< 30ms) ── */}
              {!isUser && msg.stage1 && !msg.turn_contract && (
                <div
                  style={{
                    background: 'rgba(56, 189, 248, 0.08)',
                    border: '1px solid rgba(56, 189, 248, 0.22)',
                    borderRadius: '12px',
                    padding: '0.65rem 0.95rem',
                    marginBottom: '0.75rem',
                    boxShadow: 'inset 0 1px 0 rgba(255, 255, 255, 0.08)'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                    <span
                      style={{
                        fontSize: '0.68rem',
                        fontWeight: 800,
                        textTransform: 'uppercase',
                        letterSpacing: '0.6px',
                        color: '#38bdf8',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '5px'
                      }}
                    >
                      <span>⚡</span> {msg.stage1.pedagogical_strategy ? msg.stage1.pedagogical_strategy.replace(/_/g, ' ') : 'Pedagogical Grounding'}
                    </span>
                    {msg.stage1.deterministic_ms && (
                      <span style={{ fontSize: '0.65rem', color: '#94a3b8', fontVariantNumeric: 'tabular-nums' }}>
                        ⚡ {msg.stage1.deterministic_ms} ms
                      </span>
                    )}
                  </div>
                  {msg.stage1.mental_model_anchor && (
                    <div style={{ fontSize: '0.88rem', color: '#e2e8f0', fontStyle: 'italic', lineHeight: 1.45 }}>
                      "{msg.stage1.mental_model_anchor}"
                    </div>
                  )}
                  {msg.stage1.recalled_memories && msg.stage1.recalled_memories.length > 0 && (() => {
                    const mem = msg.stage1.recalled_memories[0];
                    const isCircuitMem = mem.includes('Circuit') || mem.includes('battery') || mem.includes('resistor') || mem.includes('burnout') || mem.includes('Ω') || mem.includes('OVERCURRENT');
                    const isCurrentCircuit = conceptId?.startsWith('EC') || activeContext?.topicId?.includes('electr') || activeContext?.topicId?.includes('circuit');
                    if (isCircuitMem && !isCurrentCircuit) return null;
                    return (
                      <div style={{
                        marginTop: '0.45rem',
                        padding: '4px 8px',
                        background: 'rgba(168, 85, 247, 0.10)',
                        border: '1px solid rgba(168, 85, 247, 0.25)',
                        borderRadius: '6px',
                        fontSize: '0.72rem',
                        color: '#c084fc',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '5px'
                      }}>
                        <span>🧠</span>
                        <span style={{ fontWeight: 700 }}>Memory Recall:</span>
                        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {mem}
                        </span>
                      </div>
                    );
                  })()}

                  {/* Conversational Reference Resolution & Representation Badges */}
                  {msg.stage1.resolved_references && Object.keys(msg.stage1.resolved_references).length > 0 && (
                    <div style={{
                      marginTop: '0.45rem',
                      display: 'flex',
                      flexWrap: 'wrap',
                      gap: '6px'
                    }}>
                      {Object.entries(msg.stage1.resolved_references).map(([pronoun, ent]) => (
                        <span key={pronoun} style={{
                          fontSize: '0.7rem',
                          background: 'rgba(56, 189, 248, 0.15)',
                          border: '1px solid rgba(56, 189, 248, 0.3)',
                          borderRadius: '6px',
                          padding: '2px 7px',
                          color: '#38bdf8'
                        }}>
                          🎯 "{pronoun}" → <strong>{String(ent)}</strong>
                        </span>
                      ))}
                      {msg.stage1.representation_mode && (
                        <span style={{
                          fontSize: '0.7rem',
                          background: 'rgba(251, 191, 36, 0.15)',
                          border: '1px solid rgba(251, 191, 36, 0.3)',
                          borderRadius: '6px',
                          padding: '2px 7px',
                          color: '#fbbf24'
                        }}>
                          💡 {String(msg.stage1.representation_mode).replace(/_/g, ' ')}
                        </span>
                      )}
                    </div>
                  )}

                  {/* Contextual Activity Recommendation Card (Student-Approved) */}
                  {(() => {
                    const act = msg.stage1?.cross_system_action || msg.cross_system_action;
                    if (!act || dismissedActions[i]) return null;
                    if (act.action === 'UNSUPPORTED_CAPABILITY' || act.action_type === 'UNSUPPORTED_CAPABILITY') {
                      return (
                        <div style={{
                          marginTop: '0.65rem',
                          padding: '0.75rem 0.95rem',
                          background: 'rgba(245, 158, 11, 0.1)',
                          border: '1px solid rgba(245, 158, 11, 0.3)',
                          borderRadius: '10px'
                        }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                            <span>ℹ️</span>
                            <span style={{ fontSize: '0.8rem', fontWeight: 800, color: '#fbbf24' }}>
                              Capability Not Supported
                            </span>
                          </div>
                          <div style={{ fontSize: '0.74rem', color: '#cbd5e1', marginBottom: '8px' }}>
                            {act.reason || 'This capability is not currently available in OneBuk OS.'}
                          </div>
                          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                            <button onClick={() => navigate('/lab')} style={{ background: 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.2)', color: '#fff', borderRadius: '6px', padding: '4px 8px', fontSize: '0.72rem', cursor: 'pointer' }}>🧪 Simulation Lab</button>
                            <button onClick={() => navigate('/writing/' + (conceptId || 'MATT_01'))} style={{ background: 'rgba(255,255,255,0.1)', border: '1px solid rgba(255,255,255,0.2)', color: '#fff', borderRadius: '6px', padding: '4px 8px', fontSize: '0.72rem', cursor: 'pointer' }}>✍️ Writing Workshop</button>
                          </div>
                        </div>
                      );
                    }
                    const icon = act.module_id === 'f03_simulation_lab' ? '🧪' :
                                 act.module_id === 'f07_brain_map' ? '🗺️' :
                                 act.module_id === 'f05_challenge_arena' ? '⚔️' :
                                 act.module_id === 'f04_writing_workshop' ? '✍️' :
                                 act.module_id === 'f08_story_mode' ? '📖' :
                                 act.module_id === 'f16_game_library' ? '🎮' : '🚀';
                    return (
                      <div style={{
                        marginTop: '0.75rem',
                        padding: '0.85rem 1rem',
                        background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%)',
                        border: '1px solid rgba(236, 72, 153, 0.35)',
                        borderRadius: '12px',
                        boxShadow: '0 4px 14px rgba(0,0,0,0.25)'
                      }}>
                        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '8px', marginBottom: '6px' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <span style={{ fontSize: '1.25rem' }}>{icon}</span>
                            <div>
                              <div style={{ fontSize: '0.82rem', fontWeight: 800, color: '#f472b6' }}>
                                {act.title || act.label || 'Recommended Activity'}
                              </div>
                              <div style={{ fontSize: '0.74rem', color: '#cbd5e1', marginTop: '2px' }}>
                                {act.rationale || 'Tailored to your current learning inquiry'}
                              </div>
                            </div>
                          </div>
                          <span style={{
                            fontSize: '0.62rem',
                            fontWeight: 700,
                            padding: '2px 6px',
                            borderRadius: '4px',
                            background: 'rgba(236, 72, 153, 0.2)',
                            color: '#f472b6',
                            border: '1px solid rgba(236, 72, 153, 0.4)',
                            whiteSpace: 'nowrap'
                          }}>
                            Recommended
                          </span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '8px', marginTop: '10px' }}>
                          <button
                            onClick={() => {
                              setDismissedActions(prev => ({ ...prev, [i]: true }));
                            }}
                            style={{
                              background: 'transparent',
                              color: '#94a3b8',
                              border: '1px solid rgba(148, 163, 184, 0.3)',
                              borderRadius: '6px',
                              padding: '5px 10px',
                              fontSize: '0.72rem',
                              fontWeight: 600,
                              cursor: 'pointer'
                            }}
                          >
                            Maybe Later
                          </button>
                          <button
                            onClick={() => {
                              if (onActionClick) {
                                onActionClick(act);
                              } else {
                                const route = act.route || (act.action === 'LAUNCH_SIMULATION' ? '/lab' : act.action === 'START_CHALLENGE' ? '/arena' : '/brainmap');
                                try {
                                  navigate(route);
                                } catch (e) {
                                  window.location.href = route;
                                }
                              }
                            }}
                            style={{
                              background: 'linear-gradient(135deg, #ec4899 0%, #d946ef 100%)',
                              color: '#fff',
                              border: 'none',
                              borderRadius: '6px',
                              padding: '6px 14px',
                              fontSize: '0.75rem',
                              fontWeight: 700,
                              cursor: 'pointer',
                              boxShadow: '0 2px 8px rgba(236, 72, 153, 0.4)'
                            }}
                          >
                            Launch Activity →
                          </button>
                        </div>
                      </div>
                    );
                  })()}
                </div>
              )}

              {(() => {
                if (!isUser && msg.turn_contract) {
                  return (
                    <AdaptiveResponseRenderer
                      contract={msg.turn_contract}
                      isStreaming={isAssistantStreaming}
                      rawText={text}
                      onActionClick={onActionClick}
                      onAnswerSubmit={(ans) => {
                        setInput(ans);
                      }}
                    />
                  );
                }

                let displayText = text;
                const anchor = msg.stage1?.mental_model_anchor;
                if (anchor && displayText.startsWith(anchor)) {
                  displayText = displayText.slice(anchor.length).trim();
                }
                return <div style={{ whiteSpace: 'pre-wrap' }}>{displayText}</div>;
              })()}

              {!msg.turn_contract && citations.length > 0 && (
                <div style={{ marginTop: '0.85rem', borderTop: '1px solid rgba(255,255,255,0.08)', paddingTop: '0.65rem' }}>
                  <div
                    style={{
                      fontSize: '0.7rem',
                      fontWeight: 800,
                      textTransform: 'uppercase',
                      letterSpacing: '1px',
                      color: '#38bdf8',
                      marginBottom: '0.35rem',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px',
                    }}
                  >
                    <span>📚</span> Curricular Citations
                  </div>
                  {citations.map((cite, idx) => (
                    <CurricularCitationCard key={idx} citation={cite} />
                  ))}
                </div>
              )}
            </div>
          );
        })}

        {isStreaming && (!messages.length || messages[messages.length - 1].role === 'user') && (
          <div
            style={{
              alignSelf: 'flex-start',
              color: '#38bdf8',
              fontSize: '0.85rem',
              display: 'flex',
              gap: '0.75rem',
              alignItems: 'center',
            }}
          >
            <LivingAiOrb size="sm" isStreaming={true} />
            <span>{companionInfo.name} is connecting with your cognitive state...</span>
          </div>
        )}
      </div>

      {/* ── Apple Liquid Glass Input Bar ── */}
      <div
        className="ob-liquid-glass-subtle"
        style={{
          padding: '0.85rem 1.2rem',
          borderTop: '1px solid rgba(255,255,255,0.08)',
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
          flexShrink: 0,
          margin: '0.6rem 1.2rem 1.2rem 1.2rem',
          borderRadius: '16px'
        }}
      >
        <div className="ob-tactile-grip" style={{ width: '18px', height: '26px', opacity: 0.35, flexShrink: 0 }} />
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Share your reasoning with Volt..."
          style={{
            flex: 1,
            padding: '0.75rem 1.1rem',
            borderRadius: '10px',
            border: '1px solid rgba(255,255,255,0.08)',
            background: 'rgba(0,0,0,0.25)',
            color: '#fff',
            fontSize: '0.95rem',
            outline: 'none',
            transition: 'border-color 0.3s ease',
          }}
          disabled={isStreaming}
        />
        <button
          onClick={handleSend}
          className="ob-btn-primary"
          style={{ padding: '0.6rem 1.4rem', minHeight: '40px', fontSize: '0.88rem', flexShrink: 0 }}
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
