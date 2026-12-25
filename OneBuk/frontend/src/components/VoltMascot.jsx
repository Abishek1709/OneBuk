import React from 'react';

/**
 * TutorIndicator (legacy VoltMascot export) — Clean, minimal OS tutor badge.
 * Replaces the legacy multi-mascot character images with a calm status indicator.
 */
export default function VoltMascot({
  state = 'idle',
  mood = '',
  size = 'md',
  speechBubble = null,
  onClick,
  style = {},
  className = ''
}) {
  const effectiveState = mood === 'frustrated'
    ? 'comforting'
    : mood === 'ready'
    ? 'celebrating'
    : mood === 'okay'
    ? 'explaining'
    : state;

  const sizePx = size === 'sm' ? 28 : size === 'lg' ? 52 : size === 'hero' ? 64 : 38;

  const toneMap = {
    thinking: { bg: '#E6EFEA', border: '#3B6E5C', dot: '#3B6E5C' },
    explaining: { bg: '#E6EFEA', border: '#2E7D5B', dot: '#2E7D5B' },
    celebrating: { bg: '#E6EFEA', border: '#2E7D5B', dot: '#2E7D5B' },
    comforting: { bg: '#F5ECE2', border: '#B45309', dot: '#B45309' },
    idle: { bg: '#EAE7DF', border: '#CCC6BA', dot: '#3B6E5C' }
  };
  const tone = toneMap[effectiveState] || toneMap.idle;

  return (
    <div
      onClick={onClick}
      className={className}
      style={{
        display: 'inline-flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '8px',
        cursor: onClick ? 'pointer' : 'default',
        ...style
      }}
    >
      <div
        style={{
          width: `${sizePx}px`,
          height: `${sizePx}px`,
          borderRadius: '10px',
          background: tone.bg,
          border: `1.5px solid ${tone.border}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0
        }}
      >
        <span
          style={{
            width: `${Math.max(8, Math.round(sizePx * 0.28))}px`,
            height: `${Math.max(8, Math.round(sizePx * 0.28))}px`,
            borderRadius: '99px',
            background: tone.dot
          }}
        />
      </div>

      {speechBubble && (
        <div
          style={{
            background: '#FAF9F5',
            border: '1px solid #DDD8CE',
            color: '#22252A',
            fontSize: '12px',
            fontWeight: 500,
            padding: '6px 12px',
            borderRadius: '8px',
            maxWidth: '280px',
            lineHeight: 1.4
          }}
        >
          {speechBubble}
        </div>
      )}
    </div>
  );
}
