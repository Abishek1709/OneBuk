import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Leaderboard from './Leaderboard';

const ArenaPage = () => {
  const [conceptId, setConceptId] = useState('gravity'); // Hardcoded default for demo
  const navigate = useNavigate();

  const handleMatchmake = () => {
    navigate(`/arena/battle/${conceptId}`);
  };

  return (
    <div style={{
      display: 'flex',
      gap: '3rem',
      padding: '3rem',
      maxWidth: '1200px',
      margin: '0 auto',
      alignItems: 'flex-start'
    }}>
      {/* Left side: Matchmaking Lobby */}
      <div style={{ flex: 1 }}>
        <h1 style={{ fontSize: '3rem', marginBottom: '1rem', background: 'linear-gradient(90deg, #f83600, #f9d423)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
          Challenge Arena
        </h1>
        <p style={{ color: '#aaa', fontSize: '1.2rem', marginBottom: '3rem' }}>
          Test your mastery against the Ghosts of your peers.
        </p>

        <div className="glass-panel" style={{ padding: '2rem', borderRadius: '24px' }}>
          <h2 style={{ marginBottom: '1.5rem' }}>Find a Match</h2>
          
          <div style={{ marginBottom: '2rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: '#888' }}>Target Concept</label>
            <input 
              type="text" 
              value={conceptId}
              onChange={(e) => setConceptId(e.target.value)}
              style={{
                width: '100%',
                padding: '12px 16px',
                background: 'rgba(0,0,0,0.2)',
                border: '1px solid rgba(255,255,255,0.2)',
                borderRadius: '8px',
                color: '#fff',
                fontSize: '1.1rem'
              }}
            />
          </div>

          <button 
            onClick={handleMatchmake}
            className="btn-primary"
            style={{ 
              width: '100%', 
              padding: '1.2rem', 
              fontSize: '1.2rem', 
              background: 'linear-gradient(90deg, #f83600, #f9d423)',
              border: 'none',
              borderRadius: '12px',
              cursor: 'pointer',
              fontWeight: 'bold',
              color: '#000',
              textTransform: 'uppercase',
              letterSpacing: '1px'
            }}
          >
            ⚔️ Enter the Arena
          </button>
        </div>
      </div>

      {/* Right side: Global Leaderboard */}
      <div style={{ width: '400px' }}>
        <Leaderboard />
      </div>
    </div>
  );
};

export default ArenaPage;
