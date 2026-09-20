import React, { useState, useEffect } from 'react';
import { Zap, Compass, RotateCcw, Info } from 'lucide-react';

export default function LorentzFieldEngine({ conceptId = 'MAG_01', onStateChange }) {
  const [current, setCurrent] = useState(4.0); // Amperes
  const [turns, setTurns] = useState(250); // Turns (N)
  const [coreMaterial, setCoreMaterial] = useState('iron'); // 'air' | 'iron'
  const [currentDirection, setCurrentDirection] = useState('forward'); // 'forward' | 'reverse'
  const [particleCharge, setParticleCharge] = useState('positive'); // 'positive' | 'negative'
  const [particleVelocity, setParticleVelocity] = useState(40); // m/s

  // Magnetic permeability: mu_0 = 4*pi*1e-7, relative permeability: air=1, iron=200
  const mu_r = coreMaterial === 'iron' ? 250 : 1;
  const length_m = 0.25; // 25 cm solenoid length
  const n_turns_per_m = turns / length_m;
  const B_field = ((4 * Math.PI * 1e-7 * mu_r * n_turns_per_m * current)).toFixed(3); // Tesla
  const B_gauss = (parseFloat(B_field) * 10000).toFixed(0);

  // Lorentz force: F = q * v * B (with angle 90 deg)
  const q_val = particleCharge === 'positive' ? 1.6e-19 : -1.6e-19;
  const lorentzForce = (Math.abs(q_val * particleVelocity * parseFloat(B_field)) * 1e18).toFixed(2); // in aN (attoNewtons)

  // Notify parent
  useEffect(() => {
    if (onStateChange) {
      onStateChange({
        current,
        turns,
        coreMaterial,
        B_field,
        lorentzForce
      });
    }
  }, [current, turns, coreMaterial, B_field, lorentzForce, onStateChange]);

  const dirSign = currentDirection === 'forward' ? 1 : -1;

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
          <span style={{ fontSize: '1.2rem' }}>🧲</span>
          <span style={{ fontSize: '0.92rem', fontWeight: 800, color: '#F59E0B', letterSpacing: '-0.2px' }}>
            Electromagnetic Field & Lorentz Force Simulator
          </span>
          <span style={{
            fontSize: '0.65rem',
            fontWeight: 700,
            textTransform: 'uppercase',
            color: '#F59E0B',
            background: 'rgba(245, 158, 11, 0.15)',
            border: '1px solid rgba(245, 158, 11, 0.3)',
            padding: '2px 8px',
            borderRadius: '4px'
          }}>
            Biot-Savart Solved
          </span>
        </div>

        <button
          onClick={() => setCurrentDirection(d => d === 'forward' ? 'reverse' : 'forward')}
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
            background: 'rgba(245, 158, 11, 0.2)',
            color: '#F59E0B'
          }}
        >
          <RotateCcw size={13} />
          <span>Reverse Polarity: {currentDirection.toUpperCase()}</span>
        </button>
      </div>

      {/* Main Canvas & Parameter Sliders */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left: Magnetic Field Vector Visualizer */}
        <div style={{ flex: 1, position: 'relative', background: '#070A11', overflow: 'hidden' }}>
          <svg style={{ width: '100%', height: '100%' }} viewBox="0 0 800 500">
            {/* Ambient Field Vector Lines */}
            {[-120, -70, -30, 30, 70, 120].map((offset, i) => {
              const alpha = (0.2 + (parseFloat(B_field) / 5) * 0.4).toFixed(2);
              return (
                <path
                  key={i}
                  d={`M 150 ${250 + offset} C 300 ${250 + offset * 1.8}, 500 ${250 + offset * 1.8}, 650 ${250 + offset}`}
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="2"
                  strokeOpacity={alpha}
                  strokeDasharray="8,6"
                />
              );
            })}

            {/* Solenoid Core (Soft Iron Cylinder or Air) */}
            <rect
              x="220"
              y="210"
              width="360"
              height="80"
              rx="12"
              fill={coreMaterial === 'iron' ? '#334155' : 'rgba(255,255,255,0.03)'}
              stroke={coreMaterial === 'iron' ? '#64748B' : '#334155'}
              strokeWidth="2"
            />
            <text x="400" y="255" fill="#94A3B8" fontSize="12" fontWeight="700" textAnchor="middle">
              {coreMaterial === 'iron' ? 'SOFT IRON CORE (μr = 250)' : 'AIR CORE (μr = 1)'}
            </text>

            {/* Solenoid Wire Windings */}
            {Array.from({ length: 18 }).map((_, i) => (
              <g key={i}>
                <ellipse
                  cx={235 + i * 19}
                  cy="250"
                  rx="6"
                  ry="46"
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="4"
                />
                <circle cx={235 + i * 19} cy="204" r="3" fill="#FACC15" />
                <circle cx={235 + i * 19} cy="296" r="3" fill="#FACC15" />
              </g>
            ))}

            {/* Current Direction Labels */}
            <text x="210" y="190" fill="#FACC15" fontSize="11" fontWeight="800">
              I ({currentDirection === 'forward' ? 'In ⊗' : 'Out ⊙'})
            </text>
            <text x="590" y="190" fill="#FACC15" fontSize="11" fontWeight="800">
              I ({currentDirection === 'forward' ? 'Out ⊙' : 'In ⊗'})
            </text>

            {/* Compass Needles around the Field */}
            {[
              { x: 140, y: 250 },
              { x: 400, y: 130 },
              { x: 400, y: 370 },
              { x: 660, y: 250 }
            ].map((pos, i) => {
              const angle = i === 0 ? (dirSign > 0 ? 0 : 180) :
                            i === 3 ? (dirSign > 0 ? 0 : 180) :
                            i === 1 ? (dirSign > 0 ? 180 : 0) : (dirSign > 0 ? 180 : 0);
              return (
                <g key={i} transform={`translate(${pos.x}, ${pos.y}) rotate(${angle})`}>
                  <circle cx="0" cy="0" r="18" fill="#131A28" stroke="#F59E0B" strokeWidth="1.5" />
                  {/* North Pole (Red) */}
                  <polygon points="0,-14 5,0 -5,0" fill="#EF4444" />
                  {/* South Pole (Blue) */}
                  <polygon points="0,14 5,0 -5,0" fill="#38BDF8" />
                  <circle cx="0" cy="0" r="3" fill="#ffffff" />
                </g>
              );
            })}

            {/* Lorentz Deflection Particle Beam */}
            {(() => {
              const defl = (parseFloat(lorentzForce) * dirSign * 0.4);
              return (
                <g>
                  {/* Particle track */}
                  <path
                    d={`M 100 420 Q 400 ${420 - defl}, 700 ${420 - defl * 2}`}
                    fill="none"
                    stroke="#10B981"
                    strokeWidth="3"
                    strokeDasharray="4,4"
                  />
                  <circle cx="400" cy={420 - defl} r="6" fill="#10B981" />
                  <text x="415" y={425 - defl} fill="#10B981" fontSize="12" fontWeight="800">
                    {particleCharge === 'positive' ? 'Proton (q+)' : 'Electron (e-)'} · Lorentz Deflection
                  </text>
                </g>
              );
            })()}
          </svg>
        </div>

        {/* Right: Solenoid & Lorentz Controls Panel */}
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
              Field Parameters
            </h3>
            <p style={{ fontSize: '0.74rem', color: '#8B96AB' }}>
              Current density, coil turns, and magnetic flux.
            </p>
          </div>

          {/* Current Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
              <span>Coil Current (I)</span>
              <span style={{ fontWeight: 800, color: '#FACC15' }}>{current.toFixed(1)} A</span>
            </div>
            <input
              type="range"
              min="0.5"
              max="10.0"
              step="0.5"
              value={current}
              onChange={(e) => setCurrent(parseFloat(e.target.value))}
              style={{ width: '100%' }}
            />
          </div>

          {/* Number of Turns Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
              <span>Coil Turns (N)</span>
              <span style={{ fontWeight: 800, color: '#F59E0B' }}>{turns} turns</span>
            </div>
            <input
              type="range"
              min="50"
              max="500"
              step="25"
              value={turns}
              onChange={(e) => setTurns(parseInt(e.target.value, 10))}
              style={{ width: '100%' }}
            />
          </div>

          {/* Core Material Selector */}
          <div>
            <div style={{ fontSize: '0.78rem', marginBottom: '6px' }}>Core Material Permeability</div>
            <div style={{ display: 'flex', gap: '6px' }}>
              {[
                { id: 'iron', label: 'Soft Iron (μr=250)' },
                { id: 'air', label: 'Air Core (μr=1)' }
              ].map(c => (
                <button
                  key={c.id}
                  onClick={() => setCoreMaterial(c.id)}
                  style={{
                    flex: 1,
                    padding: '6px',
                    borderRadius: '6px',
                    fontSize: '0.74rem',
                    fontWeight: 700,
                    cursor: 'pointer',
                    border: coreMaterial === c.id ? '1px solid #F59E0B' : '1px solid rgba(255,255,255,0.08)',
                    background: coreMaterial === c.id ? 'rgba(245, 158, 11, 0.2)' : 'transparent',
                    color: coreMaterial === c.id ? '#fff' : '#8B96AB'
                  }}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          {/* Particle Velocity Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
              <span>Particle Speed (v)</span>
              <span style={{ fontWeight: 800, color: '#10B981' }}>{particleVelocity} m/s</span>
            </div>
            <input
              type="range"
              min="10"
              max="100"
              step="5"
              value={particleVelocity}
              onChange={(e) => setParticleVelocity(parseInt(e.target.value, 10))}
              style={{ width: '100%' }}
            />
          </div>

          {/* Solved Magnetic Diagnostic Card */}
          <div style={{
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '10px',
            padding: '12px',
            marginTop: 'auto'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.72rem', fontWeight: 800, color: '#F59E0B', textTransform: 'uppercase', marginBottom: '8px' }}>
              <Info size={13} />
              <span>Solved Magnetic Field</span>
            </div>

            <div style={{ fontSize: '0.78rem', lineHeight: 1.6 }}>
              <div style={{ color: '#FACC15', fontWeight: 700 }}>B = μ₀ · μᵣ · (N / L) · I</div>
              <div>B-Field Strength: <strong style={{ color: '#F59E0B' }}>{B_field} T ({B_gauss} G)</strong></div>
              <div>Lorentz Force (F = q·v·B): <strong style={{ color: '#10B981' }}>{lorentzForce} aN</strong></div>
              <div style={{ color: '#8B96AB', fontSize: '0.72rem', marginTop: '4px' }}>
                Soft iron core increases magnetic flux density by 250x compared to air.
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
