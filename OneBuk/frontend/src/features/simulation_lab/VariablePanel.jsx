import React from 'react';

const VariablePanel = ({ variables, state, onChange }) => {
  if (!variables || variables.length === 0) return null;

  return (
    <div style={{
      position: 'absolute',
      right: '20px',
      top: '20px',
      width: '300px',
      background: 'rgba(255, 255, 255, 0.1)',
      backdropFilter: 'blur(20px)',
      WebkitBackdropFilter: 'blur(20px)',
      borderRadius: '24px',
      padding: '20px',
      border: '1px solid rgba(255, 255, 255, 0.2)',
      boxShadow: '0 20px 40px rgba(0,0,0,0.3)',
      zIndex: 10,
      color: '#fff'
    }}>
      <h3 style={{ margin: '0 0 15px 0', fontSize: '1.1rem', fontWeight: 600 }}>Simulation Controls</h3>
      
      <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
        {variables.map(v => (
          <div key={v.id}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
              <label style={{ fontSize: '0.85rem', color: '#ccc' }}>{v.label}</label>
              <span style={{ fontSize: '0.85rem', fontWeight: 'bold' }}>{state[v.id] !== undefined ? state[v.id] : v.default}</span>
            </div>
            
            {v.type === 'slider' && (
              <input 
                type="range" 
                min={v.min} 
                max={v.max} 
                step={(v.max - v.min) / 100}
                value={state[v.id] !== undefined ? state[v.id] : v.default}
                onChange={(e) => onChange(v.id, parseFloat(e.target.value))}
                style={{ width: '100%', accentColor: 'var(--accent-neon)' }}
              />
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default VariablePanel;
