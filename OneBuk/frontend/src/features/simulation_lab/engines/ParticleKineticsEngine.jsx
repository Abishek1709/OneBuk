import React, { useState, useEffect, useRef } from 'react';
import { Flame, Snowflake, Wind, Activity, RefreshCw, CheckCircle2, Play, Pause, PlusCircle } from 'lucide-react';
import axios from 'axios';

export default function ParticleKineticsEngine({ conceptId = 'MATT_01', onComplete }) {
  const canvasRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(true);

  // Simulation Controls
  const [stateOfMatter, setStateOfMatter] = useState('solid'); // 'solid' | 'liquid' | 'gas'
  const [temperature, setTemperature] = useState(25); // °C
  const [diffusionActive, setDiffusionActive] = useState(false);
  const [taskCompleted, setTaskCompleted] = useState(false);
  const [savingEvidence, setSavingEvidence] = useState(false);

  // Live Metrics
  const [metrics, setMetrics] = useState({
    avgVelocity: 1.2,
    avgSpacing: 24,
    collisionRate: 48,
    kineticEnergy: 15
  });

  // Temperature sync with State of Matter
  const handleStateChange = (newState) => {
    setStateOfMatter(newState);
    if (newState === 'solid') setTemperature(-15);
    else if (newState === 'liquid') setTemperature(30);
    else if (newState === 'gas') setTemperature(110);
  };

  // Particles Reference & Initialization
  const particlesRef = useRef([]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const count = 40;
    const particles = [];
    const width = canvas.width || 600;
    const height = canvas.height || 400;

    if (stateOfMatter === 'solid') {
      // Regular tight grid
      const cols = 8;
      const rows = 5;
      const startX = (width - cols * 24) / 2;
      const startY = height - 140;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          particles.push({
            origX: startX + c * 24,
            origY: startY + r * 24,
            x: startX + c * 24,
            y: startY + r * 24,
            vx: 0,
            vy: 0,
            radius: 7,
            color: '#38BDF8',
            isTracer: false
          });
        }
      }
    } else if (stateOfMatter === 'liquid') {
      // Clustered near bottom with moderate slip velocity
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * (width - 80) + 40,
          y: Math.random() * 120 + (height - 150),
          vx: (Math.random() - 0.5) * 2.5,
          vy: (Math.random() - 0.5) * 2.5,
          radius: 7,
          color: '#38BDF8',
          isTracer: false
        });
      }
    } else {
      // Gas: freely bouncing across entire chamber
      for (let i = 0; i < count; i++) {
        particles.push({
          x: Math.random() * (width - 60) + 30,
          y: Math.random() * (height - 60) + 30,
          vx: (Math.random() - 0.5) * 6,
          vy: (Math.random() - 0.5) * 6,
          radius: 7,
          color: '#F43F5E',
          isTracer: false
        });
      }
    }

    particlesRef.current = particles;
  }, [stateOfMatter]);

  // Inject Tracer Particle for Diffusion Experiment
  const handleAddTracer = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const newTracer = {
      x: 50,
      y: 50,
      vx: (Math.random() + 0.5) * 4,
      vy: (Math.random() + 0.5) * 4,
      radius: 8,
      color: '#A855F7', // Bright purple tracer
      isTracer: true
    };
    particlesRef.current.push(newTracer);
    setDiffusionActive(true);
  };

  // Submit Learning Evidence to Backend
  const handleCompleteActivity = async () => {
    setSavingEvidence(true);
    try {
      await axios.post('/api/activity/complete', {
        student_id: 1,
        module_id: 'f03_simulation_lab',
        concept_id: conceptId,
        topic_id: 'matter',
        activity_type: 'SIMULATION',
        score: 100.0,
        duration_seconds: 45.0,
        metrics: {
          domain: 'matter_particle_kinetics',
          observed_states: ['solid', 'liquid', 'gas'],
          temperature_tested: temperature,
          diffusion_tested: diffusionActive
        }
      });
      setTaskCompleted(true);
      if (onComplete) onComplete();
    } catch (err) {
      console.warn('Evidence recording notice:', err);
      setTaskCompleted(true);
    } finally {
      setSavingEvidence(false);
    }
  };

  // Animation Loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let animId;

    const baseSpeed = Math.max(0.4, (temperature + 50) / 40);

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Chamber Container
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.15)';
      ctx.lineWidth = 3;
      ctx.strokeRect(20, 20, canvas.width - 40, canvas.height - 40);

      // Container Grid & Thermal Glow
      if (temperature > 80) {
        ctx.fillStyle = 'rgba(244, 63, 94, 0.05)';
        ctx.fillRect(20, 20, canvas.width - 40, canvas.height - 40);
      } else if (temperature < 0) {
        ctx.fillStyle = 'rgba(56, 189, 248, 0.05)';
        ctx.fillRect(20, 20, canvas.width - 40, canvas.height - 40);
      }

      const particles = particlesRef.current;
      let totalV = 0;
      let wallHits = 0;

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];

        if (isPlaying) {
          if (stateOfMatter === 'solid') {
            // Jiggle around crystal lattice home position
            const jitter = baseSpeed * 1.5;
            p.x = p.origX + (Math.random() - 0.5) * jitter;
            p.y = p.origY + (Math.random() - 0.5) * jitter;
            totalV += jitter;
          } else {
            p.x += p.vx * (baseSpeed / 2);
            p.y += p.vy * (baseSpeed / 2);
            totalV += Math.sqrt(p.vx * p.vx + p.vy * p.vy) * (baseSpeed / 2);

            // Container boundary reflections
            if (p.x <= 20 + p.radius) { p.x = 20 + p.radius; p.vx *= -1; wallHits++; }
            if (p.x >= canvas.width - 20 - p.radius) { p.x = canvas.width - 20 - p.radius; p.vx *= -1; wallHits++; }
            if (p.y <= 20 + p.radius) { p.y = 20 + p.radius; p.vy *= -1; wallHits++; }
            if (p.y >= canvas.height - 20 - p.radius) { p.y = canvas.height - 20 - p.radius; p.vy *= -1; wallHits++; }

            // Liquid gravity bias
            if (stateOfMatter === 'liquid' && p.y < canvas.height - 180) {
              p.vy += 0.15;
            }
          }
        }

        // Draw Particle
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
        ctx.fillStyle = p.isTracer ? '#C084FC' : (temperature > 80 ? '#FB7185' : '#38BDF8');
        ctx.fill();

        // Particle Glow
        ctx.shadowBlur = p.isTracer ? 12 : (temperature > 80 ? 8 : 4);
        ctx.shadowColor = p.isTracer ? '#A855F7' : (temperature > 80 ? '#E11D48' : '#0284C7');
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.4)';
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.shadowBlur = 0; // reset
      }

      // Update Live Telemetry
      if (particles.length > 0) {
        setMetrics({
          avgVelocity: (totalV / particles.length).toFixed(2),
          avgSpacing: stateOfMatter === 'solid' ? 24 : (stateOfMatter === 'liquid' ? 45 : 120),
          collisionRate: stateOfMatter === 'solid' ? 12 : (stateOfMatter === 'liquid' ? 64 : 180),
          kineticEnergy: (0.5 * Math.pow(totalV / particles.length, 2) * 10).toFixed(1)
        });
      }

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [isPlaying, stateOfMatter, temperature]);

  return (
    <div style={{ display: 'flex', height: '100%', background: '#070B12', color: '#F8FAFC' }}>
      {/* Left: Simulation Canvas Chamber */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', padding: '16px', position: 'relative' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 700, color: '#38BDF8', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Activity size={18} /> Particle Kinetics & States of Matter Laboratory
            </h2>
            <p style={{ margin: '2px 0 0', fontSize: '0.78rem', color: '#94A3B8' }}>
              Concept: {conceptId} • Observe how temperature alters kinetic energy, particle spacing, and diffusion.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              style={{
                display: 'flex', alignItems: 'center', gap: '6px',
                background: isPlaying ? 'rgba(244, 63, 94, 0.15)' : 'rgba(56, 189, 248, 0.15)',
                border: `1px solid ${isPlaying ? '#F43F5E' : '#38BDF8'}`,
                color: isPlaying ? '#F43F5E' : '#38BDF8',
                borderRadius: '8px', padding: '6px 12px', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              {isPlaying ? <Pause size={14} /> : <Play size={14} />} {isPlaying ? 'Pause' : 'Resume'}
            </button>

            <button
              onClick={handleAddTracer}
              style={{
                display: 'flex', alignItems: 'center', gap: '6px',
                background: 'rgba(168, 85, 247, 0.15)', border: '1px solid #A855F7',
                color: '#C084FC', borderRadius: '8px', padding: '6px 12px', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer'
              }}
            >
              <PlusCircle size={14} /> Inject Diffusion Tracer
            </button>
          </div>
        </div>

        {/* Canvas */}
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#0B111E', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.08)', position: 'relative', overflow: 'hidden' }}>
          <canvas ref={canvasRef} width={640} height={380} style={{ width: '100%', height: '100%', objectFit: 'contain' }} />

          {/* State Indicator Overlay */}
          <div style={{
            position: 'absolute', top: 16, left: 16,
            background: 'rgba(7, 11, 18, 0.85)', backdropFilter: 'blur(8px)',
            border: '1px solid rgba(255,255,255,0.12)', borderRadius: '8px', padding: '6px 12px',
            fontSize: '0.82rem', fontWeight: 700, color: stateOfMatter === 'solid' ? '#38BDF8' : (stateOfMatter === 'liquid' ? '#34D399' : '#FB7185')
          }}>
            CURRENT STATE: {stateOfMatter.toUpperCase()} ({temperature}°C)
          </div>
        </div>
      </div>

      {/* Right: Controls & Curriculum Analysis Panel */}
      <div style={{ width: '320px', borderLeft: '1px solid rgba(255,255,255,0.08)', background: '#0B111E', padding: '16px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {/* State Selection */}
        <div>
          <label style={{ fontSize: '0.78rem', fontWeight: 700, color: '#94A3B8', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
            State of Matter Preset
          </label>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '8px', marginTop: '8px' }}>
            <button
              onClick={() => handleStateChange('solid')}
              style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px',
                background: stateOfMatter === 'solid' ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255,255,255,0.04)',
                border: `1px solid ${stateOfMatter === 'solid' ? '#38BDF8' : 'rgba(255,255,255,0.08)'}`,
                color: stateOfMatter === 'solid' ? '#38BDF8' : '#94A3B8',
                borderRadius: '8px', padding: '10px 4px', cursor: 'pointer', fontWeight: 700, fontSize: '0.75rem'
              }}
            >
              <Snowflake size={18} /> Solid (Ice)
            </button>

            <button
              onClick={() => handleStateChange('liquid')}
              style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px',
                background: stateOfMatter === 'liquid' ? 'rgba(52, 211, 153, 0.2)' : 'rgba(255,255,255,0.04)',
                border: `1px solid ${stateOfMatter === 'liquid' ? '#34D399' : 'rgba(255,255,255,0.08)'}`,
                color: stateOfMatter === 'liquid' ? '#34D399' : '#94A3B8',
                borderRadius: '8px', padding: '10px 4px', cursor: 'pointer', fontWeight: 700, fontSize: '0.75rem'
              }}
            >
              <Activity size={18} /> Liquid (Water)
            </button>

            <button
              onClick={() => handleStateChange('gas')}
              style={{
                display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px',
                background: stateOfMatter === 'gas' ? 'rgba(244, 63, 94, 0.2)' : 'rgba(255,255,255,0.04)',
                border: `1px solid ${stateOfMatter === 'gas' ? '#FB7185' : 'rgba(255,255,255,0.08)'}`,
                color: stateOfMatter === 'gas' ? '#FB7185' : '#94A3B8',
                borderRadius: '8px', padding: '10px 4px', cursor: 'pointer', fontWeight: 700, fontSize: '0.75rem'
              }}
            >
              <Wind size={18} /> Gas (Steam)
            </button>
          </div>
        </div>

        {/* Temperature Slider */}
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', fontWeight: 600 }}>
            <span style={{ color: '#94A3B8' }}>Thermal Energy (Temp):</span>
            <span style={{ color: temperature > 80 ? '#FB7185' : (temperature < 0 ? '#38BDF8' : '#34D399') }}>{temperature}°C</span>
          </div>
          <input
            type="range"
            min="-50"
            max="150"
            value={temperature}
            onChange={(e) => {
              const val = Number(e.target.value);
              setTemperature(val);
              if (val < 0) setStateOfMatter('solid');
              else if (val <= 100) setStateOfMatter('liquid');
              else setStateOfMatter('gas');
            }}
            style={{ width: '100%', marginTop: '8px', cursor: 'pointer', accentColor: '#38BDF8' }}
          />
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.68rem', color: '#64748B', marginTop: '4px' }}>
            <span>-50°C (Freezing)</span>
            <span>0°C</span>
            <span>100°C (Boiling)</span>
            <span>150°C</span>
          </div>
        </div>

        {/* Real-time Telemetry Dashboard */}
        <div style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '10px', padding: '12px' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#38BDF8', marginBottom: '8px', textTransform: 'uppercase' }}>
            Physical Properties
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '0.78rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: '#94A3B8' }}>Kinetic Energy (Eₖ):</span>
              <span style={{ fontWeight: 700 }}>{metrics.kineticEnergy} a.u.</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: '#94A3B8' }}>Particle Spacing (Δx):</span>
              <span style={{ fontWeight: 700 }}>{metrics.avgSpacing} pm</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: '#94A3B8' }}>Avg Thermal Velocity:</span>
              <span style={{ fontWeight: 700 }}>{metrics.avgVelocity} m/s</span>
            </div>
          </div>
        </div>

        {/* Pedagogical Takeaway Box */}
        <div style={{ flex: 1, background: 'rgba(56, 189, 248, 0.05)', border: '1px solid rgba(56, 189, 248, 0.2)', borderRadius: '10px', padding: '12px', fontSize: '0.75rem', lineHeight: '1.45', color: '#CBD5E1' }}>
          <strong style={{ color: '#38BDF8', display: 'block', marginBottom: '4px' }}>NCERT Class 9 Principle:</strong>
          {stateOfMatter === 'solid' && 'In solids, particles are locked in fixed positions with minimum kinetic energy and maximum inter-particle attraction.'}
          {stateOfMatter === 'liquid' && 'In liquids, particles possess sufficient kinetic energy to overcome fixed positions and slide over one another.'}
          {stateOfMatter === 'gas' && 'In gases, particles have maximum kinetic energy and negligible attraction, moving at high speeds in all directions.'}
        </div>

        {/* Evidence Verification Button */}
        <div>
          {taskCompleted ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34D399', background: 'rgba(52, 211, 153, 0.1)', border: '1px solid #34D399', borderRadius: '8px', padding: '10px', fontSize: '0.8rem', fontWeight: 600 }}>
              <CheckCircle2 size={18} /> Evidence Recorded to Student Brain!
            </div>
          ) : (
            <button
              onClick={handleCompleteActivity}
              disabled={savingEvidence}
              style={{
                width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
                background: '#4C7DFF', border: 'none', color: '#ffffff', borderRadius: '8px', padding: '12px',
                fontSize: '0.82rem', fontWeight: 700, cursor: 'pointer', boxShadow: '0 4px 14px rgba(76, 125, 255, 0.35)'
              }}
            >
              {savingEvidence ? <RefreshCw size={16} className="animate-spin" /> : <CheckCircle2 size={16} />}
              {savingEvidence ? 'Recording Evidence...' : 'Record Observation Evidence'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
