import React, { useState, useEffect } from 'react';
import axios from 'axios';

const DEFAULT_LEADERBOARD = [
  { id: 101, name: 'Maya Rao', total_points: 1420, wins: 14, losses: 2 },
  { id: 102, name: 'Liam Chen', total_points: 1180, wins: 11, losses: 3 },
  { id: 103, name: 'Priya Sharma', total_points: 950, wins: 9, losses: 4 },
  { id: 104, name: 'Carlos Gomez', total_points: 820, wins: 7, losses: 5 },
  { id: 105, name: 'Amina Al-Mansoor', total_points: 740, wins: 6, losses: 3 }
];

const Leaderboard = () => {
  const [players, setPlayers] = useState(DEFAULT_LEADERBOARD);

  useEffect(() => {
    axios.get('/api/challenge/arena/leaderboard')
      .then(res => {
        if (Array.isArray(res.data) && res.data.length > 0) {
          setPlayers(res.data);
        }
      })
      .catch(err => {
        console.warn('Using default leaderboard data:', err);
      });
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
