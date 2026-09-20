import React, { useState, useEffect } from 'react';
import axios from 'axios';
import MultimeterDisplay from '../components/MultimeterDisplay';
import PredictionModal from '../components/PredictionModal';
import PredictionFeedback from '../components/PredictionFeedback';

export default function CircuitLabEngine({ schema, conceptId = 'EC_05' }) {
  // Circuit Component Configuration State
  const [batteryVoltage, setBatteryVoltage] = useState(9.0);
  const [resistorValue, setResistorValue] = useState(100.0);
  const [resistor2Value, setResistor2Value] = useState(100.0);
  const [hasSecondResistor, setHasSecondResistor] = useState(false);
  const [resistor2Mode, setResistor2Mode] = useState('series'); // 'series' or 'parallel'
  const [isSwitchClosed, setIsSwitchClosed] = useState(true);
  const [hasLed, setHasLed] = useState(true);
  const [isDirectShort, setIsDirectShort] = useState(false);

  // Probes & Multimeter State
  const [probeNodes, setProbeNodes] = useState({ pos: '1', neg: '0' });

  // Simulation & Cognitive Loop State
  const [isSimulating, setIsSimulating] = useState(false);
  const [showPredictionModal, setShowPredictionModal] = useState(false);
  const [solverResult, setSolverResult] = useState(null);
  const [traceData, setTraceData] = useState(null);
  const [actionsLog, setActionsLog] = useState(['Initial circuit assembled']);
  const [animTime, setAnimTime] = useState(0);

  const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
  const sessionId = localStorage.getItem('session_id') || 'sess_circuit_lab';

  // Build the authoritative components array for MNA solver
  const compileCircuitComponents = () => {
    if (isDirectShort) {
      // Direct short: Battery connected directly to Node 0 on both sides or zero-ohm loop
      return [
        { id: 'B1', type: 'Battery', value: batteryVoltage, node_pos: '0', node_neg: '0' }
      ];
    }

    const comps = [
      { id: 'B1', type: 'Battery', value: batteryVoltage, node_pos: '1', node_neg: '0' },
      { id: 'SW1', type: 'Switch', is_closed: isSwitchClosed, node_pos: '1', node_neg: '2' },
      { id: 'R1', type: 'Resistor', value: resistorValue, node_pos: '2', node_neg: '3' }
    ];

    if (hasSecondResistor) {
      if (resistor2Mode === 'series') {
        // In series between Node 3 and Node 4
        comps.push({ id: 'R2', type: 'Resistor', value: resistor2Value, node_pos: '3', node_neg: '4' });
        if (hasLed) {
          comps.push({ id: 'LED1', type: 'LED', value: 50.0, node_pos: '4', node_neg: '0' });
        } else {
          comps.push({ id: 'W1', type: 'Wire', value: 0.0, node_pos: '4', node_neg: '0' });
        }
      } else {
        // Parallel: R2 placed across Node 2 and Node 3
        comps.push({ id: 'R2', type: 'Resistor', value: resistor2Value, node_pos: '2', node_neg: '3' });
        if (hasLed) {
          comps.push({ id: 'LED1', type: 'LED', value: 50.0, node_pos: '3', node_neg: '0' });
        } else {
          comps.push({ id: 'W1', type: 'Wire', value: 0.0, node_pos: '3', node_neg: '0' });
        }
      }
    } else {
      if (hasLed) {
        comps.push({ id: 'LED1', type: 'LED', value: 50.0, node_pos: '3', node_neg: '0' });
      } else {
        comps.push({ id: 'W1', type: 'Wire', value: 0.0, node_pos: '3', node_neg: '0' });
      }
    }

    return comps;
  };

  // Run MNA solve automatically when components change (local fast-preview)
  useEffect(() => {
    // Generate initial baseline trace or run simulation on startup
    const timer = setInterval(() => {
      setAnimTime(t => (t + 1) % 100);
    }, 50);
    return () => clearInterval(timer);
  }, []);

  // Synchronize live circuit state to localStorage for seamless Socratic Coach awareness
  useEffect(() => {
    let req = resistorValue;
    if (hasSecondResistor) {
      if (resistor2Mode === 'series') {
        req = resistorValue + resistor2Value;
      } else {
        req = (resistorValue * resistor2Value) / (resistorValue + resistor2Value || 1);
      }
    }
    if (hasLed) req += 50.0;

    const calcCurrent = !isSwitchClosed ? 0 : isDirectShort ? 999.0 : (batteryVoltage / (req || 0.001));
    const isOvercurrent = isDirectShort || calcCurrent > 0.35 || (batteryVoltage >= 24 && resistorValue <= 20);

    const circuitStateObj = {
      battery_voltage: batteryVoltage,
      resistor_1_ohms: resistorValue,
      resistor_2_ohms: hasSecondResistor ? resistor2Value : null,
      resistor_2_mode: hasSecondResistor ? resistor2Mode : null,
      switch_closed: isSwitchClosed,
      has_led: hasLed,
      is_direct_short: isDirectShort,
      calculated_current_a: Number(calcCurrent.toFixed(4)),
      is_overcurrent: isOvercurrent,
      summary: !isSwitchClosed
        ? `Open circuit (switch open, 0A)`
        : isDirectShort
        ? `Direct short circuit across battery ${batteryVoltage}V`
        : `Battery ${batteryVoltage}V, Resistor ${resistorValue}Ω${hasSecondResistor ? `, R2 ${resistor2Value}Ω (${resistor2Mode})` : ''}, Current ${(calcCurrent * 1000).toFixed(1)}mA${isOvercurrent ? ' [OVERCURRENT / BULB BURNOUT]' : ''}`
    };

    try {
      localStorage.setItem('last_circuit_state', JSON.stringify(circuitStateObj));
    } catch (e) {
      console.warn('Circuit state storage failed:', e);
    }
  }, [batteryVoltage, resistorValue, resistor2Value, hasSecondResistor, resistor2Mode, isSwitchClosed, hasLed, isDirectShort]);

  const handleAction = (actionDesc) => {
    setActionsLog(prev => [...prev.slice(-9), actionDesc]);
  };

  const handleCommitPrediction = async (predictionPayload) => {
    setShowPredictionModal(false);
    setIsSimulating(true);

    const circuitComponents = compileCircuitComponents();
    const payload = {
      student_id: studentId,
      session_id: sessionId,
      concept_id: conceptId || 'EC_05',
      task_id: schema?.task_id || `SIM_${conceptId || 'EC_05'}_01`,
      circuit_components: circuitComponents,
      target_current: schema?.target_current || 0.09,
      prediction: predictionPayload,
      actions: actionsLog.map(desc => ({ action: desc, timestamp: new Date().toISOString() })),
      response_latency_seconds: predictionPayload.response_latency_seconds,
      explanation: predictionPayload.explanation
    };

    try {
      const res = await axios.post('/api/v1/interact/simulation', payload);
      setTraceData(res.data);
      const output = res.data.evidence?.metadata?.solver_output;
      if (output) {
        setSolverResult(output);
      }
    } catch (err) {
      console.error('Simulation execution failed:', err);
    } finally {
      setIsSimulating(false);
    }
  };

  // Derive display values
  const totalCurrent = solverResult?.total_current ?? (isSwitchClosed && !isDirectShort ? (batteryVoltage / (resistorValue + 50)) : 0.0);
  const eqResistance = solverResult?.equivalent_resistance ?? (isSwitchClosed && !isDirectShort ? (resistorValue + 50) : Infinity);
  const nodeVoltages = solverResult?.node_voltages || {
    '0': 0.0,
    '1': batteryVoltage,
    '2': isSwitchClosed ? batteryVoltage : 0.0,
    '3': isSwitchClosed ? (batteryVoltage * 50 / (resistorValue + 50)) : 0.0
  };

  const isCurrentFlowing = totalCurrent > 0.005 && isSwitchClosed && !isDirectShort;
  const isLedLit = isCurrentFlowing && hasLed && totalCurrent < 0.06;
  const isLedOvercurrent = totalCurrent >= 0.06 && isSwitchClosed;

  return (
    <div style={{
      width: '100%',
      maxWidth: '850px',
      margin: '0 auto',
      display: 'flex',
      flexDirection: 'column',
      gap: '1.5rem',
      color: '#f8fafc'
    }}>
      {/* Top Banner with Task Objective */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(2, 132, 199, 0.15) 0%, rgba(15, 23, 42, 0.6) 100%)',
        border: '1px solid rgba(56, 189, 248, 0.3)',
        borderRadius: '16px',
        padding: '1.25rem',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span style={{ fontSize: '1.4rem' }}>⚡</span>
            <h2 style={{ margin: 0, fontSize: '1.2rem', fontWeight: '800', color: '#38bdf8' }}>
              {schema?.title || "Ohm's Law & Circuit Equilibrium Lab"}
            </h2>
          </div>
          <p style={{ margin: '4px 0 0 0', fontSize: '0.85rem', color: '#94a3b8' }}>
            {schema?.description || "Construct a closed circuit, hypothesize the electrical outcome, and test with authoritative MNA physics."}
          </p>
        </div>

        <button
          onClick={() => setShowPredictionModal(true)}
          disabled={isSimulating}
          style={{
            background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
            border: 'none',
            color: '#fff',
            padding: '0.75rem 1.5rem',
            borderRadius: '12px',
            fontWeight: '800',
            fontSize: '0.95rem',
            cursor: 'pointer',
            boxShadow: '0 4px 16px rgba(2, 132, 199, 0.4)',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
            transition: 'transform 0.1s'
          }}
        >
          {isSimulating ? (
            <><span>⚙️</span> Solving MNA...</>
          ) : (
            <><span>🎯</span> Predict & Test Circuit</>
          )}
        </button>
      </div>

      {/* Main Canvas & Multimeter Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '1.5rem', alignItems: 'start' }}>
        
        {/* Interactive SVG Circuit Canvas */}
        <div style={{
          background: '#0a1120',
          border: isDirectShort ? '2px solid #ef4444' : '1px solid rgba(255,255,255,0.1)',
          borderRadius: '16px',
          padding: '1rem',
          position: 'relative',
          boxShadow: '0 8px 32px rgba(0,0,0,0.5)',
          overflow: 'hidden'
        }}>
          {/* Canvas Title & Status Pill */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '0.8rem', fontWeight: '700', color: '#64748b', letterSpacing: '0.05em' }}>
              SCHEMATIC BREADBOARD (NODE 0 = GND)
            </span>
            <span style={{
              fontSize: '0.75rem',
              fontWeight: '700',
              padding: '2px 8px',
              borderRadius: '8px',
              background: isDirectShort ? 'rgba(239, 68, 68, 0.2)' : isCurrentFlowing ? 'rgba(34, 197, 94, 0.2)' : 'rgba(148, 163, 184, 0.2)',
              color: isDirectShort ? '#f87171' : isCurrentFlowing ? '#4ade80' : '#94a3b8'
            }}>
              {isDirectShort ? '⚠️ SHORT CIRCUIT' : isCurrentFlowing ? '⚡ CLOSED LOOP (FLOWING)' : '⭕ OPEN CIRCUIT'}
            </span>
          </div>

          {/* SVG Circuit Schematic */}
          <svg viewBox="0 0 460 320" style={{ width: '100%', height: 'auto', display: 'block' }}>
            <defs>
              {/* Glow filter for lit LED */}
              <filter id="led-glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="8" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
              <pattern id="grid-dots" width="20" height="20" patternUnits="userSpaceOnUse">
                <circle cx="2" cy="2" r="1" fill="rgba(255,255,255,0.06)" />
              </pattern>
            </defs>

            {/* Grid background */}
            <rect width="460" height="320" fill="url(#grid-dots)" />

            {/* Circuit Wire Paths (Loop: (60,70) -> (230,70) -> (400,70) -> (400,250) -> (60,250) -> (60,70)) */}
            {/* Top Wire Segment 1: Battery (+) to Switch */}
            <line x1="60" y1="70" x2="160" y2="70" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />
            {/* Top Wire Segment 2: Switch to Resistor */}
            <line x1="220" y1="70" x2="260" y2="70" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />
            {/* Top Wire Segment 3: Resistor to Right Column */}
            <line x1="340" y1="70" x2="400" y2="70" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />

            {/* Right Wire (Down): Through Load / LED */}
            <line x1="400" y1="70" x2="400" y2="130" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />
            <line x1="400" y1="190" x2="400" y2="250" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />

            {/* Bottom Return Wire: Right to Left (GND, Node 0) */}
            <line x1="400" y1="250" x2="60" y2="250" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />

            {/* Left Wire: Up into Battery (-) */}
            <line x1="60" y1="250" x2="60" y2="190" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />
            <line x1="60" y1="130" x2="60" y2="70" stroke={isCurrentFlowing ? '#38bdf8' : '#475569'} strokeWidth="3" />

            {/* Current animation dots */}
            {isCurrentFlowing && (
              <>
                <circle cx={(60 + (animTime * 3.4)) % 400} cy="70" r="3" fill="#38bdf8" />
                <circle cx="400" cy={(70 + (animTime * 1.8)) % 250} r="3" fill="#38bdf8" />
                <circle cx={(400 - (animTime * 3.4) + 400) % 400 + 60} cy="250" r="3" fill="#38bdf8" />
                <circle cx="60" cy={(250 - (animTime * 1.8) + 250) % 250 + 70} r="3" fill="#38bdf8" />
              </>
            )}

            {/* Component 1: BATTERY (at left, x=60, y=160) */}
            <g transform="translate(60, 160)">
              {/* Dual plates */}
              <line x1="-20" y1="-15" x2="20" y2="-15" stroke="#38bdf8" strokeWidth="4" />
              <line x1="-12" y1="15" x2="12" y2="15" stroke="#ef4444" strokeWidth="3" />
              <text x="28" y="-12" fill="#38bdf8" fontSize="11" fontWeight="bold">+</text>
              <text x="20" y="18" fill="#ef4444" fontSize="11" fontWeight="bold">-</text>
              <rect x="-35" y="-28" width="70" height="56" fill="transparent" stroke="none" />
              <text x="-48" y="2" fill="#cbd5e1" fontSize="10" fontWeight="bold" textAnchor="end">
                {batteryVoltage}V
              </text>
            </g>

            {/* Component 2: SWITCH (top middle-left, x=190, y=70) */}
            <g
              transform="translate(190, 70)"
              onClick={() => {
                const next = !isSwitchClosed;
                setIsSwitchClosed(next);
                handleAction(`Toggled switch to ${next ? 'CLOSED' : 'OPEN'}`);
              }}
              style={{ cursor: 'pointer' }}
            >
              {/* Switch terminals */}
              <circle cx="-30" cy="0" r="4" fill="#94a3b8" />
              <circle cx="30" cy="0" r="4" fill="#94a3b8" />
              {/* Blade */}
              {isSwitchClosed ? (
                <line x1="-30" y1="0" x2="30" y2="0" stroke="#22c55e" strokeWidth="4" />
              ) : (
                <line x1="-30" y1="0" x2="20" y2="-22" stroke="#ef4444" strokeWidth="4" />
              )}
              <text x="0" y="-15" fill={isSwitchClosed ? '#86efac' : '#fca5a5'} fontSize="9" fontWeight="bold" textAnchor="middle">
                {isSwitchClosed ? 'SW: CLOSED' : 'SW: OPEN'} (Click)
              </text>
            </g>

            {/* Component 3: RESISTOR 1 (top middle-right, x=300, y=70) */}
            <g transform="translate(300, 70)">
              {/* Resistor body (Zigzag or Rectangular Box) */}
              <rect x="-35" y="-12" width="70" height="24" rx="4" fill="#1e293b" stroke="#38bdf8" strokeWidth="2" />
              {/* Color bands */}
              <line x1="-15" y1="-10" x2="-15" y2="10" stroke="#f59e0b" strokeWidth="3" />
              <line x1="-5" y1="-10" x2="-5" y2="10" stroke="#000" strokeWidth="3" />
              <line x1="5" y1="-10" x2="5" y2="10" stroke="#8b5cf6" strokeWidth="3" />
              <text x="0" y="25" fill="#38bdf8" fontSize="10" fontWeight="bold" textAnchor="middle">
                R1: {resistorValue}Ω
              </text>
            </g>

            {/* Component 4: LED / LOAD (at right, x=400, y=160) */}
            <g transform="translate(400, 160)">
              {hasLed ? (
                <>
                  {/* Glowing background halo if lit */}
                  {isLedLit && (
                    <circle cx="0" cy="0" r="24" fill="#22c55e" opacity="0.4" filter="url(#led-glow)" />
                  )}
                  {/* Diode body */}
                  <polygon
                    points="-14,-14 14,-14 0,14"
                    fill={isLedLit ? '#4ade80' : isLedOvercurrent ? '#ef4444' : '#334155'}
                    stroke={isLedLit ? '#22c55e' : '#64748b'}
                    strokeWidth="2"
                  />
                  <line x1="-14" y1="14" x2="14" y2="14" stroke={isLedLit ? '#22c55e' : '#64748b'} strokeWidth="2" />
                  {/* Light rays */}
                  {isLedLit && (
                    <>
                      <line x1="16" y1="-8" x2="26" y2="-16" stroke="#4ade80" strokeWidth="2" />
                      <line x1="18" y1="2" x2="28" y2="-4" stroke="#4ade80" strokeWidth="2" />
                    </>
                  )}
                  {isLedOvercurrent && (
                    <text x="25" y="5" fill="#ef4444" fontSize="12" fontWeight="bold">💥 BLOWN</text>
                  )}
                  <text x="-25" y="4" fill="#cbd5e1" fontSize="10" fontWeight="bold" textAnchor="end">
                    LED
                  </text>
                </>
              ) : (
                <>
                  <rect x="-15" y="-15" width="30" height="30" fill="#334155" stroke="#94a3b8" />
                  <text x="0" y="25" fill="#cbd5e1" fontSize="9" textAnchor="middle">WIRE LOAD</text>
                </>
              )}
            </g>

            {/* Node ID Badges for Educational Traceability */}
            <g transform="translate(60, 50)">
              <circle cx="0" cy="0" r="9" fill="#0284c7" />
              <text x="0" y="3" fill="#fff" fontSize="9" fontWeight="bold" textAnchor="middle">1</text>
            </g>
            <g transform="translate(235, 50)">
              <circle cx="0" cy="0" r="9" fill="#0284c7" />
              <text x="0" y="3" fill="#fff" fontSize="9" fontWeight="bold" textAnchor="middle">2</text>
            </g>
            <g transform="translate(365, 50)">
              <circle cx="0" cy="0" r="9" fill="#0284c7" />
              <text x="0" y="3" fill="#fff" fontSize="9" fontWeight="bold" textAnchor="middle">3</text>
            </g>
            <g transform="translate(230, 270)">
              <circle cx="0" cy="0" r="9" fill="#475569" />
              <text x="0" y="3" fill="#fff" fontSize="9" fontWeight="bold" textAnchor="middle">0</text>
              <text x="18" y="4" fill="#94a3b8" fontSize="9">GND (0V)</text>
            </g>
          </svg>
        </div>

        {/* Right Side: Digital Multimeter & Probes */}
        <div>
          <MultimeterDisplay
            measurements={solverResult?.measurements || {}}
            nodeVoltages={nodeVoltages}
            totalCurrent={totalCurrent}
            equivalentResistance={eqResistance}
            selectedProbeNodes={probeNodes}
            onProbeSelect={setProbeNodes}
          />
        </div>
      </div>

      {/* Interactive Controls Drawer */}
      <div style={{
        background: '#0f172a',
        border: '1px solid rgba(255,255,255,0.08)',
        borderRadius: '16px',
        padding: '1.25rem',
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
        gap: '1rem'
      }}>
        {/* Battery Control */}
        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.35rem', fontWeight: 'bold' }}>
            🔋 BATTERY VOLTAGE
          </label>
          <div style={{ display: 'flex', gap: '0.35rem' }}>
            {[3.0, 6.0, 9.0, 12.0].map(v => (
              <button
                key={`v-${v}`}
                onClick={() => {
                  setBatteryVoltage(v);
                  handleAction(`Changed battery to ${v}V`);
                }}
                style={{
                  flex: 1,
                  padding: '6px 0',
                  borderRadius: '6px',
                  border: batteryVoltage === v ? '1px solid #38bdf8' : '1px solid rgba(255,255,255,0.1)',
                  background: batteryVoltage === v ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255,255,255,0.02)',
                  color: '#fff',
                  fontSize: '0.8rem',
                  fontWeight: 'bold',
                  cursor: 'pointer'
                }}
              >
                {v}V
              </button>
            ))}
          </div>
        </div>

        {/* Resistor 1 Control */}
        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.35rem', fontWeight: 'bold' }}>
            ⚡ RESISTOR R1
          </label>
          <div style={{ display: 'flex', gap: '0.35rem' }}>
            {[10.0, 50.0, 100.0, 220.0].map(r => (
              <button
                key={`r1-${r}`}
                onClick={() => {
                  setResistorValue(r);
                  handleAction(`Set R1 to ${r}Ω`);
                }}
                style={{
                  flex: 1,
                  padding: '6px 0',
                  borderRadius: '6px',
                  border: resistorValue === r ? '1px solid #38bdf8' : '1px solid rgba(255,255,255,0.1)',
                  background: resistorValue === r ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255,255,255,0.02)',
                  color: '#fff',
                  fontSize: '0.8rem',
                  fontWeight: 'bold',
                  cursor: 'pointer'
                }}
              >
                {r}Ω
              </button>
            ))}
          </div>
        </div>

        {/* Switch Control */}
        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.35rem', fontWeight: 'bold' }}>
            🔘 KNIFE SWITCH
          </label>
          <button
            onClick={() => {
              const next = !isSwitchClosed;
              setIsSwitchClosed(next);
              handleAction(`Switched to ${next ? 'CLOSED' : 'OPEN'}`);
            }}
            style={{
              width: '100%',
              padding: '6px 0',
              borderRadius: '6px',
              border: isSwitchClosed ? '1px solid #22c55e' : '1px solid #ef4444',
              background: isSwitchClosed ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
              color: isSwitchClosed ? '#86efac' : '#fca5a5',
              fontSize: '0.85rem',
              fontWeight: 'bold',
              cursor: 'pointer'
            }}
          >
            {isSwitchClosed ? 'State: CLOSED (Conducting)' : 'State: OPEN (High-Z)'}
          </button>
        </div>

        {/* Short Circuit Preset Toggle */}
        <div>
          <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '0.35rem', fontWeight: 'bold' }}>
            ⚠️ HAZARD TEST
          </label>
          <button
            onClick={() => {
              const next = !isDirectShort;
              setIsDirectShort(next);
              handleAction(`Direct short circuit test: ${next ? 'ACTIVE' : 'OFF'}`);
            }}
            style={{
              width: '100%',
              padding: '6px 0',
              borderRadius: '6px',
              border: isDirectShort ? '1px solid #ef4444' : '1px solid rgba(255,255,255,0.1)',
              background: isDirectShort ? 'rgba(239, 68, 68, 0.25)' : 'rgba(255,255,255,0.02)',
              color: isDirectShort ? '#f87171' : '#94a3b8',
              fontSize: '0.8rem',
              fontWeight: 'bold',
              cursor: 'pointer'
            }}
          >
            {isDirectShort ? 'Direct Short ACTIVE' : 'Simulate Direct Short'}
          </button>
        </div>
      </div>

      {/* Prediction Feedback & Socratic Coach Response Card */}
      {traceData && (
        <PredictionFeedback
          traceData={traceData}
          onDismiss={() => setTraceData(null)}
        />
      )}

      {/* Prediction Modal Dialog */}
      <PredictionModal
        isOpen={showPredictionModal}
        onClose={() => setShowPredictionModal(false)}
        onCommit={handleCommitPrediction}
        circuitSummary={`${batteryVoltage}V Battery, ${resistorValue}Ω Resistor, Switch: ${isSwitchClosed ? 'Closed' : 'Open'}, LED: ${hasLed ? 'Connected' : 'None'}`}
      />
    </div>
  );
}
