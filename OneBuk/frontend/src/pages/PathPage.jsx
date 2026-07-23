import React, { useState, useEffect } from 'react';
import axios from 'axios';

const PathPage = () => {
  const [milestones, setMilestones] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchPath = async () => {
      try {
        const res = await axios.get('http://localhost:8001/api/evolution');
        setMilestones(res.data);
        if (res.data.length > 0) setSelected(res.data[res.data.length - 1]);
      } catch (err) {
        console.error("Failed to load path:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchPath();
  }, []);

  if (loading) return <div className="loading-screen">Scanning Evolution Log...</div>;

  return (
    <div className="path-container" style={{ 
      minHeight: '100vh', 
      background: 'var(--bg-deep)', 
      padding: '4rem 2rem',
      display: 'grid',
      gridTemplateColumns: '1fr 1fr',
      gap: '4rem'
    }}>
      {/* Left: The Roadmap (The Path) */}
      <div style={{ position: 'relative', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        <h1 style={{ 
          fontSize: '3.5rem', 
          fontWeight: 800, 
          letterSpacing: '-2px', 
          marginBottom: '4rem',
          textAlign: 'center'
        }}>
          PROJECT <span style={{ color: 'var(--accent-neon)' }}>PATH</span>
        </h1>

        <div style={{ position: 'relative', width: '4px', background: 'rgba(255,255,255,0.1)', flex: 1, minHeight: '600px' }}>
          {/* Glowing Line Overlay */}
          <div style={{ 
            position: 'absolute', 
            top: 0, bottom: 0, left: 0, right: 0,
            background: 'linear-gradient(to bottom, transparent, var(--accent-neon), transparent)',
            boxShadow: '0 0 20px var(--accent-neon)',
            width: '100%'
          }}></div>

          {milestones.map((m, i) => {
            const isActive = selected?.title === m.title;
            return (
              <div 
                key={i}
                onClick={() => setSelected(m)}
                style={{
                  position: 'absolute',
                  left: '50%',
                  top: `${(i / milestones.length) * 100}%`,
                  transform: 'translate(-50%, -50%)',
                  cursor: 'pointer',
                  zIndex: 10,
                  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)'
                }}
              >
                {/* Node Point */}
                <div style={{
                  width: isActive ? '24px' : '12px',
                  height: isActive ? '24px' : '12px',
                  borderRadius: '50%',
                  background: isActive ? 'var(--accent-neon)' : '#333',
                  border: `4px solid ${isActive ? '#fff' : 'rgba(255,255,255,0.1)'}`,
                  boxShadow: isActive ? '0 0 30px var(--accent-neon)' : 'none',
                  transition: 'all 0.3s'
                }}></div>

                {/* Label */}
                <div style={{
                  position: 'absolute',
                  left: i % 2 === 0 ? '40px' : 'auto',
                  right: i % 2 === 0 ? 'auto' : '40px',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  whiteSpace: 'nowrap',
                  color: isActive ? '#fff' : '#555',
                  fontSize: '0.8rem',
                  fontWeight: 700,
                  textTransform: 'uppercase',
                  letterSpacing: '1px'
                }}>
                  {m.date}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Right: Milestone Detail View */}
      <div style={{ position: 'sticky', top: '6rem', height: 'fit-content' }}>
        {selected ? (
          <div className="glass-panel" style={{ padding: '3.5rem', borderLeft: '4px solid var(--accent-neon)', animation: 'slideIn 0.5s ease-out' }}>
            <span style={{ color: 'var(--accent-neon)', fontSize: '0.9rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '2px' }}>
              {selected.wave} • {selected.date}
            </span>
            <h2 style={{ fontSize: '2.8rem', fontWeight: 800, margin: '1rem 0 2rem 0', lineHeight: 1.1 }}>{selected.title}</h2>
            
            <div style={{ marginBottom: '2.5rem' }}>
              <h4 style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', marginBottom: '0.5rem', letterSpacing: '1px' }}>What</h4>
              <p style={{ color: 'var(--text-primary)', lineHeight: 1.6, fontSize: '1.1rem' }}>{selected.what}</p>
            </div>

            <div style={{ marginBottom: '2.5rem' }}>
              <h4 style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', marginBottom: '1rem', letterSpacing: '1px' }}>Architectural Changes</h4>
              <div style={{ background: 'rgba(255,255,255,0.03)', padding: '1.5rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.05)' }}>
                <ul style={{ margin: 0, paddingLeft: '1.2rem', color: '#aaa', lineHeight: 1.7 }}>
                   {selected.changes.split('\n').map((line, k) => (
                     <li key={k}>{line.replace(/-\s*/, '')}</li>
                   ))}
                </ul>
              </div>
            </div>

            <div>
              <h4 style={{ fontSize: '0.7rem', color: '#666', textTransform: 'uppercase', marginBottom: '0.5rem', letterSpacing: '1px' }}>Reasoning</h4>
              <p style={{ fontStyle: 'italic', color: 'var(--accent-neon)', opacity: 0.8 }}>{selected.reasoning}</p>
            </div>
          </div>
        ) : (
          <div style={{ height: '400px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#333' }}>
            Select a point on the Path to view architecture logs
          </div>
        )}
      </div>

      <style>{`
        @keyframes slideIn {
          from { opacity: 0; transform: translateX(30px); }
          to { opacity: 1; transform: translateX(0); }
        }
      `}</style>
    </div>
  );
};

export default PathPage;
