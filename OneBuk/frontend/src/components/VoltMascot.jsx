import React, { useState, useEffect } from 'react';

/**
 * VoltMascot — OneBuk's Autonomous Cognitive Companion.
 * Directly synthesized from Reference Images 3 (QUIZY robot), 4 (companion speech bubble), and 5 (emotional state reactivity).
 *
 * @param {Object} props
 * @param {'idle'|'listening'|'thinking'|'explaining'|'celebrating'|'comforting'} [props.state='idle']
 * @param {string} [props.mood] - Student mood: 'frustrated', 'okay', 'ready'
 * @param {'vector'|'3d'} [props.variant='vector']
 * @param {'sm'|'md'|'lg'|'hero'} [props.size='md']
 * @param {string} [props.speechBubble] - Text to display in mascot's speech bubble
 * @param {Function} [props.onClick]
 */
export default function VoltMascot({
  state = 'idle',
  mood = '',
  variant = 'vector',
  size = 'md',
  speechBubble = null,
  onClick,
  style = {},
  className = ''
}) {
  const [blink, setBlink] = useState(false);

  // Map student mood to mascot cognitive state if mood is supplied
  const effectiveState = mood === 'frustrated'
    ? 'comforting'
    : mood === 'ready'
    ? 'celebrating'
    : mood === 'okay'
    ? 'explaining'
    : state;

  // Natural organic blinking interval
  useEffect(() => {
    const blinkInterval = setInterval(() => {
      setBlink(true);
      setTimeout(() => setBlink(false), 220);
    }, 4500 + Math.random() * 2000);

    return () => clearInterval(blinkInterval);
  }, []);

  // Visual dimension scaling
  const getScale = () => {
    switch (size) {
      case 'sm':
        return { px: 38, headTilt: 0, haloSize: 46 };
      case 'lg':
        return { px: 130, headTilt: effectiveState === 'listening' ? 5 : 0, haloSize: 150 };
      case 'hero':
        return { px: 220, headTilt: effectiveState === 'listening' ? 6 : 0, haloSize: 250 };
      case 'md':
      default:
        return { px: 74, headTilt: effectiveState === 'listening' ? 4 : 0, haloSize: 88 };
    }
  };

  const dims = getScale();

  // Color theme for eye / visor lighting based on state
  const getStateColors = () => {
    switch (effectiveState) {
      case 'thinking':
        return { visorGlow: 'rgba(168, 85, 247, 0.5)', eyeColor: '#c084fc', aura: '#a855f7' };
      case 'celebrating':
        return { visorGlow: 'rgba(16, 185, 129, 0.5)', eyeColor: '#34d399', aura: '#10b981' };
      case 'comforting':
        return { visorGlow: 'rgba(217, 70, 239, 0.45)', eyeColor: '#f0abfc', aura: '#d946ef' };
      case 'explaining':
        return { visorGlow: 'rgba(245, 158, 11, 0.45)', eyeColor: '#fbbf24', aura: '#f59e0b' };
      case 'listening':
        return { visorGlow: 'rgba(56, 189, 248, 0.6)', eyeColor: '#38bdf8', aura: '#0284c7' };
      case 'idle':
      default:
        return { visorGlow: 'rgba(56, 189, 248, 0.4)', eyeColor: '#38bdf8', aura: '#38bdf8' };
    }
  };

  const colors = getStateColors();

  // 3D Hero Studio Render Variant
  if (variant === '3d') {
    return (
      <div
        onClick={onClick}
        className={`ob-animate-bob ${className}`}
        style={{
          position: 'relative',
          display: 'inline-flex',
          flexDirection: 'column',
          alignItems: 'center',
          cursor: onClick ? 'pointer' : 'default',
          ...style
        }}
      >
        {/* Speech Bubble (from Image 4) */}
        {speechBubble && (
          <div
            className="ob-liquid-glass"
            style={{
              padding: '8px 14px',
              borderRadius: '16px',
              fontSize: '0.85rem',
              color: '#f8fafc',
              maxWidth: '260px',
              textAlign: 'center',
              marginBottom: '10px',
              boxShadow: '0 8px 24px rgba(0,0,0,0.3)',
              position: 'relative',
              lineHeight: 1.4
            }}
          >
            {speechBubble}
            {/* Pointer arrow */}
            <div
              style={{
                position: 'absolute',
                bottom: '-6px',
                left: '50%',
                transform: 'translateX(-50%) rotate(45deg)',
                width: '12px',
                height: '12px',
                background: 'rgba(15, 23, 42, 0.85)',
                borderRight: '1px solid rgba(255,255,255,0.12)',
                borderBottom: '1px solid rgba(255,255,255,0.12)'
              }}
            />
          </div>
        )}

        {/* 3D Image Wrapper with Holographic Pedestal Aura */}
        <div
          style={{
            width: `${dims.px}px`,
            height: `${dims.px}px`,
            borderRadius: '24px',
            position: 'relative',
            overflow: 'hidden',
            boxShadow: `0 12px 40px rgba(0, 0, 0, 0.6), 0 0 35px ${colors.visorGlow}`,
            border: '1px solid rgba(255, 255, 255, 0.15)',
            background: 'radial-gradient(circle at 50% 50%, rgba(30, 41, 59, 0.8) 0%, rgba(15, 23, 42, 0.95) 100%)'
          }}
        >
          <img
            src="/assets/mascot/volt_3d_hero.jpg"
            alt="Volt — OneBuk AI Companion"
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
              display: 'block'
            }}
          />

          {/* Frosted glass specular rim */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              pointerEvents: 'none',
              borderRadius: '24px',
              boxShadow: 'inset 0 1px 0 rgba(255, 255, 255, 0.35)'
            }}
          />
        </div>

        {/* Holographic Concentric Ground Rings (like Image 3 & Concept Art) */}
        <div
          style={{
            marginTop: '8px',
            width: `${dims.px * 0.8}px`,
            height: '14px',
            borderRadius: '50%',
            background: `radial-gradient(ellipse at center, ${colors.visorGlow} 0%, transparent 75%)`,
            filter: 'blur(3px)'
          }}
        />
      </div>
    );
  }

  // Interactive Animated Vector Mascot
  return (
    <div
      onClick={onClick}
      className={`ob-animate-bob ${className}`}
      style={{
        position: 'relative',
        display: 'inline-flex',
        flexDirection: 'column',
        alignItems: 'center',
        cursor: onClick ? 'pointer' : 'default',
        userSelect: 'none',
        ...style
      }}
    >
      {/* Speech Bubble */}
      {speechBubble && (
        <div
          className="ob-liquid-glass"
          style={{
            padding: '6px 12px',
            borderRadius: '12px',
            fontSize: '0.8rem',
            color: '#f8fafc',
            maxWidth: '220px',
            textAlign: 'center',
            marginBottom: '8px',
            boxShadow: '0 6px 20px rgba(0,0,0,0.3)',
            position: 'relative',
            lineHeight: 1.35
          }}
        >
          {speechBubble}
          <div
            style={{
              position: 'absolute',
              bottom: '-5px',
              left: '50%',
              transform: 'translateX(-50%) rotate(45deg)',
              width: '10px',
              height: '10px',
              background: 'rgba(15, 23, 42, 0.85)',
              borderRight: '1px solid rgba(255,255,255,0.12)',
              borderBottom: '1px solid rgba(255,255,255,0.12)'
            }}
          />
        </div>
      )}

      {/* SVG Vector Mascot Character */}
      <svg
        width={dims.px}
        height={dims.px * 1.05}
        viewBox="0 0 120 126"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{
          filter: `drop-shadow(0 6px 16px rgba(0,0,0,0.4)) drop-shadow(0 0 14px ${colors.visorGlow})`,
          transform: `rotate(${dims.headTilt}deg)`,
          transition: 'transform 0.3s ease'
        }}
      >
        <defs>
          {/* Ceramic Body Gradient */}
          <linearGradient id="bodyGrad" x1="20" y1="20" x2="100" y2="120" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="65%" stopColor="#e2e8f0" />
            <stop offset="100%" stopColor="#94a3b8" />
          </linearGradient>

          {/* Visor Obsidian Dark Glass */}
          <linearGradient id="visorGrad" x1="30" y1="25" x2="90" y2="65" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#1e293b" />
            <stop offset="100%" stopColor="#090d16" />
          </linearGradient>

          {/* Holographic Ring Accent */}
          <linearGradient id="accentRing" x1="0" y1="0" x2="120" y2="0" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#38bdf8" />
            <stop offset="50%" stopColor="#a855f7" />
            <stop offset="100%" stopColor="#38bdf8" />
          </linearGradient>
        </defs>

        {/* 1. Levitation Energy Base */}
        <ellipse cx="60" cy="118" rx="28" ry="5" fill="url(#accentRing)" opacity="0.6" />
        <ellipse cx="60" cy="118" rx="18" ry="3" fill="#ffffff" opacity="0.8" />

        {/* 2. White Ceramic Torso */}
        <path
          d="M42 70 C42 66 78 66 78 70 L72 104 C72 110 48 110 48 104 Z"
          fill="url(#bodyGrad)"
        />

        {/* Torso Glowing Energy Ring */}
        <path
          d="M46 92 C52 95 68 95 74 92"
          stroke={colors.eyeColor}
          strokeWidth="3"
          strokeLinecap="round"
          opacity="0.9"
        />

        {/* 3. Waving Left Arm (Approachable & Friendly) */}
        {effectiveState === 'celebrating' || size !== 'sm' ? (
          <path
            d="M80 72 C94 65 102 52 100 44 C98 38 90 40 86 48 L76 75"
            fill="url(#bodyGrad)"
            stroke="#cbd5e1"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        ) : null}

        {/* Right Arm */}
        <path
          d="M40 72 C30 78 24 88 26 96 C28 100 34 98 36 92 L44 76"
          fill="url(#bodyGrad)"
          stroke="#cbd5e1"
          strokeWidth="1.5"
          strokeLinecap="round"
        />

        {/* 4. Robot Head */}
        <rect
          x="22"
          y="16"
          width="76"
          height="56"
          rx="26"
          fill="url(#bodyGrad)"
          stroke="rgba(255,255,255,0.8)"
          strokeWidth="1.5"
        />

        {/* Ear Antennas / Audio Sensory Pods */}
        <rect x="16" y="34" width="7" height="18" rx="3.5" fill="url(#accentRing)" opacity="0.9" />
        <rect x="97" y="34" width="7" height="18" rx="3.5" fill="url(#accentRing)" opacity="0.9" />

        {/* 5. Curved Obsidian Visor */}
        <rect
          x="28"
          y="22"
          width="64"
          height="42"
          rx="18"
          fill="url(#visorGrad)"
          stroke="rgba(255,255,255,0.15)"
          strokeWidth="1"
        />

        {/* Visor Glass Specular Light Arc */}
        <path
          d="M36 26 Q60 30 84 26"
          stroke="rgba(255, 255, 255, 0.4)"
          strokeWidth="2"
          strokeLinecap="round"
        />

        {/* 6. Digital LED Eyes (Expression Reactivity) */}
        {blink ? (
          // Blinking Eyes (flat horizontal line)
          <>
            <line x1="42" y1="42" x2="52" y2="42" stroke={colors.eyeColor} strokeWidth="3" strokeLinecap="round" />
            <line x1="68" y1="42" x2="78" y2="42" stroke={colors.eyeColor} strokeWidth="3" strokeLinecap="round" />
          </>
        ) : effectiveState === 'celebrating' ? (
          // Happy Arcs (^ ^)
          <>
            <path d="M41 44 Q46 36 51 44" stroke={colors.eyeColor} strokeWidth="3.5" strokeLinecap="round" fill="none" />
            <path d="M69 44 Q74 36 79 44" stroke={colors.eyeColor} strokeWidth="3.5" strokeLinecap="round" fill="none" />
          </>
        ) : effectiveState === 'thinking' ? (
          // Concentric Thinking Circles / Spiral
          <>
            <circle cx="46" cy="42" r="5" stroke={colors.eyeColor} strokeWidth="2.5" fill="none" strokeDasharray="4 2" />
            <circle cx="74" cy="42" r="5" stroke={colors.eyeColor} strokeWidth="2.5" fill="none" strokeDasharray="4 2" />
          </>
        ) : effectiveState === 'comforting' ? (
          // Warm sympathetic round eyes
          <>
            <circle cx="46" cy="42" r="4.5" fill={colors.eyeColor} />
            <circle cx="74" cy="42" r="4.5" fill={colors.eyeColor} />
          </>
        ) : (
          // Default / Curious Rounded Rect Eyes
          <>
            <rect x="42" y="37" width="9" height="11" rx="4.5" fill={colors.eyeColor} />
            <rect x="69" y="37" width="9" height="11" rx="4.5" fill={colors.eyeColor} />
          </>
        )}

        {/* 7. Cheerful Digital Mouth Arc */}
        {effectiveState !== 'thinking' && (
          <path
            d="M54 53 Q60 58 66 53"
            stroke={colors.eyeColor}
            strokeWidth="2.5"
            strokeLinecap="round"
            fill="none"
          />
        )}
      </svg>
    </div>
  );
}
