import React, { useState, useEffect } from 'react';
import axios from 'axios';

const Leaderboard = () => {
  const [players, setPlayers] = useState([]);

  useEffect(() => {
    axios.get('http://localhost:8001/api/challenge/arena/leaderboard')
      .then(res => setPlayers(res.data))
      .catch(err => console.error(err));
  }, []);

  return (
    <div style={{
      background: 'rgba(255, 255, 255, 0.05)',
      backdropFilter: 'blur(20px)',
      WebkitBackdropFilter: 'blur(20px)',
      borderRadius: '24px',
      padding: '2rem',
      border: '1px solid rgba(255,255,255,0.1)',
      width: '100%',
      maxWidth: '500px'
    }}>
      <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '10px' }}>
        <span style={{ fontSize: '1.5rem' }}>🏆</span> Global Rankings
      </h3>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
        {players.length === 0 ? (
          <div style={{ color: '#aaa', textAlign: 'center' }}>No players ranked yet.</div>
        ) : (
          players.map((p, idx) => (
            <div key={p.id} style={{
              display: 'flex',
              alignItems: 'center',
              background: 'rgba(0,0,0,0.2)',
              padding: '12px 16px',
              borderRadius: '12px',
              borderLeft: idx === 0 ? '4px solid gold' : idx === 1 ? '4px solid silver' : idx === 2 ? '4px solid #cd7f32' : 'none'
            }}>
              <span style={{ width: '30px', fontWeight: 'bold', color: '#888' }}>#{idx + 1}</span>
              <span style={{ flex: 1, fontWeight: 500 }}>{p.name}</span>
              <div style={{ textAlign: 'right' }}>
                <div style={{ color: 'var(--accent-neon)', fontWeight: 'bold' }}>{p.total_points} AP</div>
                <div style={{ fontSize: '0.75rem', color: '#666' }}>{p.wins}W - {p.losses}L</div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default Leaderboard;
