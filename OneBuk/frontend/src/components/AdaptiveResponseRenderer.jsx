import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

/**
 * AdaptiveResponseRenderer
 * ========================
 * Client-side cognitive output presentation engine.
 * Renders the 14 composable educational patterns using structured ResponseBlocks:
 * - Direct Answer, Concept Reveal, Stepwise Build, Worked Example, Compare & Connect,
 *   Visual Model, Guided Discovery, Retrieval Practice, Misconception Repair, Knowledge Map,
 *   Learning Roadmap, Mastery Review, Reflection & Transfer, Activity Launch.
 *
 * Touch target standard: >= 44px for primary interactive elements.
 * Screen optimization: Desktop and 7-inch Raspberry Pi touchscreen.
 */
export default function AdaptiveResponseRenderer({
  contract,
  isStreaming = false,
  rawText = '',
  onActionClick = null,
  onAnswerSubmit = null
}) {
  const navigate = useNavigate();
  const [studentInput, setStudentInput] = useState('');
  const [submittedAnswer, setSubmittedAnswer] = useState(null);
  const [showHint, setShowHint] = useState(false);

  // If still streaming tokens and no finalized contract yet, render progressive live stream
  if (!contract || (!contract.response_blocks && isStreaming)) {
    return (
      <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.65, color: '#f8fafc' }}>
        {rawText}
        {isStreaming && (
          <span
            style={{
              display: 'inline-block',
              width: '8px',
              height: '16px',
              marginLeft: '4px',
              background: '#38bdf8',
              verticalAlign: 'middle',
              animation: 'ob-pulse 1s infinite'
            }}
          />
        )}
      </div>
    );
  }

  const {
    output_pattern = 'CONCEPT_REVEAL',
    topic_label = '',
    concept_id = '',
    strategy = '',
    scaffolding_level = 'MODERATE',
    response_blocks = [],
    check_question = null,
    activity_reference = null,
    validation_warnings = []
  } = contract;

  const handleLaunchActivity = (act) => {
    if (onActionClick) {
      onActionClick(act);
    } else {
      const route = act.route || '/activities';
      try {
        navigate(route);
      } catch (e) {
        window.location.href = route;
      }
    }
  };

  const handleCheckSubmit = (e) => {
    e.preventDefault();
    if (!studentInput.trim()) return;
    setSubmittedAnswer(studentInput);
    if (onAnswerSubmit) {
      onAnswerSubmit(studentInput);
    }
  };

  return (
    <div
      className={`adaptive-response-container pattern-${output_pattern.toLowerCase()}`}
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: '0.9rem',
        color: '#f8fafc',
        lineHeight: 1.6,
        width: '100%'
      }}
    >
      {/* Pattern Badge Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '8px',
          paddingBottom: '0.5rem',
          borderBottom: '1px solid rgba(255, 255, 255, 0.08)'
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span
            style={{
              fontSize: '0.68rem',
              fontWeight: 800,
              textTransform: 'uppercase',
              letterSpacing: '0.6px',
              padding: '2px 8px',
              borderRadius: '6px',
              background: 'rgba(56, 189, 248, 0.15)',
              color: '#38bdf8',
              border: '1px solid rgba(56, 189, 248, 0.3)'
            }}
          >
            {output_pattern.replace(/_/g, ' ')}
          </span>
          {topic_label && (
            <span style={{ fontSize: '0.75rem', color: '#94a3b8', fontWeight: 600 }}>
              {topic_label} {concept_id ? `(${concept_id})` : ''}
            </span>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {scaffolding_level && (
            <span
              style={{
                fontSize: '0.65rem',
                color: scaffolding_level === 'HIGH' ? '#f43f5e' : scaffolding_level === 'LOW' ? '#10b981' : '#f59e0b',
                background: 'rgba(255,255,255,0.05)',
                padding: '2px 6px',
                borderRadius: '4px',
                fontWeight: 700
              }}
            >
              Scaffold: {scaffolding_level}
            </span>
          )}
        </div>
      </div>

      {/* Render Response Blocks */}
      {response_blocks.map((block, idx) => {
        const { block_type, title, content, metadata = {} } = block;

        switch (block_type) {
          case 'HEADER':
            return (
              <div
                key={idx}
                style={{
                  padding: '0.4rem 0',
                  borderBottom: '1px dashed rgba(255,255,255,0.1)'
                }}
              >
                {title && (
                  <h4 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 800, color: '#f8fafc' }}>
                    {title}
                  </h4>
                )}
                {content && (
                  <p style={{ margin: '0.2rem 0 0', fontSize: '0.82rem', color: '#94a3b8' }}>
                    {content}
                  </p>
                )}
              </div>
            );

          case 'CENTRAL_IDEA':
            if (!content || !content.trim()) return null;
            return (
              <div
                key={idx}
                style={{
                  background: 'linear-gradient(135deg, rgba(56, 189, 248, 0.12) 0%, rgba(37, 99, 235, 0.08) 100%)',
                  border: '1px solid rgba(56, 189, 248, 0.35)',
                  borderRadius: '12px',
                  padding: '0.85rem 1.1rem',
                  boxShadow: '0 4px 16px rgba(0,0,0,0.2)'
                }}
              >
                {title && (
                  <div
                    style={{
                      fontSize: '0.72rem',
                      fontWeight: 800,
                      textTransform: 'uppercase',
                      color: '#38bdf8',
                      marginBottom: '0.35rem',
                      letterSpacing: '0.5px'
                    }}
                  >
                    💡 {title}
                  </div>
                )}
                <div style={{ fontSize: '1rem', fontWeight: 600, color: '#f0fdf4', lineHeight: 1.55 }}>
                  {content}
                </div>
              </div>
            );

          case 'STEP':
            return (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  gap: '12px',
                  background: 'rgba(255, 255, 255, 0.03)',
                  border: '1px solid rgba(255, 255, 255, 0.08)',
                  borderRadius: '10px',
                  padding: '0.75rem 1rem'
                }}
              >
                <div
                  style={{
                    minWidth: '28px',
                    height: '28px',
                    borderRadius: '8px',
                    background: 'rgba(56, 189, 248, 0.15)',
                    color: '#38bdf8',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 800,
                    fontSize: '0.8rem',
                    flexShrink: 0
                  }}
                >
                  {idx + 1}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  {title && (
                    <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#e2e8f0', marginBottom: '0.2rem' }}>
                      {title}
                    </div>
                  )}
                  <div style={{ fontSize: '0.92rem', color: '#cbd5e1', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
                    {content}
                  </div>
                </div>
              </div>
            );

          case 'WORKED_EXAMPLE':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(16, 185, 129, 0.08)',
                  border: '1px solid rgba(16, 185, 129, 0.25)',
                  borderRadius: '12px',
                  padding: '0.85rem 1.1rem'
                }}
              >
                {title && (
                  <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#34d399', marginBottom: '0.4rem' }}>
                    📐 {title}
                  </div>
                )}
                <div style={{ fontSize: '0.94rem', color: '#f8fafc', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                  {content}
                </div>
              </div>
            );

          case 'COMPARISON_TABLE':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(30, 41, 59, 0.6)',
                  border: '1px solid rgba(255, 255, 255, 0.12)',
                  borderRadius: '10px',
                  padding: '0.8rem 1rem',
                  overflowX: 'auto'
                }}
              >
                {title && (
                  <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#c084fc', marginBottom: '0.4rem' }}>
                    ⚖️ {title}
                  </div>
                )}
                <div style={{ fontSize: '0.9rem', color: '#e2e8f0', whiteSpace: 'pre-wrap' }}>
                  {content}
                </div>
              </div>
            );

          case 'MENTAL_MODEL_ANALOGY':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(251, 191, 36, 0.08)',
                  border: '1px solid rgba(251, 191, 36, 0.25)',
                  borderRadius: '12px',
                  padding: '0.8rem 1.1rem'
                }}
              >
                <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#fbbf24', marginBottom: '0.3rem' }}>
                  ✨ Mental Model & Everyday Analogy
                </div>
                <div style={{ fontSize: '0.92rem', color: '#fef08a', fontStyle: 'italic', lineHeight: 1.55 }}>
                  "{content}"
                </div>
              </div>
            );

          case 'VISUAL_MODEL':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(56, 189, 248, 0.3)',
                  borderRadius: '12px',
                  padding: '0.9rem 1.1rem'
                }}
              >
                {title && (
                  <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#38bdf8', marginBottom: '0.4rem' }}>
                    🔭 {title}
                  </div>
                )}
                <div style={{ fontSize: '0.92rem', color: '#e2e8f0', lineHeight: 1.6, whiteSpace: 'pre-wrap' }}>
                  {content}
                </div>
              </div>
            );

          case 'MISCONCEPTION_CONTRAST':
            return (
              <div
                key={idx}
                style={{
                  display: 'grid',
                  gridTemplateColumns: '1fr',
                  gap: '8px',
                  background: 'rgba(244, 63, 94, 0.06)',
                  border: '1px solid rgba(244, 63, 94, 0.25)',
                  borderRadius: '12px',
                  padding: '0.85rem 1.1rem'
                }}
              >
                <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#fb7185' }}>
                  ⚠️ Misconception vs Physical Reality
                </div>
                <div style={{ fontSize: '0.92rem', color: '#ffe4e6', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                  {content}
                </div>
              </div>
            );

          case 'ROADMAP_LIST':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(15, 23, 42, 0.65)',
                  border: '1px solid rgba(255, 255, 255, 0.1)',
                  borderRadius: '12px',
                  padding: '0.85rem 1.1rem'
                }}
              >
                {title && (
                  <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#38bdf8', marginBottom: '0.4rem' }}>
                    🗺️ {title}
                  </div>
                )}
                <div style={{ fontSize: '0.92rem', color: '#cbd5e1', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                  {content}
                </div>
              </div>
            );

          case 'MASTERY_METRICS':
            return (
              <div
                key={idx}
                style={{
                  background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.8) 100%)',
                  border: '1px solid rgba(56, 189, 248, 0.3)',
                  borderRadius: '12px',
                  padding: '0.9rem 1.1rem'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#38bdf8' }}>
                    📊 Cognitive Mastery Assessment
                  </span>
                  {metadata.mastery_score !== undefined && (
                    <span style={{ fontSize: '0.82rem', fontWeight: 800, color: '#34d399' }}>
                      {Math.round(metadata.mastery_score)}% Demonstrated
                    </span>
                  )}
                </div>
                <div style={{ fontSize: '0.9rem', color: '#e2e8f0', whiteSpace: 'pre-wrap', lineHeight: 1.5 }}>
                  {content}
                </div>
              </div>
            );

          case 'ACTIVITY_CARD':
            const act = metadata.facility ? metadata : (activity_reference || {});
            const isReady = act.status === 'READY';

            return (
              <div
                key={idx}
                style={{
                  background: isReady
                    ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.12) 0%, rgba(168, 85, 247, 0.10) 100%)'
                    : 'rgba(245, 158, 11, 0.08)',
                  border: `1px solid ${isReady ? 'rgba(236, 72, 153, 0.35)' : 'rgba(245, 158, 11, 0.3)'}`,
                  borderRadius: '14px',
                  padding: '1rem 1.2rem',
                  marginTop: '0.2rem'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.4rem', gap: '8px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <span style={{ fontSize: '1.1rem' }}>{isReady ? '🚀' : '⏳'}</span>
                    <div>
                      <div style={{ fontSize: '0.92rem', fontWeight: 800, color: '#f8fafc' }}>
                        {act.title || title || 'Interactive Workbench'}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
                        Facility: {act.facility || 'simulation'}
                      </div>
                    </div>
                  </div>
                  <span
                    style={{
                      fontSize: '0.68rem',
                      fontWeight: 800,
                      padding: '3px 8px',
                      borderRadius: '6px',
                      background: isReady ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                      color: isReady ? '#34d399' : '#fbbf24',
                      border: `1px solid ${isReady ? 'rgba(16, 185, 129, 0.3)' : 'rgba(245, 158, 11, 0.3)'}`
                    }}
                  >
                    {act.status || (isReady ? 'READY' : 'UNAVAILABLE')}
                  </span>
                </div>

                <p style={{ margin: '0.4rem 0 0.8rem', fontSize: '0.84rem', color: '#cbd5e1', lineHeight: 1.5 }}>
                  {act.description || content}
                </p>

                {isReady ? (
                  <button
                    onClick={() => handleLaunchActivity(act)}
                    style={{
                      minHeight: '44px',
                      width: '100%',
                      background: 'linear-gradient(135deg, #ec4899 0%, #d946ef 100%)',
                      border: 'none',
                      borderRadius: '8px',
                      color: '#fff',
                      fontWeight: 700,
                      fontSize: '0.88rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '8px',
                      boxShadow: '0 4px 14px rgba(236, 72, 153, 0.35)',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    Launch Interactive Workbench →
                  </button>
                ) : (
                  <div>
                    <div style={{ fontSize: '0.76rem', color: '#fbbf24', marginBottom: '0.5rem' }}>
                      {act.rationale || 'This activity is currently not compiled for offline use.'}
                    </div>
                    {act.supported_alternatives && act.supported_alternatives.length > 0 && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                        {act.supported_alternatives.map((alt, aIdx) => (
                          <span
                            key={aIdx}
                            style={{
                              fontSize: '0.72rem',
                              padding: '3px 8px',
                              borderRadius: '4px',
                              background: 'rgba(255,255,255,0.06)',
                              color: '#94a3b8'
                            }}
                          >
                            • {alt}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );

          case 'CHECK_QUESTION':
            return (
              <div
                key={idx}
                style={{
                  background: 'rgba(56, 189, 248, 0.08)',
                  border: '1px solid rgba(56, 189, 248, 0.25)',
                  borderRadius: '12px',
                  padding: '0.9rem 1.1rem',
                  marginTop: '0.4rem'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.4rem' }}>
                  <span style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', color: '#38bdf8' }}>
                    ❓ Check Your Understanding
                  </span>
                  {metadata.hint && (
                    <button
                      onClick={() => setShowHint(!showHint)}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: '#94a3b8',
                        fontSize: '0.72rem',
                        cursor: 'pointer',
                        minHeight: '28px'
                      }}
                    >
                      {showHint ? 'Hide Hint' : 'Show Hint'}
                    </button>
                  )}
                </div>

                <div style={{ fontSize: '0.94rem', fontWeight: 600, color: '#f8fafc', marginBottom: '0.6rem', lineHeight: 1.5 }}>
                  {content}
                </div>

                {showHint && metadata.hint && (
                  <div
                    style={{
                      background: 'rgba(251, 191, 36, 0.1)',
                      border: '1px dashed rgba(251, 191, 36, 0.3)',
                      borderRadius: '6px',
                      padding: '0.5rem 0.8rem',
                      fontSize: '0.8rem',
                      color: '#fbbf24',
                      marginBottom: '0.6rem'
                    }}
                  >
                    💡 Hint: {metadata.hint}
                  </div>
                )}

                {/* Response interaction form */}
                {!submittedAnswer ? (
                  <form onSubmit={handleCheckSubmit} style={{ display: 'flex', gap: '8px', marginTop: '0.4rem' }}>
                    <input
                      type="text"
                      value={studentInput}
                      onChange={(e) => setStudentInput(e.target.value)}
                      placeholder="Type your explanation or answer..."
                      style={{
                        flex: 1,
                        minHeight: '44px',
                        background: 'rgba(15, 23, 42, 0.8)',
                        border: '1px solid rgba(255,255,255,0.15)',
                        borderRadius: '8px',
                        padding: '0 0.8rem',
                        color: '#f8fafc',
                        fontSize: '0.88rem',
                        outline: 'none'
                      }}
                    />
                    <button
                      type="submit"
                      style={{
                        minHeight: '44px',
                        minWidth: '80px',
                        background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
                        border: 'none',
                        borderRadius: '8px',
                        color: '#fff',
                        fontWeight: 700,
                        fontSize: '0.84rem',
                        cursor: 'pointer'
                      }}
                    >
                      Check →
                    </button>
                  </form>
                ) : (
                  <div
                    style={{
                      background: 'rgba(16, 185, 129, 0.12)',
                      border: '1px solid rgba(16, 185, 129, 0.3)',
                      borderRadius: '8px',
                      padding: '0.6rem 0.9rem',
                      fontSize: '0.85rem',
                      color: '#34d399'
                    }}
                  >
                    ✓ Your answer recorded: "{submittedAnswer}"
                  </div>
                )}
              </div>
            );

          case 'CITATIONS':
            if (!content || !content.trim()) return null;
            return (
              <div
                key={idx}
                style={{
                  marginTop: '0.4rem',
                  paddingTop: '0.6rem',
                  borderTop: '1px solid rgba(255, 255, 255, 0.08)'
                }}
              >
                <div style={{ fontSize: '0.7rem', fontWeight: 800, textTransform: 'uppercase', color: '#38bdf8', marginBottom: '0.3rem' }}>
                  📚 Authoritative Curriculum Citations
                </div>
                <div style={{ fontSize: '0.82rem', color: '#94a3b8', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
                  {content}
                </div>
              </div>
            );

          case 'PLAIN_EXPLANATION':
          default:
            return (
              <div
                key={idx}
                style={{
                  fontSize: '0.95rem',
                  lineHeight: 1.65,
                  color: '#e2e8f0',
                  whiteSpace: 'pre-wrap'
                }}
              >
                {title && (
                  <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#38bdf8', marginBottom: '0.2rem' }}>
                    {title}
                  </div>
                )}
                {content}
              </div>
            );
        }
      })}

      {/* Warnings & Diagnostics */}
      {validation_warnings && validation_warnings.length > 0 && (
        <div
          style={{
            fontSize: '0.72rem',
            color: '#fbbf24',
            background: 'rgba(245, 158, 11, 0.08)',
            border: '1px dashed rgba(245, 158, 11, 0.25)',
            borderRadius: '6px',
            padding: '4px 8px'
          }}
        >
          ⚠️ {validation_warnings.join(' ')}
        </div>
      )}
    </div>
  );
}
