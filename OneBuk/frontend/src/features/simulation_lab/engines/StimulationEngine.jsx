import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';

const StimulationEngine = ({ schema }) => {
  const [models, setModels] = useState([]);
  const [controllers, setControllers] = useState([]);
  const [selectedModel, setSelectedModel] = useState('izhikevich');
  const [selectedController, setSelectedController] = useState('pid');
  const [duration, setDuration] = useState(500);
  const [dt, setDt] = useState(0.05);
  const [baselineCurrent, setBaselineCurrent] = useState(10.0);
  const [setpoint, setSetpoint] = useState(0.5);

  const [isRunning, setIsRunning] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  
  const canvasRef = useRef(null);

  // Initialize and populate values from the schema's topic stimulation configuration
  useEffect(() => {
    if (schema && schema.stimulation_config) {
      const cfg = schema.stimulation_config;
      if (cfg.model) setSelectedModel(cfg.model);
      if (cfg.controller) setSelectedController(cfg.controller);
      if (cfg.duration_ms) setDuration(cfg.duration_ms);
      if (cfg.baseline_current) setBaselineCurrent(cfg.baseline_current);
      if (cfg.target_setpoint) setSetpoint(cfg.target_setpoint);
    }
  }, [schema]);

  // Fetch models & controllers from Flask backend
  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const res = await axios.get('http://localhost:5000/api/stimulation/models');
        setModels(res.data.models || []);
        setControllers(res.data.controllers || []);
        
        // If no topic schema overrode it, use Flask defaults
        if (!schema || !schema.stimulation_config) {
          setSelectedModel(res.data.defaults.model);
          setSelectedController(res.data.defaults.controller);
          setDuration(res.data.defaults.duration_ms);
          setDt(res.data.defaults.dt_ms);
          setBaselineCurrent(res.data.defaults.baseline_current);
          setSetpoint(res.data.defaults.target_setpoint);
        }
      } catch (err) {
        console.error("Failed to connect to Flask neural engine", err);
        // Fallbacks
        setModels(['hodgkin_huxley', 'izhikevich', 'neural_population']);
        setControllers(['pid', 'lqr', 'mpc', 'adaptive_filter', 'reinforcement_learning']);
      }
    };
    fetchConfig();
  }, [schema]);

  // Run the neural stimulation
  const handleRun = async () => {
    setIsRunning(true);
    setError(null);
    try {
      const res = await axios.post('http://localhost:5000/api/stimulation/run', {
        model: selectedModel,
        controller: selectedController,
        duration_ms: duration,
        dt_ms: dt,
        baseline_current: baselineCurrent,
        target_setpoint: setpoint,
        concept: schema ? schema.title : 'General Sandbox'
      });

      if (res.data.status === 'success') {
        setResults(res.data);
      } else {
        setError(res.data.error || "Simulation failed.");
      }
    } catch (err) {
      setError(
        "Could not communicate with the neural stimulation server at http://localhost:5000. " +
        "Please ensure the Flask backend is active by running: 'python app.py' in the project workspace directory."
      );
      console.error(err);
    } finally {
      setIsRunning(false);
    }
  };

  // Draw the waveform on the Canvas
  useEffect(() => {
    if (!results || !results.trace || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    
    // Set display sizes
    const width = canvas.width = canvas.parentElement.clientWidth;
    const height = canvas.height = 250;

    const { t, V } = results.trace;
    if (!t || t.length === 0) return;

    // Clear with dark grid background
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, width, height);

    // Draw Grid Lines
    ctx.strokeStyle = 'rgba(51, 65, 85, 0.5)';
    ctx.lineWidth = 1;
    const gridCols = 10;
    const gridRows = 6;
    for (let i = 1; i < gridCols; i++) {
      const x = (width / gridCols) * i;
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
      ctx.stroke();
    }
    for (let i = 1; i < gridRows; i++) {
      const y = (height / gridRows) * i;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
      ctx.stroke();
    }

    // Math scales
    const tMin = t[0];
    const tMax = t[t.length - 1];
    const vMin = Math.min(...V) - 5;
    const vMax = Math.max(...V) + 5;
    const vRange = vMax - vMin || 1;

    const getX = (timeVal) => ((timeVal - tMin) / (tMax - tMin)) * (width - 40) + 20;
    const getY = (vVal) => height - (((vVal - vMin) / vRange) * (height - 40) + 20);

    // Draw trace line with cyan/neon gradient glow
    ctx.beginPath();
    ctx.strokeStyle = '#06b6d4';
    ctx.shadowBlur = 8;
    ctx.shadowColor = '#06b6d4';
    ctx.lineWidth = 2.5;

    for (let i = 0; i < t.length; i++) {
      const x = getX(t[i]);
      const y = getY(V[i]);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Reset shadow
    ctx.shadowBlur = 0;

    // Draw labels
    ctx.fillStyle = '#94a3b8';
    ctx.font = '10px monospace';
    ctx.fillText(`${tMin.toFixed(0)} ms`, 10, height - 8);
    ctx.fillText(`${tMax.toFixed(0)} ms`, width - 55, height - 8);
    ctx.fillText(`${vMax.toFixed(1)} mV`, 8, 15);
    ctx.fillText(`${vMin.toFixed(1)} mV`, 8, height - 20);

  }, [results]);

  const formatName = (str) => {
    return str.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  };

  return (
    <div style={{
      width: '800px',
      background: 'rgba(15, 23, 42, 0.75)',
      backdropFilter: 'blur(20px)',
      borderRadius: '24px',
      border: '1px solid rgba(255, 255, 255, 0.08)',
      padding: '2rem',
      color: '#fff',
      boxShadow: '0 20px 40px rgba(0,0,0,0.5)',
      display: 'flex',
      flexDirection: 'column',
      gap: '20px'
    }}>
      <div style={{ borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '15px' }}>
        <h2 style={{ margin: 0, fontSize: '1.5rem', display: 'flex', alignItems: 'center', gap: '10px', color: '#38bdf8' }}>
          <span>⚡</span> Closed-Loop Neural Stimulation Console
        </h2>
        <p style={{ margin: '5px 0 0 0', color: '#94a3b8', fontSize: '0.9rem' }}>
          Explore spiking neuron dynamics, population field models, and adaptive closed-loop control algorithms in real-time.
        </p>
      </div>

      {/* AI Concept-Stimulation Connection Explanation */}
      {schema && schema.stimulation_config && schema.stimulation_config.explanation && (
        <div style={{
          background: 'rgba(56, 189, 248, 0.05)',
          border: '1px dashed rgba(56, 189, 248, 0.25)',
          borderRadius: '16px',
          padding: '15px 20px',
          display: 'flex',
          flexDirection: 'column',
          gap: '6px',
          fontSize: '0.9rem',
          lineHeight: '1.5',
          color: '#e2e8f0'
        }}>
          <div style={{ fontWeight: 'bold', color: '#38bdf8', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            <span>🧠</span> Dynamic Topic Mapping: {schema.title}
          </div>
          <div>
            {schema.stimulation_config.explanation}
          </div>
        </div>
      )}

      {/* Control Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
        {/* Model and Controller Parameters */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: 600 }}>Neural Model</label>
            <select 
              value={selectedModel} 
              onChange={(e) => setSelectedModel(e.target.value)}
              style={{
                background: '#1e293b',
                color: '#fff',
                border: '1px solid #334155',
                borderRadius: '10px',
                padding: '8px 12px',
                outline: 'none',
                cursor: 'pointer'
              }}
            >
              {models.map(m => <option key={m} value={m}>{formatName(m)}</option>)}
            </select>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <label style={{ fontSize: '0.85rem', color: '#94a3b8', fontWeight: 600 }}>Feedback Controller</label>
            <select 
              value={selectedController} 
              onChange={(e) => setSelectedController(e.target.value)}
              style={{
                background: '#1e293b',
                color: '#fff',
                border: '1px solid #334155',
                borderRadius: '10px',
                padding: '8px 12px',
                outline: 'none',
                cursor: 'pointer'
              }}
            >
              {controllers.map(c => <option key={c} value={c}>{formatName(c)}</option>)}
            </select>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Target Setpoint</span>
              <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>{setpoint.toFixed(2)}</span>
            </div>
            <input 
              type="range" min="0.1" max="2.0" step="0.05" 
              value={setpoint} onChange={(e) => setSetpoint(parseFloat(e.target.value))}
              style={{ accentColor: '#38bdf8' }}
            />
          </div>
        </div>

        {/* Sim Parameters */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Baseline Current (µA/cm²)</span>
              <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>{baselineCurrent.toFixed(1)}</span>
            </div>
            <input 
              type="range" min="0" max="50" step="0.5" 
              value={baselineCurrent} onChange={(e) => setBaselineCurrent(parseFloat(e.target.value))}
              style={{ accentColor: '#38bdf8' }}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Duration (ms)</span>
              <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>{duration} ms</span>
            </div>
            <input 
              type="range" min="100" max="2000" step="50" 
              value={duration} onChange={(e) => setDuration(parseInt(e.target.value))}
              style={{ accentColor: '#38bdf8' }}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>Time Step (dt)</span>
              <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>{dt.toFixed(3)} ms</span>
            </div>
            <input 
              type="range" min="0.01" max="0.2" step="0.01" 
              value={dt} onChange={(e) => setDt(parseFloat(e.target.value))}
              style={{ accentColor: '#38bdf8' }}
            />
          </div>
        </div>
      </div>

      {/* Action Button */}
      <button
        onClick={handleRun}
        disabled={isRunning}
        style={{
          background: isRunning ? 'rgba(56, 189, 248, 0.2)' : 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
          color: '#fff',
          fontWeight: 'bold',
          padding: '12px',
          border: 'none',
          borderRadius: '12px',
          cursor: isRunning ? 'not-allowed' : 'pointer',
          boxShadow: isRunning ? 'none' : '0 4px 15px rgba(2, 132, 199, 0.4)',
          transition: 'all 0.2s',
          fontSize: '1rem',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '10px'
        }}
      >
        {isRunning ? (
          <>
            <span style={{ display: 'inline-block', width: '16px', height: '16px', border: '2px solid #fff', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></span>
            Calculating Neural Trajectory...
          </>
        ) : (
          '▶ Run Closed-Loop Simulation'
        )}
      </button>

      {error && (
        <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', padding: '12px 16px', borderRadius: '12px', color: '#f87171', fontSize: '0.9rem' }}>
          ⚠️ {error}
        </div>
      )}

      {/* Results Workspace */}
      {results && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', animation: 'fadeIn 0.3s ease-out' }}>
          
          {/* Waveform Wrapper */}
          <div style={{ background: '#0f172a', borderRadius: '16px', border: '1px solid #1e293b', overflow: 'hidden', padding: '10px' }}>
            <canvas ref={canvasRef} style={{ display: 'block', width: '100%' }} />
          </div>

          {/* Quick Metrics */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '15px' }}>
            <div style={{ background: 'rgba(30,41,59,0.5)', padding: '12px', borderRadius: '12px', textAlign: 'center', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#38bdf8' }}>{results.spike_count}</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>Spikes Detected</div>
            </div>
            <div style={{ background: 'rgba(30,41,59,0.5)', padding: '12px', borderRadius: '12px', textAlign: 'center', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: '#38bdf8' }}>{results.duration_ms.toFixed(1)} ms</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>Simulation Time</div>
            </div>
            <div style={{ background: 'rgba(30,41,59,0.5)', padding: '12px', borderRadius: '12px', textAlign: 'center', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontSize: '1.3rem', fontWeight: 'bold', color: results.safety.failures > 0 ? '#ef4444' : '#10b981' }}>
                {results.safety.failures > 0 ? '⚠ Hazard' : '✓ Active'}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>Watchdog Status</div>
            </div>
            <div style={{ background: 'rgba(30,41,59,0.5)', padding: '12px', borderRadius: '12px', textAlign: 'center', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#a78bfa', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {formatName(results.model)}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '4px' }}>Active Model</div>
            </div>
          </div>

          {/* Biomarkers Badges */}
          <div>
            <div style={{ fontSize: '0.8rem', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '8px', fontWeight: 600 }}>
              Decoded Biomarkers
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {Object.entries(results.final_biomarkers).map(([key, val]) => (
                <span 
                  key={key} 
                  style={{
                    background: 'rgba(56, 189, 248, 0.08)',
                    border: '1px solid rgba(56, 189, 248, 0.15)',
                    color: '#38bdf8',
                    padding: '4px 10px',
                    borderRadius: '8px',
                    fontSize: '0.8rem',
                    fontWeight: 500
                  }}
                >
                  {formatName(key)}: <strong style={{ color: '#fff' }}>{val.toFixed(3)}</strong>
                </span>
              ))}
            </div>
          </div>

        </div>
      )}
      
      <style>{`
        @keyframes fadeIn {
          from { opacity: 0; transform: translateY(10px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
};

export default StimulationEngine;
