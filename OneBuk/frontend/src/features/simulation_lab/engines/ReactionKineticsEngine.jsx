import React, { useState, useEffect, useRef } from 'react';
import { Flame, Droplets, Zap, RefreshCw, Info, Play, Pause } from 'lucide-react';

export default function ReactionKineticsEngine({ conceptId = 'CHEM_01', onStateChange }) {
  const canvasRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(true);

  // Chemistry Sliders
  const [temperature, setTemperature] = useState(35); // °C
  const [concentration, setConcentration] = useState(1.5); // M (mol/L)
  const [catalystActive, setCatalystActive] = useState(false);
  const [reactionType, setReactionType] = useState('exothermic'); // 'exothermic' | 'endothermic'

  // Statistics
  const [reactionStats, setReactionStats] = useState({
    productsFormed: 0,
    collisionRate: 0,
    effectiveCollisionPct: 15,
    reactionRate: 0.12
  });

  // Calculate Arrhenius rate constant: k = A * exp(-Ea / (R * T))
  const T_kelvin = temperature + 273.15;
  const baseEa = catalystActive ? 35 : 65; // kJ/mol (catalyst lowers barrier)
  const rateConstant = (Math.exp(-baseEa * 1000 / (8.314 * T_kelvin)) * 1e9).toFixed(3);

  // Particle Simulation loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let animationFrameId;

    // Particle pool: 20 Reactant A (Red), 20 Reactant B (Blue)
    const count = Math.round(concentration * 16);
    const particles = [];

    for (let i = 0; i < count; i++) {
      particles.push({
        x: Math.random() * (canvas.width - 40) + 20,
        y: Math.random() * (canvas.height - 40) + 20,
        vx: (Math.random() - 0.5) * (temperature / 10 + 1.5),
        vy: (Math.random() - 0.5) * (temperature / 10 + 1.5),
        type: i % 2 === 0 ? 'A' : 'B',
        radius: 6,
        color: i % 2 === 0 ? '#EF4444' : '#38BDF8'
      });
    }

    let productsCount = 0;
    let totalCollisions = 0;
    let successfulCollisions = 0;

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Draw Chamber border
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.12)';
      ctx.lineWidth = 3;
      ctx.strokeRect(10, 10, canvas.width - 20, canvas.height - 20);

      // Catalyst mesh floor if active
      if (catalystActive) {
        ctx.fillStyle = 'rgba(16, 185, 129, 0.12)';
        ctx.fillRect(10, canvas.height - 35, canvas.width - 20, 25);
        ctx.fillStyle = '#10B981';
        ctx.font = '10px Sora, sans-serif';
        ctx.fillText('⚡ HETEROGENEOUS CATALYST BED ACTIVE (-30 kJ/mol Ea)', 20, canvas.height - 18);
      }

      // Update and draw particles
      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];

        if (isPlaying) {
          // Speed depends on temperature
          const speedMultiplier = (temperature + 50) / 75;
          p.x += p.vx * speedMultiplier;
          p.y += p.vy * speedMultiplier;

          // Wall bounce
          if (p.x <= 20 || p.x >= canvas.width - 20) p.vx *= -1;
          if (p.y <= 20 || p.y >= canvas.height - 20) p.vy *= -1;

          // Check particle collisions
          for (let j = i + 1; j < particles.length; j++) {
            const p2 = particles[j];
            const dx = p2.x - p.x;
            const dy = p2.y - p.y;
            const dist = Math.sqrt(dx * dx + dy * dy);

            if (dist < p.radius + p2.radius) {
              totalCollisions++;
              // Bounce
              const tempVx = p.vx;
              p.vx = p2.vx;
              p2.vx = tempVx;

              // If Reactant A hits Reactant B with enough kinetic energy or catalyst
              if (p.type !== p2.type && p.type !== 'C' && p2.type !== 'C') {
                const energy = Math.abs(p.vx) + Math.abs(p.vy) + (catalystActive ? 2.5 : 0);
                const threshold = catalystActive ? 1.8 : 3.2;

                if (energy > threshold) {
                  successfulCollisions++;
                  productsCount++;
                  // Form product molecule C
                  p.type = 'C';
                  p.color = '#10B981';
                  p2.type = 'C';
                  p2.color = '#10B981';

                  // Flash effect
                  ctx.beginPath();
                  ctx.arc((p.x + p2.x) / 2, (p.y + p2.y) / 2, 14, 0, Math.PI * 2);
                  ctx.fillStyle = 'rgba(250, 204, 21, 0.6)';
                  ctx.fill();
                }
              }
            }
          }
        }

        // Draw particle
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
        ctx.fillStyle = p.color;
        ctx.shadowColor = p.color;
        ctx.shadowBlur = 6;
        ctx.fill();
        ctx.shadowBlur = 0;
      }

      setReactionStats({
        productsFormed: productsCount,
        collisionRate: Math.round(totalCollisions / 10),
        effectiveCollisionPct: totalCollisions > 0 ? Math.round((successfulCollisions / totalCollisions) * 100) : 0,
        reactionRate: parseFloat(rateConstant)
      });

      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => cancelAnimationFrame(animationFrameId);
  }, [temperature, concentration, catalystActive, isPlaying, rateConstant]);

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: '100%',
      background: '#090D16',
      color: '#F2F5FA',
      fontFamily: "'Sora', sans-serif",
      overflow: 'hidden'
    }}>
      {/* Top Banner */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 20px',
        background: '#131A28',
        borderBottom: '1px solid rgba(255,255,255,0.08)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '1.2rem' }}>🧪</span>
          <span style={{ fontSize: '0.92rem', fontWeight: 800, color: '#34D399', letterSpacing: '-0.2px' }}>
            Chemical Reaction Kinetics & Collision Chamber
          </span>
          <span style={{
            fontSize: '0.65rem',
            fontWeight: 700,
            textTransform: 'uppercase',
            color: '#34D399',
            background: 'rgba(52, 211, 153, 0.15)',
            border: '1px solid rgba(52, 211, 153, 0.3)',
            padding: '2px 8px',
            borderRadius: '4px'
          }}>
            Arrhenius Solved
          </span>
        </div>

        <button
          onClick={() => setIsPlaying(!isPlaying)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '5px 12px',
            borderRadius: '8px',
            fontSize: '0.78rem',
            fontWeight: 700,
            cursor: 'pointer',
            border: '1px solid rgba(255,255,255,0.1)',
            background: isPlaying ? 'rgba(239, 68, 68, 0.2)' : 'rgba(16, 185, 129, 0.2)',
            color: isPlaying ? '#EF4444' : '#10B981'
          }}
        >
          {isPlaying ? <Pause size={13} /> : <Play size={13} />}
          <span>{isPlaying ? 'Freeze Chamber' : 'Resume Collisions'}</span>
        </button>
      </div>

      {/* Main Simulation Area */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left: Particle Collision Chamber */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', position: 'relative', padding: '16px' }}>
          {/* Reaction Equation Pill */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '12px',
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '12px',
            padding: '8px 16px',
            marginBottom: '12px'
          }}>
            <span style={{ color: '#EF4444', fontWeight: 700 }}>Reactant A (Red)</span>
            <span>+</span>
            <span style={{ color: '#38BDF8', fontWeight: 700 }}>Reactant B (Blue)</span>
            <span style={{ color: '#FACC15', fontWeight: 800 }}>→</span>
            <span style={{ color: '#10B981', fontWeight: 800 }}>Product C (Green)</span>
            <span style={{ color: '#8B96AB', fontSize: '0.75rem', marginLeft: '12px' }}>
              [Yield: {reactionStats.productsFormed} molecules]
            </span>
          </div>

          <div style={{ flex: 1, position: 'relative', background: '#070A11', borderRadius: '12px', overflow: 'hidden' }}>
            <canvas ref={canvasRef} width={650} height={420} style={{ width: '100%', height: '100%' }} />
          </div>
        </div>

        {/* Right: Chemical Controls & Energy Diagram */}
        <div style={{
          width: '320px',
          background: '#131A28',
          borderLeft: '1px solid rgba(255,255,255,0.08)',
          padding: '1.2rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1.2rem',
          overflowY: 'auto'
        }}>
          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 800, color: '#F2F5FA', marginBottom: '4px' }}>
              Reaction Conditions
            </h3>
            <p style={{ fontSize: '0.74rem', color: '#8B96AB' }}>
              Collision frequency, energy threshold, and catalysts.
            </p>
          </div>

          {/* Temperature Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Flame size={13} color="#F59E0B" /> Temperature (T)
              </span>
              <span style={{ fontWeight: 800, color: '#F59E0B' }}>{temperature} °C ({T_kelvin.toFixed(1)} K)</span>
            </div>
            <input
              type="range"
              min="0"
              max="90"
              step="5"
              value={temperature}
              onChange={(e) => setTemperature(parseInt(e.target.value, 10))}
              style={{ width: '100%' }}
            />
          </div>

          {/* Concentration Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Droplets size={13} color="#38BDF8" /> Concentration [A] & [B]
              </span>
              <span style={{ fontWeight: 800, color: '#38BDF8' }}>{concentration} M</span>
            </div>
            <input
              type="range"
              min="0.5"
              max="2.5"
              step="0.25"
              value={concentration}
              onChange={(e) => setConcentration(parseFloat(e.target.value))}
              style={{ width: '100%' }}
            />
          </div>

          {/* Catalyst Toggle */}
          <div style={{
            background: catalystActive ? 'rgba(16, 185, 129, 0.15)' : 'rgba(255,255,255,0.03)',
            border: catalystActive ? '1px solid #10B981' : '1px solid rgba(255,255,255,0.08)',
            borderRadius: '10px',
            padding: '12px'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
              <span style={{ fontSize: '0.82rem', fontWeight: 700, color: catalystActive ? '#10B981' : '#F2F5FA' }}>
                ⚡ Catalyst Addition
              </span>
              <input
                type="checkbox"
                checked={catalystActive}
                onChange={(e) => setCatalystActive(e.target.checked)}
                style={{ width: '18px', height: '18px', cursor: 'pointer' }}
              />
            </div>
            <p style={{ fontSize: '0.72rem', color: '#8B96AB', lineHeight: 1.4 }}>
              Lowers activation barrier Ea by providing an alternative transition path without being consumed.
            </p>
          </div>

          {/* Arrhenius Energy Diagnostics Card */}
          <div style={{
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '10px',
            padding: '12px',
            marginTop: 'auto'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.72rem', fontWeight: 800, color: '#34D399', textTransform: 'uppercase', marginBottom: '8px' }}>
              <Info size={13} />
              <span>Arrhenius Energy Barrier</span>
            </div>

            <div style={{ fontSize: '0.78rem', lineHeight: 1.6 }}>
              <div style={{ color: '#FACC15', fontWeight: 700 }}>k = A · exp(-Ea / RT)</div>
              <div>Activation Energy (Ea): <strong>{baseEa} kJ/mol</strong></div>
              <div>Effective Collisions: <strong>{reactionStats.effectiveCollisionPct}%</strong></div>
              <div style={{ color: '#10B981', fontWeight: 800, marginTop: '2px' }}>
                Rate Constant (k): {reactionStats.reactionRate} s⁻¹
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
