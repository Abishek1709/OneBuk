import React from 'react';

export default function MultimeterDisplay({ measurements = {}, nodeVoltages = {}, totalCurrent = 0, equivalentResistance = 0, selectedProbeNodes = { pos: '1', neg: '0' }, onProbeSelect }) {
  const vPos = nodeVoltages[selectedProbeNodes.pos] ?? 0;
  const vNeg = nodeVoltages[selectedProbeNodes.neg] ?? 0;
  const diffV = (vPos - vNeg).toFixed(3);
  const currentMa = (totalCurrent * 1000).toFixed(1);

  return (
    <div style={{
      background: 'linear-gradient(135deg, #1e293b 0%, #0f172a 100%)',
      border: '1px solid rgba(56, 189, 248, 0.3)',
      borderRadius: '16px',
      padding: '1.25rem',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)',
      color: '#f8fafc',
      fontFamily: 'monospace',
      width: '100%',
      maxWidth: '360px'
    }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem', borderBottom: '1px solid rgba(255,255,255,0.1)', paddingBottom: '0.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: '1.2rem' }}>📟</span>
          <span style={{ fontWeight: '700', fontSize: '0.9rem', letterSpacing: '0.05em', color: '#38bdf8' }}>
            DIGITAL MULTIMETER
          </span>
        </div>
        <span style={{ fontSize: '0.7rem', color: '#94a3b8', background: 'rgba(255,255,255,0.05)', padding: '2px 8px', borderRadius: '4px' }}>
          MNA PROBE
        </span>
      </div>

      {/* LCD Readout Display */}
      <div style={{
        background: '#04101e',
        border: '2px solid #0284c7',
        borderRadius: '8px',
        padding: '0.75rem 1rem',
        marginBottom: '1rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.5rem',
        boxShadow: 'inset 0 2px 8px rgba(0,0,0,0.8)'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
          <span style={{ fontSize: '0.75rem', color: '#7dd3fc' }}>ΔV (Node {selectedProbeNodes.pos} → {selectedProbeNodes.neg}):</span>
          <span style={{ fontSize: '1.4rem', fontWeight: '800', color: '#38bdf8', letterSpacing: '0.05em' }}>
            {diffV} <span style={{ fontSize: '0.9rem', color: '#93c5fd' }}>V</span>
          </span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderTop: '1px dashed rgba(255,255,255,0.1)', paddingTop: '0.4rem' }}>
          <span style={{ fontSize: '0.75rem', color: '#4ade80' }}>Total Branch Current:</span>
          <span style={{ fontSize: '1.4rem', fontWeight: '800', color: '#4ade80', letterSpacing: '0.05em' }}>
            {currentMa} <span style={{ fontSize: '0.9rem', color: '#86efac' }}>mA</span>
          </span>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderTop: '1px dashed rgba(255,255,255,0.1)', paddingTop: '0.4rem' }}>
          <span style={{ fontSize: '0.75rem', color: '#fbbf24' }}>Equivalent Req:</span>
          <span style={{ fontSize: '1.1rem', fontWeight: '700', color: '#fbbf24' }}>
            {equivalentResistance === Infinity ? '∞' : equivalentResistance.toFixed(1)} <span style={{ fontSize: '0.8rem', color: '#fde68a' }}>Ω</span>
          </span>
        </div>
      </div>

      {/* Probe Point Selectors */}
      <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginBottom: '0.5rem' }}>
        PROBE TERMINALS:
      </div>
      <div style={{ display: 'flex', gap: '0.75rem' }}>
        <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: '0.35rem', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.4)', borderRadius: '6px', padding: '4px 8px' }}>
          <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#ef4444' }} />
          <span style={{ color: '#fca5a5', fontWeight: '600' }}>V+ (Red):</span>
          <select
            value={selectedProbeNodes.pos}
            onChange={e => onProbeSelect?.({ ...selectedProbeNodes, pos: e.target.value })}
            style={{ background: 'transparent', color: '#fff', border: 'none', fontWeight: 'bold', cursor: 'pointer', outline: 'none' }}
          >
            {Object.keys(nodeVoltages).length > 0 ? (
              Object.keys(nodeVoltages).map(node => (
                <option key={`pos-${node}`} value={node} style={{ background: '#0f172a', color: '#fff' }}>
                  Node {node}
                </option>
              ))
            ) : (
              <>
                <option value="1" style={{ background: '#0f172a' }}>Node 1</option>
                <option value="2" style={{ background: '#0f172a' }}>Node 2</option>
                <option value="0" style={{ background: '#0f172a' }}>Node 0</option>
              </>
            )}
          </select>
        </div>

        <div style={{ flex: 1, display: 'flex', alignItems: 'center', gap: '0.35rem', background: 'rgba(148, 163, 184, 0.1)', border: '1px solid rgba(148, 163, 184, 0.4)', borderRadius: '6px', padding: '4px 8px' }}>
          <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#000', border: '1px solid #94a3b8' }} />
          <span style={{ color: '#cbd5e1', fontWeight: '600' }}>COM (Blk):</span>
          <select
            value={selectedProbeNodes.neg}
            onChange={e => onProbeSelect?.({ ...selectedProbeNodes, neg: e.target.value })}
            style={{ background: 'transparent', color: '#fff', border: 'none', fontWeight: 'bold', cursor: 'pointer', outline: 'none' }}
          >
            {Object.keys(nodeVoltages).length > 0 ? (
              Object.keys(nodeVoltages).map(node => (
                <option key={`neg-${node}`} value={node} style={{ background: '#0f172a', color: '#fff' }}>
                  Node {node}
                </option>
              ))
            ) : (
              <>
                <option value="0" style={{ background: '#0f172a' }}>Node 0</option>
                <option value="1" style={{ background: '#0f172a' }}>Node 1</option>
                <option value="2" style={{ background: '#0f172a' }}>Node 2</option>
              </>
            )}
          </select>
        </div>
      </div>
    </div>
  );
}
