import React, { useState, useEffect } from 'react';
import axios from 'axios';

const AdminPage = () => {
  const [stats, setStats] = useState(null);
  const [memory, setMemory] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const [statsRes, memRes] = await Promise.allSettled([
        axios.get('http://localhost:8001/api/admin/stats'),
        axios.get('http://localhost:8001/api/health/memory')
      ]);
      if (statsRes.status === 'fulfilled') setStats(statsRes.value.data);
      if (memRes.status === 'fulfilled') setMemory(memRes.value.data);
    } catch (e) {
      console.error("Admin fetch failed", e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, []);

  if (loading) return <div style={{ padding: '3rem', color: '#666' }}>Loading Admin Console...</div>;

  return (
    <div style={{ padding: '3rem', maxWidth: '1200px', margin: '0 auto' }}>
      <h1 style={{ fontSize: '2.5rem', marginBottom: '2rem' }}>Admin Console</h1>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '2rem', marginBottom: '3rem' }}>
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h4 style={{ color: '#666', fontSize: '0.75rem', marginBottom: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Total Students</h4>
          <span style={{ fontSize: '2.5rem', fontWeight: 700 }}>{stats?.total_students || 0}</span>
        </div>
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h4 style={{ color: '#666', fontSize: '0.75rem', marginBottom: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Books Ingested</h4>
          <span style={{ fontSize: '2.5rem', fontWeight: 700 }}>{stats?.total_books || 0}</span>
        </div>
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h4 style={{ color: '#666', fontSize: '0.75rem', marginBottom: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.5px' }}>Active Sessions</h4>
          <span style={{ fontSize: '2.5rem', fontWeight: 700 }}>{stats?.total_sessions || 0}</span>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '3rem' }}>
        {/* System Health */}
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3 style={{ marginBottom: '1.5rem' }}>System Health</h3>
          {memory ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ color: 'var(--text-secondary)' }}>Gemma 3 Status</span>
                <span style={{ color: memory.model_loaded ? 'var(--success)' : 'var(--accent-neon)', fontWeight: 600 }}>
                  {memory.model_loaded ? "LOADED" : "MOCK MODE"}
                </span>
              </div>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Memory</span>
                  <span>{memory.memory?.percent || 0}%</span>
                </div>
                <div style={{ height: '8px', background: '#222', borderRadius: '4px', overflow: 'hidden' }}>
                  <div style={{ 
                    width: `${memory.memory?.percent || 0}%`, 
                    height: '100%', 
                    background: (memory.memory?.pressure === 'high') ? 'var(--error)' : 'var(--success)',
                    borderRadius: '4px'
                  }}></div>
                </div>
              </div>
            </div>
          ) : (
            <p style={{ color: '#555' }}>Unable to fetch system health data</p>
          )}
        </div>

        {/* Quick Info */}
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3 style={{ marginBottom: '1.5rem' }}>About</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', color: 'var(--text-secondary)', fontSize: '0.95rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Engine</span><span style={{ color: '#fff' }}>Learner Narrative v1.0</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Model</span><span style={{ color: '#fff' }}>Gemma 3 1B IT</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Pipeline</span><span style={{ color: '#fff' }}>Smart Graph (5-Signal)</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>Target</span><span style={{ color: '#fff' }}>Raspberry Pi 5</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AdminPage;
