import React, { useEffect, useRef } from 'react';

/**
 * LivingAiOrb — Apple Intelligence inspired living conversational animation.
 * Features a multi-harmonic fluid sine wave canvas and chromatic aura glow.
 *
 * @param {Object} props
 * @param {boolean} [props.isStreaming=false] - When AI is generating/streaming tokens
 * @param {boolean} [props.isThinking=false] - When AI is processing/retrieving
 * @param {'sm'|'md'|'lg'|'wave'} [props.size='md'] - Visual dimension
 * @param {string} [props.label] - Optional status label
 */
export default function LivingAiOrb({
  isStreaming = false,
  isThinking = false,
  size = 'md',
  label = null,
  style = {}
}) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let animationFrameId;
    let step = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const width = canvas.width;
      const height = canvas.height;
      const centerY = height / 2;

      // Dynamics based on state
      const speed = isStreaming ? 0.08 : isThinking ? 0.05 : 0.02;
      const baseAmp = isStreaming ? 18 : isThinking ? 12 : 6;
      step += speed;

      // Draw 3 layered harmonic sine waves with chromatic Apple gradients
      const waves = [
        { color: 'rgba(6, 182, 212, 0.75)', freq: 0.03, amp: baseAmp * 1.0, phase: step },
        { color: 'rgba(168, 85, 247, 0.75)', freq: 0.025, amp: baseAmp * 0.8, phase: step * 1.3 + 1 },
        { color: 'rgba(236, 72, 153, 0.65)', freq: 0.02, amp: baseAmp * 1.2, phase: step * 0.9 + 2.5 }
      ];

      waves.forEach((w) => {
        ctx.beginPath();
        ctx.lineWidth = size === 'sm' ? 1.5 : 2.5;
        ctx.strokeStyle = w.color;
        ctx.shadowBlur = 10;
        ctx.shadowColor = w.color;

        for (let x = 0; x < width; x++) {
          const y = centerY + Math.sin(x * w.freq + w.phase) * w.amp * Math.sin((x / width) * Math.PI);
          if (x === 0) {
            ctx.moveTo(x, y);
          } else {
            ctx.lineTo(x, y);
          }
        }
        ctx.stroke();
      });

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
    };
  }, [isStreaming, isThinking, size]);

  const getDimensions = () => {
    switch (size) {
      case 'sm':
        return { width: 48, height: 28, orbSize: 32 };
      case 'lg':
        return { width: 140, height: 60, orbSize: 54 };
      case 'wave':
        return { width: 200, height: 40, orbSize: 36 };
      case 'md':
      default:
        return { width: 84, height: 38, orbSize: 42 };
    }
  };

  const dims = getDimensions();

  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: '8px',
        position: 'relative',
        ...style
      }}
    >
      {/* Chromatic pulsing aura orb */}
      <div
        style={{
          width: `${dims.orbSize}px`,
          height: `${dims.orbSize}px`,
          borderRadius: '50%',
          position: 'relative',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: 'radial-gradient(circle at 35% 35%, rgba(56, 189, 248, 0.9) 0%, rgba(168, 85, 247, 0.75) 50%, rgba(236, 72, 153, 0.4) 100%)',
          boxShadow: isStreaming
            ? '0 0 25px rgba(56, 189, 248, 0.7), 0 0 45px rgba(168, 85, 247, 0.4)'
            : isThinking
            ? '0 0 18px rgba(168, 85, 247, 0.6), 0 0 30px rgba(56, 189, 248, 0.3)'
            : '0 0 12px rgba(56, 189, 248, 0.35)',
          animation: isStreaming
            ? 'ob-glow-pulse 1.2s infinite ease-in-out'
            : isThinking
            ? 'ob-glow-pulse 1.8s infinite ease-in-out'
            : 'ob-glow-pulse 3s infinite ease-in-out',
          transition: 'all 0.4s ease',
          flexShrink: 0
        }}
      >
        {/* Core highlight dot */}
        <div
          style={{
            width: '35%',
            height: '35%',
            borderRadius: '50%',
            background: 'radial-gradient(circle, #ffffff 20%, rgba(255,255,255,0.4) 80%, transparent 100%)',
            position: 'absolute',
            top: '20%',
            left: '20%'
          }}
        />
      </div>

      {/* Harmonic sine wave visualizer */}
      <canvas
        ref={canvasRef}
        width={dims.width}
        height={dims.height}
        style={{
          display: 'block',
          filter: 'drop-shadow(0 0 4px rgba(56, 189, 248, 0.4))'
        }}
      />

      {/* Label */}
      {label && (
        <span
          style={{
            fontSize: '0.75rem',
            fontWeight: 700,
            letterSpacing: '0.5px',
            color: isStreaming ? '#38bdf8' : isThinking ? '#c084fc' : 'var(--ob-text-muted)',
            textTransform: 'uppercase'
          }}
        >
          {label}
        </span>
      )}
    </div>
  );
}
