import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Sparkles, Moon, Sun, Heart, Eye } from 'lucide-react';

/**
 * MiniDragonSprite
 * Ultra-lightweight vector/SVG animated dragon companion for Raspberry Pi 4 & Desktop.
 * Roams gracefully within application window boundaries when Lumi is minimized.
 * Supports idle states: ROAM, SLEEP (Zzz), STRETCH, CURIOUS, and CLICK-TO-RESTORE.
 */
export default function MiniDragonSprite({ onRestore }) {
  // Bounded position in viewport coordinates
  const [pos, setPos] = useState(() => ({
    x: Math.max(20, (window.innerWidth || 800) - 120),
    y: Math.max(20, (window.innerHeight || 600) - 110)
  }));

  const [facingLeft, setFacingLeft] = useState(true);
  const [behavior, setBehavior] = useState('ROAM'); // 'ROAM' | 'SLEEP' | 'STRETCH' | 'CURIOUS'
  const [speechBubble, setSpeechBubble] = useState(null);
  const [showZzz, setShowZzz] = useState(false);
  const [isHovered, setIsHovered] = useState(false);

  const targetPosRef = useRef({ ...pos });
  const idleTimerRef = useRef(0);
  const animFrameRef = useRef(null);
  const lastTimeRef = useRef(performance.now());

  // Restore handler
  const handleRestore = useCallback(() => {
    if (onRestore) {
      onRestore();
    } else {
      localStorage.setItem('onebuk_lumi_mode', 'active');
      window.dispatchEvent(new CustomEvent('onebuk:lumi:mode', { detail: 'active' }));
    }
  }, [onRestore]);

  // Pick new gentle wander target near window boundaries (avoiding center learning content)
  const pickNewTarget = useCallback(() => {
    const w = window.innerWidth || 800;
    const h = window.innerHeight || 600;

    // Favor bottom edges and right margin where it won't obscure reading
    const zones = [
      { x: Math.random() * (w - 200) + 50, y: h - 110 },
      { x: w - 110, y: Math.random() * (h - 220) + 80 },
      { x: 50, y: h - 110 },
      { x: Math.random() * 180 + 30, y: h - 100 }
    ];

    const chosen = zones[Math.floor(Math.random() * zones.length)];
    targetPosRef.current = chosen;
  }, []);

  // Autonomous Behavior Loop
  useEffect(() => {
    const handleResize = () => {
      setPos(prev => ({
        x: Math.min(prev.x, window.innerWidth - 90),
        y: Math.min(prev.y, window.innerHeight - 90)
      }));
    };
    window.addEventListener('resize', handleResize);

    // Behavior timer: change state every 8-15 seconds
    const interval = setInterval(() => {
      idleTimerRef.current += 5;

      if (idleTimerRef.current > 30) {
        // Deep nap
        setBehavior('SLEEP');
        setShowZzz(true);
      } else {
        const roll = Math.random();
        if (roll < 0.5) {
          setBehavior('ROAM');
          setShowZzz(false);
          pickNewTarget();
        } else if (roll < 0.75) {
          setBehavior('LOOK_AROUND');
          setShowZzz(false);
        } else {
          setBehavior('STRETCH');
          setShowZzz(false);
        }
      }
    }, 7000);

    return () => {
      window.removeEventListener('resize', handleResize);
      clearInterval(interval);
    };
  }, [pickNewTarget]);

  // Smooth RequestAnimationFrame Locomotion Loop
  useEffect(() => {
    const loop = (now) => {
      const dt = Math.min((now - lastTimeRef.current) / 1000, 0.1);
      lastTimeRef.current = now;

      if (behavior === 'ROAM') {
        setPos(current => {
          const target = targetPosRef.current;
          const dx = target.x - current.x;
          const dy = target.y - current.y;
          const dist = Math.hypot(dx, dy);

          if (dist > 4) {
            const speed = 45; // Gentle pixels per second
            const step = Math.min(dist, speed * dt);
            const nx = current.x + (dx / dist) * step;
            const ny = current.y + (dy / dist) * step;

            if (Math.abs(dx) > 2) {
              setFacingLeft(dx < 0);
            }

            return { x: nx, y: ny };
          }
          return current;
        });
      }

      animFrameRef.current = requestAnimationFrame(loop);
    };

    lastTimeRef.current = performance.now();
    animFrameRef.current = requestAnimationFrame(loop);

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
    };
  }, [behavior]);

  // Click on dragon wakes or gives reaction before restoring
  const handleClick = (e) => {
    e.stopPropagation();
    idleTimerRef.current = 0;
    setShowZzz(false);

    // Brief joyful reaction before full restore
    setBehavior('CURIOUS');
    setSpeechBubble('Restoring full companion!');
    setTimeout(() => {
      handleRestore();
    }, 380);
  };

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        pointerEvents: 'none',
        zIndex: 9999,
        overflow: 'hidden'
      }}
    >
      {/* Mini Dragon Container */}
      <div
        onClick={handleClick}
        onMouseEnter={() => setIsHovered(true)}
        onMouseLeave={() => setIsHovered(false)}
        title="Lumi (Mini Companion). Click to restore full companion!"
        style={{
          position: 'absolute',
          left: `${pos.x}px`,
          top: `${pos.y}px`,
          width: '74px',
          height: '74px',
          cursor: 'pointer',
          pointerEvents: 'auto',
          transform: `scaleX(${facingLeft ? 1 : -1})`,
          transition: 'transform 0.25s ease-out',
          userSelect: 'none'
        }}
      >
        {/* Glow Halo */}
        <div
          style={{
            position: 'absolute',
            inset: '6px',
            borderRadius: '50%',
            background: behavior === 'SLEEP'
              ? 'radial-gradient(circle, rgba(147, 51, 234, 0.35) 0%, transparent 70%)'
              : 'radial-gradient(circle, rgba(56, 189, 248, 0.45) 0%, transparent 70%)',
            filter: 'blur(4px)',
            animation: behavior === 'SLEEP' ? 'lumiSleepGlow 4s infinite ease-in-out' : 'lumiFloat 2.5s infinite ease-in-out'
          }}
        />

        {/* SVG Dragon Mascot Body */}
        <svg
          viewBox="0 0 100 100"
          style={{
            width: '100%',
            height: '100%',
            filter: 'drop-shadow(0 4px 10px rgba(0, 0, 0, 0.4))',
            animation: behavior === 'SLEEP'
              ? 'lumiBreathing 3.5s infinite ease-in-out'
              : behavior === 'STRETCH'
              ? 'lumiStretch 1.5s ease-in-out'
              : 'lumiHover 2s infinite ease-in-out'
          }}
        >
          {/* Dragon Tail */}
          <path
            d="M 28 65 Q 12 75 16 88 Q 24 85 32 72 Z"
            fill="#0284c7"
            stroke="#38bdf8"
            strokeWidth="1.5"
          />
          {/* Tail Star Starlight Tip */}
          <circle cx="15" cy="88" r="4" fill="#fbbf24" opacity="0.9" />

          {/* Dragon Left Wing */}
          <path
            d="M 40 45 Q 18 20 28 48 Q 36 50 42 54 Z"
            fill="#0ea5e9"
            stroke="#bae6fd"
            strokeWidth="1.5"
            style={{
              transformOrigin: '40px 48px',
              animation: behavior === 'ROAM' || behavior === 'STRETCH' ? 'lumiWingFlap 0.45s infinite ease-in-out' : 'none'
            }}
          />

          {/* Dragon Main Body */}
          <ellipse cx="50" cy="58" rx="22" ry="18" fill="url(#lumiBodyGrad)" stroke="#38bdf8" strokeWidth="1.5" />

          {/* Bioluminescent Belly */}
          <ellipse cx="53" cy="62" rx="13" ry="10" fill="#38bdf8" opacity="0.85" />
          <ellipse cx="53" cy="62" rx="8" ry="6" fill="#f0f9ff" opacity="0.75" />

          {/* Dragon Head */}
          <circle cx="65" cy="42" r="16" fill="url(#lumiHeadGrad)" stroke="#38bdf8" strokeWidth="1.5" />

          {/* Starlight Dragon Horns */}
          <path d="M 68 28 Q 74 16 80 20 Q 75 28 72 32 Z" fill="#fbbf24" stroke="#fef08a" strokeWidth="1" />
          <path d="M 58 30 Q 55 18 62 20 Q 64 28 65 32 Z" fill="#fbbf24" stroke="#fef08a" strokeWidth="1" />

          {/* Dragon Eyes */}
          {behavior === 'SLEEP' ? (
            /* Curved peaceful closed eye */
            <path d="M 65 43 Q 71 47 75 43" fill="none" stroke="#0f172a" strokeWidth="2.5" strokeLinecap="round" />
          ) : (
            <>
              {/* Large Curious Celestial Eye */}
              <ellipse cx="71" cy="41" rx="5" ry="6.5" fill="#0f172a" />
              <ellipse cx="71" cy="41" rx="4" ry="5.5" fill="#0284c7" />
              <circle cx="72.5" cy="39" r="2.2" fill="#ffffff" />
              <circle cx="69.5" cy="43" r="1.1" fill="#ffffff" />
            </>
          )}

          {/* Cute Rosy Cheeks */}
          <ellipse cx="64" cy="48" rx="3.5" ry="2" fill="#f472b6" opacity="0.65" />

          {/* Dragon Snout & Smile */}
          <path d="M 76 45 Q 79 47 77 49" fill="none" stroke="#0369a1" strokeWidth="1.5" strokeLinecap="round" />

          {/* Dragon Right Foreground Wing */}
          <path
            d="M 52 48 Q 68 22 55 46 Q 50 50 48 54 Z"
            fill="#38bdf8"
            stroke="#e0f2fe"
            strokeWidth="1.5"
            style={{
              transformOrigin: '50px 50px',
              animation: behavior === 'ROAM' || behavior === 'STRETCH' ? 'lumiWingFlap 0.45s infinite ease-in-out' : 'none'
            }}
          />

          {/* Gradients */}
          <defs>
            <linearGradient id="lumiBodyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#38bdf8" />
              <stop offset="60%" stopColor="#0284c7" />
              <stop offset="100%" stopColor="#0369a1" />
            </linearGradient>
            <linearGradient id="lumiHeadGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#7dd3fc" />
              <stop offset="100%" stopColor="#0284c7" />
            </linearGradient>
          </defs>
        </svg>

        {/* Zzz Sleep Particles */}
        {showZzz && (
          <div
            style={{
              position: 'absolute',
              top: '-16px',
              right: '2px',
              color: '#c084fc',
              fontSize: '13px',
              fontWeight: 800,
              fontFamily: 'sans-serif',
              animation: 'lumiZzzRise 2.5s infinite ease-in',
              pointerEvents: 'none'
            }}
          >
            Zzz...
          </div>
        )}

        {/* Hover Click-to-Restore Tooltip */}
        {isHovered && (
          <div
            style={{
              position: 'absolute',
              bottom: '-28px',
              left: '50%',
              transform: 'translateX(-50%)',
              whiteSpace: 'nowrap',
              background: 'rgba(15, 23, 42, 0.92)',
              border: '1px solid rgba(56, 189, 248, 0.45)',
              borderRadius: '8px',
              padding: '3px 8px',
              color: '#38bdf8',
              fontSize: '10px',
              fontWeight: 700,
              boxShadow: '0 4px 12px rgba(0,0,0,0.5)',
              pointerEvents: 'none'
            }}
          >
            Click to Restore Lumi 🐲
          </div>
        )}

        {/* Active Speech Reaction */}
        {speechBubble && (
          <div
            style={{
              position: 'absolute',
              top: '-32px',
              left: '50%',
              transform: 'translateX(-50%)',
              whiteSpace: 'nowrap',
              background: 'linear-gradient(135deg, #0284c7, #38bdf8)',
              color: '#ffffff',
              borderRadius: '12px',
              padding: '4px 10px',
              fontSize: '11px',
              fontWeight: 700,
              boxShadow: '0 4px 14px rgba(2, 132, 199, 0.5)',
              pointerEvents: 'none'
            }}
          >
            {speechBubble}
          </div>
        )}
      </div>

      {/* Embedded CSS Animations */}
      <style>{`
        @keyframes lumiHover {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-7px); }
        }
        @keyframes lumiFloat {
          0%, 100% { transform: scale(1); opacity: 0.6; }
          50% { transform: scale(1.15); opacity: 0.9; }
        }
        @keyframes lumiBreathing {
          0%, 100% { transform: scale(0.98); }
          50% { transform: scale(1.02); }
        }
        @keyframes lumiWingFlap {
          0%, 100% { transform: rotate(0deg); }
          50% { transform: rotate(-24deg); }
        }
        @keyframes lumiStretch {
          0% { transform: scale(1); }
          50% { transform: scale(1.18) rotate(-4deg); }
          100% { transform: scale(1); }
        }
        @keyframes lumiSleepGlow {
          0%, 100% { opacity: 0.35; transform: scale(0.95); }
          50% { opacity: 0.65; transform: scale(1.1); }
        }
        @keyframes lumiZzzRise {
          0% { opacity: 0; transform: translateY(6px) scale(0.7); }
          50% { opacity: 1; transform: translateY(-8px) scale(1); }
          100% { opacity: 0; transform: translateY(-22px) scale(1.2); }
        }
      `}</style>
    </div>
  );
}
