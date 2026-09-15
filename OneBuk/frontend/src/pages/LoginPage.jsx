import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios';

const LoginPage = () => {
  const [profiles, setProfiles] = useState([]);
  const [name, setName] = useState('');
  const [pin, setPin] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [profilesLoading, setProfilesLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchProfiles = async () => {
      try {
        const res = await axios.get('/api/auth/profiles');
        if (res.data && Array.isArray(res.data.profiles)) {
          setProfiles(res.data.profiles);
        }
      } catch (err) {
        console.warn('Could not fetch profiles list:', err);
      } finally {
        setProfilesLoading(false);
      }
    };
    fetchProfiles();
  }, []);

  const handleSelectProfile = async (profile) => {
    setError('');
    setLoading(true);
    try {
      const res = await axios.post('/api/auth/select-profile', { student_id: profile.student_id });
      localStorage.setItem('token', res.data.token);
      localStorage.setItem('student_name', res.data.name);
      localStorage.setItem('student_id', res.data.student_id);
      if (res.data.session_id) {
        localStorage.setItem('session_id', res.data.session_id);
      }
      navigate('/graph');
    } catch (err) {
      setError(err.response?.data?.detail || 'Profile selection failed');
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await axios.post('/api/auth/login', { name, pin });
      localStorage.setItem('token', res.data.token);
      localStorage.setItem('student_name', res.data.name);
      localStorage.setItem('student_id', res.data.student_id);
      if (res.data.session_id) {
        localStorage.setItem('session_id', res.data.session_id);
      }
      navigate('/graph');
    } catch (err) {
      setError(err.response?.data?.detail || 'Connection failed. Is the backend running?');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 'calc(100vh - 64px)', padding: '2rem 1rem' }}>
      <div className="glass-panel" style={{ padding: '2.5rem', width: '100%', maxWidth: '480px' }}>
        <h1 style={{ marginBottom: '0.4rem', textAlign: 'center', fontSize: '1.8rem', fontWeight: 800 }}>Welcome to OneBuk</h1>
        <p style={{ textAlign: 'center', color: 'var(--text-secondary)', marginBottom: '1.8rem', fontSize: '0.9rem' }}>
          Select a student profile or sign in below
        </p>

        {error && (
          <div style={{ 
            color: 'var(--error)', 
            marginBottom: '1.5rem', 
            textAlign: 'center',
            padding: '0.75rem 1rem',
            background: 'rgba(255, 68, 68, 0.1)',
            borderRadius: '8px',
            border: '1px solid rgba(255, 68, 68, 0.2)',
            fontSize: '0.9rem'
          }}>{error}</div>
        )}

        {/* Profile Selection Carousel / Quick Picks */}
        {profiles.length > 0 && (
          <div style={{ marginBottom: '2rem' }}>
            <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--accent-neon)', textTransform: 'uppercase', letterSpacing: '0.8px', marginBottom: '0.8rem' }}>
              ⚡ Quick Profile Sign-In
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: profiles.length === 1 ? '1fr' : '1fr 1fr', gap: '10px' }}>
              {profiles.map((p) => {
                const masteryPct = Math.round((p.overall_mastery || 0) * 100);
                return (
                  <div 
                    key={p.student_id}
                    onClick={() => handleSelectProfile(p)}
                    style={{
                      background: 'rgba(255, 255, 255, 0.04)',
                      border: '1px solid rgba(255, 255, 255, 0.08)',
                      borderRadius: '12px',
                      padding: '12px',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                      textAlign: 'left'
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = 'var(--accent-neon)';
                      e.currentTarget.style.background = 'rgba(77, 158, 255, 0.08)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.08)';
                      e.currentTarget.style.background = 'rgba(255, 255, 255, 0.04)';
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <div style={{ width: '28px', height: '28px', borderRadius: '50%', background: 'linear-gradient(135deg, #4d9eff, #1fdb96)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.85rem', fontWeight: 700, color: '#fff' }}>
                        {p.name.charAt(0)}
                      </div>
                      <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#eef2ff', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {p.name}
                      </div>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.72rem', color: '#7c8fba' }}>
                      <span>{p.grade_level || 'Grade 10'}</span>
                      <span style={{ color: '#1fdb96', fontWeight: 600 }}>{masteryPct}% mastery</span>
                    </div>
                  </div>
                );
              })}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', margin: '1.5rem 0' }}>
              <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.08)' }} />
              <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>or manual sign in</span>
              <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.08)' }} />
            </div>
          </div>
        )}

        {/* Manual Login Form */}
        <form onSubmit={handleLogin}>
          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Student Name</label>
            <input 
              type="text" 
              value={name} 
              onChange={(e) => setName(e.target.value)}
              style={{ width: '100%', padding: '0.8rem 1rem', borderRadius: '10px', border: '1px solid var(--glass-border)', background: 'rgba(255,255,255,0.03)', color: '#fff', fontSize: '0.95rem', outline: 'none' }}
              placeholder="e.g., Elena Rostova"
              required
            />
          </div>
          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>PIN</label>
            <input 
              type="password" 
              value={pin} 
              onChange={(e) => setPin(e.target.value)}
              style={{ width: '100%', padding: '0.8rem 1rem', borderRadius: '10px', border: '1px solid var(--glass-border)', background: 'rgba(255,255,255,0.03)', color: '#fff', fontSize: '0.95rem', outline: 'none' }}
              placeholder="4-6 digit PIN"
              required
            />
          </div>
          <button type="submit" className="btn-primary" style={{ width: '100%', padding: '0.9rem', fontSize: '1rem' }} disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <p style={{ marginTop: '1.5rem', textAlign: 'center', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
          New student? <Link to="/register" style={{ color: 'var(--accent-neon)', textDecoration: 'none', fontWeight: 600 }}>Register profile</Link>
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
