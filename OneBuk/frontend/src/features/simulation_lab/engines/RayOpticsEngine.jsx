import React, { useState, useRef, useEffect } from 'react';
import { Eye, Zap, RefreshCw, Compass, Info } from 'lucide-react';

export default function RayOpticsEngine({ conceptId = 'OPT_01', onStateChange }) {
  // Determine mode based on conceptId
  const getInitialMode = (id) => {
    if (id === 'OPT_02') return 'mirror'; // Spherical Mirror
    if (id === 'OPT_03') return 'refraction'; // Snell's Law
    if (id === 'OPT_04') return 'lens'; // Thin Lens
    return 'reflection'; // Plane Mirror default
  };

  const [mode, setMode] = useState(() => getInitialMode(conceptId));

  // Reflection (Plane Mirror)
  const [incidentAngle, setIncidentAngle] = useState(45); // degrees
  const [reflectivity, setReflectivity] = useState(95); // %

  // Spherical Mirror
  const [mirrorType, setMirrorType] = useState('concave'); // 'concave' | 'convex'
  const [mirrorFocalLength, setMirrorFocalLength] = useState(25); // cm
  const [objectDistance, setObjectDistance] = useState(50); // cm
  const [objectHeight, setObjectHeight] = useState(15); // cm

  // Refraction (Snell's Law)
  const [n1, setN1] = useState(1.0); // Air
  const [n2, setN2] = useState(1.5); // Glass
  const [refractTheta1, setRefractTheta1] = useState(35); // degrees

  // Thin Lens
  const [lensType, setLensType] = useState('convex'); // 'convex' | 'concave'
  const [lensFocalLength, setLensFocalLength] = useState(30); // cm
  const [lensObjectDist, setLensObjectDist] = useState(60); // cm
  const [lensObjectHeight, setLensObjectHeight] = useState(20); // cm

  // Notify parent on variable state change
  useEffect(() => {
    if (onStateChange) {
      onStateChange({
        mode,
        incidentAngle,
        objectDistance,
        n1,
        n2,
        refractTheta1,
        lensFocalLength
      });
    }
  }, [mode, incidentAngle, objectDistance, n1, n2, refractTheta1, lensFocalLength, onStateChange]);

  // Calculations for Spherical Mirror: 1/f = 1/v + 1/u (with sign convention)
  // Concave: f = -abs(f), u = -abs(u) -> 1/v = 1/f - 1/u
  const calcMirrorImage = () => {
    const f = mirrorType === 'concave' ? -Math.abs(mirrorFocalLength) : Math.abs(mirrorFocalLength);
    const u = -Math.abs(objectDistance);
    if (u === f) {
      return { v: Infinity, m: Infinity, type: 'Image at Infinity', orientation: 'Parallel Rays' };
    }
    const v = (u * f) / (u - f);
    const m = -v / u;
    const isReal = v < 0;
    const isUpright = m > 0;
    return {
      v: Math.round(v * 10) / 10,
      m: Math.round(m * 100) / 100,
      type: isReal ? 'Real & Projected' : 'Virtual & Behind Mirror',
      orientation: isUpright ? 'Erect / Upright' : 'Inverted',
      height: Math.round(Math.abs(m * objectHeight) * 10) / 10
    };
  };

  // Calculations for Snell's Law: n1 * sin(θ1) = n2 * sin(θ2)
  const calcRefraction = () => {
    const rad1 = (refractTheta1 * Math.PI) / 180;
    const sinTheta2 = (n1 * Math.sin(rad1)) / n2;
    const isTIR = sinTheta2 > 1.0;
    const criticalAngle = n1 > n2 ? Math.round((Math.asin(n2 / n1) * 180) / Math.PI * 10) / 10 : null;
    let theta2 = 0;
    if (!isTIR) {
      theta2 = Math.round((Math.asin(sinTheta2) * 180) / Math.PI * 10) / 10;
    }
    return {
      theta2,
      isTIR,
      criticalAngle
    };
  };

  // Calculations for Thin Lens: 1/f = 1/v - 1/u -> 1/v = 1/f + 1/u (u negative, f positive for convex)
  const calcLensImage = () => {
    const f = lensType === 'convex' ? Math.abs(lensFocalLength) : -Math.abs(lensFocalLength);
    const u = -Math.abs(lensObjectDist);
    if (Math.abs(u) === Math.abs(f) && lensType === 'convex') {
      return { v: Infinity, m: Infinity, type: 'Image at Infinity', orientation: 'Parallel Beam', power: (100 / f).toFixed(1) };
    }
    const v = (u * f) / (u + f);
    const m = v / u;
    const isReal = v > 0;
    const isUpright = m > 0;
    const power = (100 / f).toFixed(1);
    return {
      v: Math.round(v * 10) / 10,
      m: Math.round(m * 100) / 100,
      type: isReal ? 'Real (Right of Lens)' : 'Virtual (Left of Lens)',
      orientation: isUpright ? 'Erect / Upright' : 'Inverted',
      height: Math.round(Math.abs(m * lensObjectHeight) * 10) / 10,
      power
    };
  };

  const mirrorResult = calcMirrorImage();
  const refractionResult = calcRefraction();
  const lensResult = calcLensImage();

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
      {/* Top Engine Mode Tab Bar */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '8px 20px',
        background: '#131A28',
        borderBottom: '1px solid rgba(255,255,255,0.08)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '1.2rem' }}>🔭</span>
          <span style={{ fontSize: '0.92rem', fontWeight: 800, color: '#38BDF8', letterSpacing: '-0.2px' }}>
            Ray Optics Simulation Engine
          </span>
          <span style={{
            fontSize: '0.65rem',
            fontWeight: 700,
            textTransform: 'uppercase',
            color: '#10B981',
            background: 'rgba(16, 185, 129, 0.15)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            padding: '2px 8px',
            borderRadius: '4px'
          }}>
            Vector Solved
          </span>
        </div>

        <div style={{ display: 'flex', gap: '6px' }}>
          {[
            { id: 'reflection', label: '1. Plane Reflection' },
            { id: 'mirror', label: '2. Spherical Mirror' },
            { id: 'refraction', label: "3. Snell's Law & TIR" },
            { id: 'lens', label: '4. Thin Lens Bench' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setMode(tab.id)}
              style={{
                padding: '5px 12px',
                borderRadius: '8px',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer',
                border: mode === tab.id ? '1px solid #38BDF8' : '1px solid rgba(255,255,255,0.08)',
                background: mode === tab.id ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255,255,255,0.03)',
                color: mode === tab.id ? '#ffffff' : '#8B96AB',
                transition: 'all 0.18s ease'
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Lab Canvas & Controls Grid */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left: Interactive Ray Canvas */}
        <div style={{ flex: 1, position: 'relative', background: '#070A11', overflow: 'hidden' }}>
          {/* MODE 1: PLANE MIRROR REFLECTION */}
          {mode === 'reflection' && (
            <svg style={{ width: '100%', height: '100%' }} viewBox="0 0 800 500">
              <defs>
                <linearGradient id="rayGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.9" />
                  <stop offset="100%" stopColor="#FACC15" stopOpacity="1" />
                </linearGradient>
                <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="3" result="glow" />
                  <feComposite in="SourceGraphic" in2="glow" operator="over" />
                </filter>
              </defs>

              {/* Grid Background */}
              <pattern id="optGrid" width="40" height="40" patternUnits="userSpaceOnUse">
                <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
              </pattern>
              <rect width="800" height="500" fill="url(#optGrid)" />

              {/* Plane Mirror at Y = 400 */}
              <line x1="100" y1="400" x2="700" y2="400" stroke="#94A3B8" strokeWidth="6" strokeLinecap="round" />
              {/* Silvered backing hatching */}
              {Array.from({ length: 24 }).map((_, i) => (
                <line key={i} x1={120 + i * 24} y1="403" x2={110 + i * 24} y2="418" stroke="#475569" strokeWidth="2" />
              ))}
              <text x="400" y="435" fill="#64748B" fontSize="12" textAnchor="middle" fontWeight="700">PLANE MIRROR SURFACE</text>

              {/* Normal Line at X = 400 */}
              <line x1="400" y1="120" x2="400" y2="400" stroke="#F59E0B" strokeWidth="1.5" strokeDasharray="6,4" />
              <text x="410" y="140" fill="#F59E0B" fontSize="12" fontWeight="700">Normal (N)</text>

              {/* Ray geometry */}
              {(() => {
                const rad = (incidentAngle * Math.PI) / 180;
                const len = 320;
                const srcX = 400 - Math.sin(rad) * len;
                const srcY = 400 - Math.cos(rad) * len;
                const refX = 400 + Math.sin(rad) * len;
                const refY = 400 - Math.cos(rad) * len;

                return (
                  <g filter="url(#glow)">
                    {/* Light Source */}
                    <circle cx={srcX} cy={srcY} r="8" fill="#FACC15" />
                    <text x={srcX - 14} y={srcY - 14} fill="#FACC15" fontSize="12" fontWeight="700">Laser Source</text>

                    {/* Incident Ray */}
                    <line x1={srcX} y1={srcY} x2="400" y2="400" stroke="#FACC15" strokeWidth="3.5" />
                    {/* Reflected Ray */}
                    <line x1="400" y1="400" x2={refX} y2={refY} stroke="#38BDF8" strokeWidth="3.5" />

                    {/* Angle Arcs */}
                    <path
                      d={`M 400 340 A 60 60 0 0 0 ${400 - Math.sin(rad) * 60} ${400 - Math.cos(rad) * 60}`}
                      fill="none"
                      stroke="#FACC15"
                      strokeWidth="2"
                    />
                    <text x={380 - Math.sin(rad) * 30} y="330" fill="#FACC15" fontSize="13" fontWeight="800">
                      θi = {incidentAngle}°
                    </text>

                    <path
                      d={`M 400 340 A 60 60 0 0 1 ${400 + Math.sin(rad) * 60} ${400 - Math.cos(rad) * 60}`}
                      fill="none"
                      stroke="#38BDF8"
                      strokeWidth="2"
                    />
                    <text x={415 + Math.sin(rad) * 30} y="330" fill="#38BDF8" fontSize="13" fontWeight="800">
                      θr = {incidentAngle}°
                    </text>
                  </g>
                );
              })()}
            </svg>
          )}

          {/* MODE 2: SPHERICAL MIRROR RAY TRACER */}
          {mode === 'mirror' && (
            <svg style={{ width: '100%', height: '100%' }} viewBox="0 0 800 500">
              <rect width="800" height="500" fill="#070A11" />
              {/* Principal Axis */}
              <line x1="50" y1="250" x2="750" y2="250" stroke="#475569" strokeWidth="1.5" />
              <text x="740" y="240" fill="#64748B" fontSize="11" textAnchor="end">Principal Axis</text>

              {/* Mirror Center Pole at X = 550, Y = 250 */}
              {mirrorType === 'concave' ? (
                <path d="M 550 80 Q 520 250 550 420" fill="none" stroke="#38BDF8" strokeWidth="6" strokeLinecap="round" />
              ) : (
                <path d="M 550 80 Q 580 250 550 420" fill="none" stroke="#38BDF8" strokeWidth="6" strokeLinecap="round" />
              )}
              <circle cx="550" cy="250" r="4" fill="#38BDF8" />
              <text x="555" y="270" fill="#38BDF8" fontSize="11" fontWeight="700">Pole (P)</text>

              {/* Focal Point (F) & Center of Curvature (C) */}
              {(() => {
                const scale = 4.5;
                const fPix = mirrorFocalLength * scale;
                const fX = mirrorType === 'concave' ? 550 - fPix : 550 + fPix;
                const cX = mirrorType === 'concave' ? 550 - fPix * 2 : 550 + fPix * 2;

                const objX = 550 - objectDistance * scale;
                const objH = objectHeight * 3.5;

                const img = mirrorResult;
                const imgX = img.v !== Infinity ? 550 + img.v * scale : null;
                const imgH = img.height * 3.5 * (img.orientation === 'Inverted' ? -1 : 1);

                return (
                  <g>
                    {/* Focal Point F */}
                    <circle cx={fX} cy="250" r="4" fill="#FACC15" />
                    <text x={fX} y="270" fill="#FACC15" fontSize="12" fontWeight="800" textAnchor="middle">F ({mirrorFocalLength}cm)</text>

                    {/* Center of Curvature C */}
                    <circle cx={cX} cy="250" r="4" fill="#F59E0B" />
                    <text x={cX} y="270" fill="#F59E0B" fontSize="12" fontWeight="800" textAnchor="middle">C (2F)</text>

                    {/* Object Arrow (Green) */}
                    <line x1={objX} y1="250" x2={objX} y2={250 - objH} stroke="#2ECC71" strokeWidth="4" markerEnd="url(#arrowGreen)" />
                    <circle cx={objX} cy={250 - objH} r="5" fill="#2ECC71" />
                    <text x={objX} y={235 - objH} fill="#2ECC71" fontSize="12" fontWeight="800" textAnchor="middle">
                      Object (u={objectDistance}cm)
                    </text>

                    {/* Image Arrow (Red/Amber) */}
                    {imgX && Math.abs(imgX) < 1200 && (
                      <g>
                        <line
                          x1={imgX}
                          y1="250"
                          x2={imgX}
                          y2={250 + imgH}
                          stroke="#EF4444"
                          strokeWidth="3.5"
                          strokeDasharray={img.type.includes('Virtual') ? '5,4' : 'none'}
                        />
                        <circle cx={imgX} cy={250 + imgH} r="4" fill="#EF4444" />
                        <text x={imgX} y={250 + imgH + (imgH > 0 ? 18 : -8)} fill="#EF4444" fontSize="11" fontWeight="800" textAnchor="middle">
                          Image (v={img.v}cm)
                        </text>
                      </g>
                    )}

                    {/* Ray 1: Parallel to Axis -> Through Focus */}
                    <line x1={objX} y1={250 - objH} x2="540" y2={250 - objH} stroke="rgba(250, 204, 21, 0.7)" strokeWidth="2" />
                    <line x1="540" y1={250 - objH} x2={fX} y2="250" stroke="rgba(250, 204, 21, 0.7)" strokeWidth="2" />

                    {/* Ray 2: Directed towards Focus -> Parallel after reflection */}
                    <line x1={objX} y1={250 - objH} x2="540" y2="310" stroke="rgba(56, 189, 248, 0.7)" strokeWidth="2" />
                    <line x1="540" y1="310" x2="100" y2="310" stroke="rgba(56, 189, 248, 0.7)" strokeWidth="2" />
                  </g>
                );
              })()}
            </svg>
          )}

          {/* MODE 3: SNELL'S LAW REFRACTION TANK */}
          {mode === 'refraction' && (
            <svg style={{ width: '100%', height: '100%' }} viewBox="0 0 800 500">
              <rect width="800" height="500" fill="#070A11" />
              {/* Medium 1 (Top) */}
              <rect x="0" y="0" width="800" height="250" fill="rgba(56, 189, 248, 0.04)" />
              <text x="30" y="40" fill="#94A3B8" fontSize="14" fontWeight="800">MEDIUM 1: Index n₁ = {n1}</text>

              {/* Medium 2 (Bottom - Denser liquid/glass) */}
              <rect x="0" y="250" width="800" height="250" fill="rgba(56, 189, 248, 0.15)" />
              <text x="30" y="290" fill="#38BDF8" fontSize="14" fontWeight="800">MEDIUM 2: Index n₂ = {n2}</text>

              {/* Interface Line at Y = 250 */}
              <line x1="0" y1="250" x2="800" y2="250" stroke="#38BDF8" strokeWidth="2.5" />

              {/* Normal Line at X = 400 */}
              <line x1="400" y1="40" x2="400" y2="460" stroke="#F59E0B" strokeWidth="1.5" strokeDasharray="6,4" />
              <text x="410" y="60" fill="#F59E0B" fontSize="12" fontWeight="700">Normal (N)</text>

              {(() => {
                const rad1 = (refractTheta1 * Math.PI) / 180;
                const len = 210;
                const srcX = 400 - Math.sin(rad1) * len;
                const srcY = 250 - Math.cos(rad1) * len;

                const { theta2, isTIR, criticalAngle } = refractionResult;
                const rad2 = (theta2 * Math.PI) / 180;
                const refrX = 400 + Math.sin(rad2) * len;
                const refrY = 250 + Math.cos(rad2) * len;

                const tirX = 400 + Math.sin(rad1) * len;
                const tirY = 250 - Math.cos(rad1) * len;

                return (
                  <g>
                    {/* Laser Source */}
                    <circle cx={srcX} cy={srcY} r="7" fill="#FACC15" />
                    <text x={srcX - 12} y={srcY - 14} fill="#FACC15" fontSize="12" fontWeight="700">Laser Ray</text>

                    {/* Incident Ray */}
                    <line x1={srcX} y1={srcY} x2="400" y2="250" stroke="#FACC15" strokeWidth="4" />

                    {/* Refracted or Total Internally Reflected Ray */}
                    {isTIR ? (
                      <g>
                        <line x1="400" y1="250" x2={tirX} y2={tirY} stroke="#EF4444" strokeWidth="4" />
                        <text x="420" y="220" fill="#EF4444" fontSize="13" fontWeight="800">⚡ TOTAL INTERNAL REFLECTION (TIR)</text>
                      </g>
                    ) : (
                      <g>
                        <line x1="400" y1="250" x2={refrX} y2={refrY} stroke="#10B981" strokeWidth="4" />
                        <text x={refrX + 10} y={refrY} fill="#10B981" fontSize="13" fontWeight="800">
                          θ₂ = {theta2}°
                        </text>
                      </g>
                    )}

                    {/* Critical Angle Alert */}
                    {criticalAngle && (
                      <text x="30" y="470" fill="#F59E0B" fontSize="12" fontWeight="700">
                        Critical Angle θc = {criticalAngle}°
                      </text>
                    )}
                  </g>
                );
              })()}
            </svg>
          )}

          {/* MODE 4: THIN LENS OPTICAL BENCH */}
          {mode === 'lens' && (
            <svg style={{ width: '100%', height: '100%' }} viewBox="0 0 800 500">
              <rect width="800" height="500" fill="#070A11" />
              {/* Principal Axis */}
              <line x1="40" y1="250" x2="760" y2="250" stroke="#475569" strokeWidth="1.5" />

              {/* Lens at X = 400 */}
              {lensType === 'convex' ? (
                <path d="M 400 80 Q 425 250 400 420 Q 375 250 400 80 Z" fill="rgba(56, 189, 248, 0.2)" stroke="#38BDF8" strokeWidth="3" />
              ) : (
                <path d="M 385 80 L 415 80 Q 400 250 415 420 L 385 420 Q 400 250 385 80 Z" fill="rgba(56, 189, 248, 0.2)" stroke="#38BDF8" strokeWidth="3" />
              )}
              <circle cx="400" cy="250" r="4" fill="#38BDF8" />
              <text x="400" y="270" fill="#38BDF8" fontSize="11" fontWeight="700" textAnchor="middle">Optical Center (O)</text>

              {(() => {
                const scale = 3.5;
                const fPix = lensFocalLength * scale;
                const f1X = 400 - fPix;
                const f2X = 400 + fPix;

                const objX = 400 - lensObjectDist * scale;
                const objH = lensObjectHeight * 3.5;

                const img = lensResult;
                const imgX = img.v !== Infinity ? 400 + img.v * scale : null;
                const imgH = img.height * 3.5 * (img.orientation === 'Inverted' ? 1 : -1);

                return (
                  <g>
                    {/* Focal Points F1 & F2 */}
                    <circle cx={f1X} cy="250" r="4" fill="#FACC15" />
                    <text x={f1X} y="270" fill="#FACC15" fontSize="12" fontWeight="800" textAnchor="middle">F₁ (-{lensFocalLength}cm)</text>

                    <circle cx={f2X} cy="250" r="4" fill="#FACC15" />
                    <text x={f2X} y="270" fill="#FACC15" fontSize="12" fontWeight="800" textAnchor="middle">F₂ (+{lensFocalLength}cm)</text>

                    {/* Object Arrow (Green) */}
                    <line x1={objX} y1="250" x2={objX} y2={250 - objH} stroke="#2ECC71" strokeWidth="4" />
                    <circle cx={objX} cy={250 - objH} r="5" fill="#2ECC71" />
                    <text x={objX} y={235 - objH} fill="#2ECC71" fontSize="12" fontWeight="800" textAnchor="middle">
                      Object (u={lensObjectDist}cm)
                    </text>

                    {/* Image Arrow */}
                    {imgX && Math.abs(imgX) < 1200 && (
                      <g>
                        <line
                          x1={imgX}
                          y1="250"
                          x2={imgX}
                          y2={250 + imgH}
                          stroke="#EF4444"
                          strokeWidth="3.5"
                          strokeDasharray={img.type.includes('Virtual') ? '5,4' : 'none'}
                        />
                        <circle cx={imgX} cy={250 + imgH} r="4" fill="#EF4444" />
                        <text x={imgX} y={250 + imgH + (imgH > 0 ? 18 : -8)} fill="#EF4444" fontSize="11" fontWeight="800" textAnchor="middle">
                          Image (v={img.v}cm)
                        </text>
                      </g>
                    )}

                    {/* Ray Through Optical Center (passes undeflected) */}
                    <line x1={objX} y1={250 - objH} x2="750" y2={250 + (250 - (250 - objH)) * ((750 - 400) / (400 - objX))} stroke="rgba(250, 204, 21, 0.75)" strokeWidth="2" />
                  </g>
                );
              })()}
            </svg>
          )}
        </div>

        {/* Right: Parameter Sliders & Formula Diagnostic Panel */}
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
              Optical Variables
            </h3>
            <p style={{ fontSize: '0.74rem', color: '#8B96AB' }}>
              Real-time parameter adjustment and ray solving.
            </p>
          </div>

          {/* Mode-specific Sliders */}
          {mode === 'reflection' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Angle of Incidence (θi)</span>
                  <span style={{ fontWeight: 800, color: '#FACC15' }}>{incidentAngle}°</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="80"
                  step="1"
                  value={incidentAngle}
                  onChange={(e) => setIncidentAngle(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Mirror Reflectivity</span>
                  <span style={{ fontWeight: 800, color: '#38BDF8' }}>{reflectivity}%</span>
                </div>
                <input
                  type="range"
                  min="50"
                  max="100"
                  step="5"
                  value={reflectivity}
                  onChange={(e) => setReflectivity(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>
            </div>
          )}

          {mode === 'mirror' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', gap: '6px' }}>
                {['concave', 'convex'].map(t => (
                  <button
                    key={t}
                    onClick={() => setMirrorType(t)}
                    style={{
                      flex: 1,
                      padding: '6px',
                      borderRadius: '6px',
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      cursor: 'pointer',
                      border: mirrorType === t ? '1px solid #38BDF8' : '1px solid rgba(255,255,255,0.08)',
                      background: mirrorType === t ? 'rgba(56, 189, 248, 0.2)' : 'transparent',
                      color: mirrorType === t ? '#fff' : '#8B96AB',
                      textTransform: 'capitalize'
                    }}
                  >
                    {t}
                  </button>
                ))}
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Focal Length (f)</span>
                  <span style={{ fontWeight: 800, color: '#FACC15' }}>{mirrorFocalLength} cm</span>
                </div>
                <input
                  type="range"
                  min="10"
                  max="45"
                  step="1"
                  value={mirrorFocalLength}
                  onChange={(e) => setMirrorFocalLength(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Object Distance (u)</span>
                  <span style={{ fontWeight: 800, color: '#2ECC71' }}>{objectDistance} cm</span>
                </div>
                <input
                  type="range"
                  min="12"
                  max="80"
                  step="1"
                  value={objectDistance}
                  onChange={(e) => setObjectDistance(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>
            </div>
          )}

          {mode === 'refraction' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Incident Medium (n₁)</span>
                  <span style={{ fontWeight: 800, color: '#94A3B8' }}>{n1.toFixed(2)}</span>
                </div>
                <input
                  type="range"
                  min="1.0"
                  max="2.4"
                  step="0.05"
                  value={n1}
                  onChange={(e) => setN1(parseFloat(e.target.value))}
                  style={{ width: '100%' }}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Refracting Medium (n₂)</span>
                  <span style={{ fontWeight: 800, color: '#38BDF8' }}>{n2.toFixed(2)}</span>
                </div>
                <input
                  type="range"
                  min="1.0"
                  max="2.4"
                  step="0.05"
                  value={n2}
                  onChange={(e) => setN2(parseFloat(e.target.value))}
                  style={{ width: '100%' }}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Angle of Incidence (θ₁)</span>
                  <span style={{ fontWeight: 800, color: '#FACC15' }}>{refractTheta1}°</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="85"
                  step="1"
                  value={refractTheta1}
                  onChange={(e) => setRefractTheta1(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>
            </div>
          )}

          {mode === 'lens' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', gap: '6px' }}>
                {['convex', 'concave'].map(t => (
                  <button
                    key={t}
                    onClick={() => setLensType(t)}
                    style={{
                      flex: 1,
                      padding: '6px',
                      borderRadius: '6px',
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      cursor: 'pointer',
                      border: lensType === t ? '1px solid #38BDF8' : '1px solid rgba(255,255,255,0.08)',
                      background: lensType === t ? 'rgba(56, 189, 248, 0.2)' : 'transparent',
                      color: lensType === t ? '#fff' : '#8B96AB',
                      textTransform: 'capitalize'
                    }}
                  >
                    {t}
                  </button>
                ))}
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Focal Length (f)</span>
                  <span style={{ fontWeight: 800, color: '#FACC15' }}>{lensFocalLength} cm</span>
                </div>
                <input
                  type="range"
                  min="15"
                  max="50"
                  step="1"
                  value={lensFocalLength}
                  onChange={(e) => setLensFocalLength(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: '4px' }}>
                  <span>Object Distance (u)</span>
                  <span style={{ fontWeight: 800, color: '#2ECC71' }}>{lensObjectDist} cm</span>
                </div>
                <input
                  type="range"
                  min="15"
                  max="80"
                  step="1"
                  value={lensObjectDist}
                  onChange={(e) => setLensObjectDist(parseInt(e.target.value, 10))}
                  style={{ width: '100%' }}
                />
              </div>
            </div>
          )}

          {/* Mathematical Diagnostic Summary Card */}
          <div style={{
            background: 'rgba(255,255,255,0.03)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '10px',
            padding: '12px',
            marginTop: 'auto'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.72rem', fontWeight: 800, color: '#38BDF8', textTransform: 'uppercase', marginBottom: '8px' }}>
              <Info size={13} />
              <span>Solved Optical Law</span>
            </div>

            {mode === 'reflection' && (
              <div style={{ fontSize: '0.78rem', lineHeight: 1.5 }}>
                <div style={{ color: '#FACC15', fontWeight: 700 }}>θi = θr = {incidentAngle}°</div>
                <div style={{ color: '#8B96AB', marginTop: '4px' }}>Law of Reflection: Angle of incidence equals angle of reflection on smooth specular surfaces.</div>
              </div>
            )}

            {mode === 'mirror' && (
              <div style={{ fontSize: '0.78rem', lineHeight: 1.5 }}>
                <div style={{ color: '#38BDF8', fontWeight: 700 }}>1/f = 1/v + 1/u</div>
                <div style={{ marginTop: '4px' }}>Image Distance (v): <strong>{mirrorResult.v} cm</strong></div>
                <div>Magnification (m): <strong>{mirrorResult.m}</strong></div>
                <div style={{ color: mirrorResult.type.includes('Real') ? '#10B981' : '#F59E0B', fontWeight: 700, marginTop: '2px' }}>
                  {mirrorResult.type} · {mirrorResult.orientation}
                </div>
              </div>
            )}

            {mode === 'refraction' && (
              <div style={{ fontSize: '0.78rem', lineHeight: 1.5 }}>
                <div style={{ color: '#38BDF8', fontWeight: 700 }}>n₁·sin(θ₁) = n₂·sin(θ₂)</div>
                {refractionResult.isTIR ? (
                  <div style={{ color: '#EF4444', fontWeight: 800, marginTop: '4px' }}>
                    Critical Angle Exceeded! Total Internal Reflection active.
                  </div>
                ) : (
                  <div style={{ marginTop: '4px' }}>Refraction Angle (θ₂): <strong>{refractionResult.theta2}°</strong></div>
                )}
              </div>
            )}

            {mode === 'lens' && (
              <div style={{ fontSize: '0.78rem', lineHeight: 1.5 }}>
                <div style={{ color: '#38BDF8', fontWeight: 700 }}>1/f = 1/v - 1/u  |  P = 1/f</div>
                <div style={{ marginTop: '4px' }}>Image Distance (v): <strong>{lensResult.v} cm</strong></div>
                <div>Magnification (m): <strong>{lensResult.m}</strong></div>
                <div>Optical Power (P): <strong>{lensResult.power} D</strong></div>
                <div style={{ color: lensResult.type.includes('Real') ? '#10B981' : '#F59E0B', fontWeight: 700, marginTop: '2px' }}>
                  {lensResult.type} · {lensResult.orientation}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
