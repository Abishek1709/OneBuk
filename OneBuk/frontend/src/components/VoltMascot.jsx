import React, { useState, useEffect } from 'react';

/**
 * VoltMascot / MascotCompanion — OneBuk's Autonomous Fantasy Learning Companion.
 * Supports multiple fantasy characters:
 * - 'dragon': Lumi, the Celestial Starlight Dragon (default)
 * - 'peter_pan': Pip, the Astral Peter Pan Sprite
 * - 'lego': Brickley, the Lego-Style Wizard Scholar
 * - 'robot': Volt, the Legacy Robotic Companion
 *
 * @param {Object} props
 * @param {'dragon'|'peter_pan'|'lego'|'robot'} [props.character]
 * @param {'idle'|'listening'|'thinking'|'explaining'|'celebrating'|'comforting'} [props.state='idle']
 * @param {string} [props.mood] - Student mood: 'frustrated', 'okay', 'ready'
 * @param {'vector'|'3d'} [props.variant='vector']
 * @param {'sm'|'md'|'lg'|'hero'} [props.size='md']
 * @param {string} [props.speechBubble] - Text to display in mascot's speech bubble
 * @param {Function} [props.onClick]
 */
export default function VoltMascot({
  character = null,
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
  const activeChar = character || localStorage.getItem('companion_character') || 'dragon';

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
        return { px: 44, headTilt: 0, haloSize: 52 };
      case 'lg':
        return { px: 140, headTilt: effectiveState === 'listening' ? 5 : 0, haloSize: 160 };
      case 'hero':
        return { px: 220, headTilt: effectiveState === 'listening' ? 6 : 0, haloSize: 250 };
      case 'md':
      default:
        return { px: 84, headTilt: effectiveState === 'listening' ? 4 : 0, haloSize: 96 };
    }
  };

  const dims = getScale();

  // Color theme for eye / visor lighting based on state
  const getStateColors = () => {
    switch (effectiveState) {
      case 'thinking':
        return { glow: 'rgba(168, 85, 247, 0.5)', eyeColor: '#c084fc', aura: '#a855f7' };
      case 'celebrating':
        return { glow: 'rgba(16, 185, 129, 0.5)', eyeColor: '#34d399', aura: '#10b981' };
      case 'comforting':
        return { glow: 'rgba(217, 70, 239, 0.45)', eyeColor: '#f0abfc', aura: '#d946ef' };
      case 'explaining':
        return { glow: 'rgba(245, 158, 11, 0.45)', eyeColor: '#fbbf24', aura: '#f59e0b' };
      case 'listening':
        return { glow: 'rgba(56, 189, 248, 0.6)', eyeColor: '#38bdf8', aura: '#0284c7' };
      case 'idle':
      default:
        return { glow: 'rgba(192, 132, 252, 0.45)', eyeColor: '#38bdf8', aura: '#c084fc' };
    }
  };

  const colors = getStateColors();

  const get3DAsset = () => {
    switch (activeChar) {
      case 'peter_pan':
        return {
          src: '/assets/mascot/peter_pan_pip.jpg',
          name: 'Pip — The Astral Explorer Sprite',
          glow: 'rgba(16, 185, 129, 0.45)'
        };
      case 'lego':
        return {
          src: '/assets/mascot/lego_brickley.jpg',
          name: 'Brickley — The Lego Wizard Scholar',
          glow: 'rgba(59, 130, 246, 0.45)'
        };
      case 'robot':
        return {
          src: '/assets/mascot/volt_3d_hero.jpg',
          name: 'Volt — OneBuk AI Companion',
          glow: 'rgba(56, 189, 248, 0.45)'
        };
      case 'dragon':
      default:
        return {
          src: '/assets/mascot/dragon_lumi.jpg',
          name: 'Lumi — The Celestial Starlight Dragon',
          glow: 'rgba(192, 132, 252, 0.55)'
        };
    }
  };

  const asset3d = get3DAsset();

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
        {/* Speech Bubble */}
        {speechBubble && (
          <div
            className="ob-liquid-glass"
            style={{
              padding: '8px 14px',
              borderRadius: '16px',
              fontSize: '0.85rem',
              color: '#f8fafc',
              maxWidth: '270px',
              textAlign: 'center',
              marginBottom: '10px',
              boxShadow: '0 8px 24px rgba(0,0,0,0.3)',
              position: 'relative',
              lineHeight: 1.4
            }}
          >
            {speechBubble}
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
            borderRadius: dims.px <= 48 ? '14px' : '24px',
            position: 'relative',
            overflow: 'hidden',
            boxShadow: `0 14px 44px rgba(0, 0, 0, 0.6), 0 0 35px ${asset3d.glow}`,
            border: '1px solid rgba(255, 255, 255, 0.18)',
            background: 'radial-gradient(circle at 50% 50%, rgba(30, 41, 59, 0.8) 0%, rgba(15, 23, 42, 0.95) 100%)'
          }}
        >
          <img
            src={asset3d.src}
            alt={asset3d.name}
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

        {/* Holographic Ground Glow */}
        <div
          style={{
            marginTop: '8px',
            width: `${dims.px * 0.8}px`,
            height: '14px',
            borderRadius: '50%',
            background: `radial-gradient(ellipse at center, ${asset3d.glow} 0%, transparent 75%)`,
            filter: 'blur(3px)'
          }}
        />
      </div>
    );
  }

  // ─────────────────────────────────────────────
  // Vector SVG Rendering for Fantasy Creatures
  // ─────────────────────────────────────────────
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

      {/* SVG Character Switcher */}
      {activeChar === 'dragon' ? (
        /* 🐉 LUMI: Celestial Starlight Baby Dragon */
        <svg
          width={dims.px}
          height={dims.px * 1.05}
          viewBox="0 0 120 126"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          style={{
            filter: `drop-shadow(0 6px 16px rgba(0,0,0,0.4)) drop-shadow(0 0 14px ${colors.glow})`,
            transform: `rotate(${dims.headTilt}deg)`,
            transition: 'transform 0.3s ease'
          }}
        >
          <defs>
            <linearGradient id="dragonBody" x1="20" y1="20" x2="100" y2="120" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#e9d5ff" />
              <stop offset="60%" stopColor="#c084fc" />
              <stop offset="100%" stopColor="#9333ea" />
            </linearGradient>
            <linearGradient id="dragonBelly" x1="40" y1="60" x2="80" y2="110" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#a5f3fc" />
              <stop offset="100%" stopColor="#38bdf8" />
            </linearGradient>
            <linearGradient id="crystalWing" x1="0" y1="0" x2="50" y2="50" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="rgba(255, 255, 255, 0.9)" />
              <stop offset="50%" stopColor="rgba(192, 132, 252, 0.7)" />
              <stop offset="100%" stopColor="rgba(56, 189, 248, 0.6)" />
            </linearGradient>
            <linearGradient id="goldHorns" x1="0" y1="0" x2="20" y2="30" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#fef08a" />
              <stop offset="100%" stopColor="#eab308" />
            </linearGradient>
          </defs>

          {/* Floating Starlight Platform */}
          <ellipse cx="60" cy="118" rx="28" ry="5" fill="#a855f7" opacity="0.6" />
          <ellipse cx="60" cy="118" rx="16" ry="2.5" fill="#38bdf8" opacity="0.8" />

          {/* Left Crystal Wing */}
          <path
            d="M36 62 C18 42 10 52 14 68 C18 78 32 76 38 72 Z"
            fill="url(#crystalWing)"
            stroke="rgba(255,255,255,0.7)"
            strokeWidth="1"
          />
          {/* Right Crystal Wing */}
          <path
            d="M84 62 C102 42 110 52 106 68 C102 78 88 76 82 72 Z"
            fill="url(#crystalWing)"
            stroke="rgba(255,255,255,0.7)"
            strokeWidth="1"
          />

          {/* Chubby Dragon Body */}
          <path
            d="M40 68 C36 84 42 108 60 108 C78 108 84 84 80 68 Z"
            fill="url(#dragonBody)"
          />

          {/* Glowing Cyan Underbelly */}
          <path
            d="M48 74 C45 88 50 102 60 102 C70 102 75 88 72 74 Z"
            fill="url(#dragonBelly)"
            opacity="0.95"
          />

          {/* Cute Little Tail with Star Spark */}
          <path
            d="M38 100 Q20 106 24 94 Q26 88 32 92"
            stroke="url(#dragonBody)"
            strokeWidth="5"
            strokeLinecap="round"
            fill="none"
          />
          <circle cx="23" cy="94" r="3" fill="#fde047" />

          {/* Dragon Head */}
          <circle cx="60" cy="46" r="28" fill="url(#dragonBody)" />

          {/* Little Golden Horns */}
          <path d="M42 28 Q44 14 50 18 Q48 26 46 30 Z" fill="url(#goldHorns)" />
          <path d="M78 28 Q76 14 70 18 Q72 26 74 30 Z" fill="url(#goldHorns)" />

          {/* Cheeks blush */}
          <circle cx="44" cy="54" r="5" fill="#f472b6" opacity="0.45" />
          <circle cx="76" cy="54" r="5" fill="#f472b6" opacity="0.45" />

          {/* Starry Inquisitive Eyes */}
          {blink ? (
            <>
              <line x1="44" y1="46" x2="54" y2="46" stroke="#ffffff" strokeWidth="3" strokeLinecap="round" />
              <line x1="66" y1="46" x2="76" y2="46" stroke="#ffffff" strokeWidth="3" strokeLinecap="round" />
            </>
          ) : effectiveState === 'celebrating' ? (
            <>
              <path d="M43 47 Q49 39 55 47" stroke="#ffffff" strokeWidth="3.5" strokeLinecap="round" fill="none" />
              <path d="M65 47 Q71 39 77 47" stroke="#ffffff" strokeWidth="3.5" strokeLinecap="round" fill="none" />
            </>
          ) : (
            <>
              {/* Left Eye */}
              <ellipse cx="49" cy="44" rx="6" ry="7.5" fill="#1e1b4b" />
              <circle cx="47" cy="42" r="2.5" fill="#ffffff" />
              <circle cx="51" cy="47" r="1.2" fill="#38bdf8" />
              {/* Right Eye */}
              <ellipse cx="71" cy="44" rx="6" ry="7.5" fill="#1e1b4b" />
              <circle cx="69" cy="42" r="2.5" fill="#ffffff" />
              <circle cx="73" cy="47" r="1.2" fill="#38bdf8" />
            </>
          )}

          {/* Cheerful Snout & Mouth */}
          <ellipse cx="60" cy="54" rx="9" ry="5" fill="#d8b4fe" opacity="0.8" />
          <circle cx="58" cy="53" r="1" fill="#7e22ce" />
          <circle cx="62" cy="53" r="1" fill="#7e22ce" />
          <path d="M56 56 Q60 60 64 56" stroke="#7e22ce" strokeWidth="1.8" strokeLinecap="round" fill="none" />
        </svg>
      ) : activeChar === 'peter_pan' ? (
        /* 🧚 PIP: Peter Pan Astral Sprite */
        <svg
          width={dims.px}
          height={dims.px * 1.05}
          viewBox="0 0 120 126"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          style={{
            filter: `drop-shadow(0 6px 16px rgba(0,0,0,0.4)) drop-shadow(0 0 14px ${colors.glow})`,
            transform: `rotate(${dims.headTilt}deg)`,
            transition: 'transform 0.3s ease'
          }}
        >
          {/* Shimmering Dragonfly Wings */}
          <ellipse cx="36" cy="56" rx="20" ry="8" fill="rgba(167, 243, 208, 0.6)" stroke="#34d399" strokeWidth="1" transform="rotate(-25 36 56)" />
          <ellipse cx="84" cy="56" rx="20" ry="8" fill="rgba(167, 243, 208, 0.6)" stroke="#34d399" strokeWidth="1" transform="rotate(25 84 56)" />

          {/* Leaf Explorer Tunic */}
          <path d="M44 68 L60 104 L76 68 Z" fill="#16a34a" />
          <rect x="42" y="80" width="36" height="6" rx="3" fill="#b45309" />

          {/* Sprite Head */}
          <circle cx="60" cy="46" r="22" fill="#fed7aa" />

          {/* Tousled Hair & Jaunty Green Cap */}
          <path d="M38 42 C40 24 78 24 82 42 Z" fill="#78350f" />
          <path d="M36 38 C40 18 72 14 84 28 C80 20 64 12 50 16 Z" fill="#22c55e" />
          {/* Golden Feather */}
          <path d="M70 20 Q84 8 82 4 Q74 12 70 20" stroke="#facc15" strokeWidth="3.5" strokeLinecap="round" fill="#fde047" />

          {/* Pointed Elf Ears */}
          <polygon points="36,46 30,42 36,50" fill="#fed7aa" />
          <polygon points="84,46 90,42 84,50" fill="#fed7aa" />

          {/* Emerald Eyes */}
          {blink ? (
            <>
              <line x1="47" y1="46" x2="55" y2="46" stroke="#166534" strokeWidth="2.5" strokeLinecap="round" />
              <line x1="65" y1="46" x2="73" y2="46" stroke="#166534" strokeWidth="2.5" strokeLinecap="round" />
            </>
          ) : (
            <>
              <circle cx="51" cy="46" r="4.5" fill="#16a34a" />
              <circle cx="50" cy="45" r="1.5" fill="#ffffff" />
              <circle cx="69" cy="46" r="4.5" fill="#16a34a" />
              <circle cx="68" cy="45" r="1.5" fill="#ffffff" />
            </>
          )}

          {/* Smile */}
          <path d="M55 54 Q60 58 65 54" stroke="#9a3412" strokeWidth="2" strokeLinecap="round" fill="none" />
        </svg>
      ) : activeChar === 'lego' ? (
        /* 🧱 BRICKLEY: Lego Wizard Scholar */
        <svg
          width={dims.px}
          height={dims.px * 1.05}
          viewBox="0 0 120 126"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          style={{
            filter: `drop-shadow(0 6px 16px rgba(0,0,0,0.4)) drop-shadow(0 0 14px ${colors.glow})`,
            transform: `rotate(${dims.headTilt}deg)`,
            transition: 'transform 0.3s ease'
          }}
        >
          {/* Lego Wizard Hat */}
          <path d="M38 32 Q60 6 82 32 Z" fill="#1e3a8a" />
          <ellipse cx="60" cy="32" rx="28" ry="6" fill="#1d4ed8" />
          <polygon points="60,18 62,22 66,22 63,24 64,28 60,25 56,28 57,24 54,22 58,22" fill="#facc15" />

          {/* Cylindrical Yellow Head */}
          <rect x="42" y="32" width="36" height="30" rx="6" fill="#fde047" stroke="#ca8a04" strokeWidth="1.5" />

          {/* Scholarly Spectacles */}
          <circle cx="51" cy="45" r="6" stroke="#1e293b" strokeWidth="2" fill="none" />
          <circle cx="69" cy="45" r="6" stroke="#1e293b" strokeWidth="2" fill="none" />
          <line x1="57" y1="45" x2="63" y2="45" stroke="#1e293b" strokeWidth="2" />

          {/* Eyes inside glasses */}
          {blink ? (
            <>
              <line x1="49" y1="45" x2="53" y2="45" stroke="#000" strokeWidth="2" />
              <line x1="67" y1="45" x2="71" y2="45" stroke="#000" strokeWidth="2" />
            </>
          ) : (
            <>
              <circle cx="51" cy="45" r="2" fill="#000" />
              <circle cx="69" cy="45" r="2" fill="#000" />
            </>
          )}

          {/* Smirk */}
          <path d="M56 54 Q62 57 66 53" stroke="#000" strokeWidth="2" strokeLinecap="round" fill="none" />

          {/* Blue Wizard Torso */}
          <polygon points="42,66 78,66 84,104 36,104" fill="#1e3a8a" stroke="#1e40af" strokeWidth="1.5" />
          <circle cx="60" cy="80" r="3" fill="#facc15" />
          <circle cx="60" cy="92" r="3" fill="#facc15" />
        </svg>
      ) : (
        /* 🤖 Fallback Robot */
        <svg
          width={dims.px}
          height={dims.px * 1.05}
          viewBox="0 0 120 126"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <rect x="22" y="16" width="76" height="56" rx="26" fill="#e2e8f0" />
          <rect x="28" y="22" width="64" height="42" rx="18" fill="#090d16" />
          <rect x="42" y="37" width="9" height="11" rx="4.5" fill={colors.eyeColor} />
          <rect x="69" y="37" width="9" height="11" rx="4.5" fill={colors.eyeColor} />
          <path d="M54 53 Q60 58 66 53" stroke={colors.eyeColor} strokeWidth="2.5" strokeLinecap="round" fill="none" />
        </svg>
      )}
    </div>
  );
}
