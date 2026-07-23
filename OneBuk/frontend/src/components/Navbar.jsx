import React from 'react';
import { Link, useNavigate } from 'react-router-dom';

const Navbar = () => {
  const navigate = useNavigate();
  const studentName = localStorage.getItem('student_name') || 'Guest Learner';

  return (
    <nav className="navbar">
      <Link to="/" className="nav-logo">OneBuk OS</Link>
      
      <div style={{ display: 'flex', gap: '2rem', alignItems: 'center' }}>
        <Link to="/" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500 }}>Dashboard</Link>
        <Link to="/graph" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500 }}>Brain Map</Link>
        <Link to="/path" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500 }}>Path</Link>
        <Link to="/ingest" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500 }}>Ingest Book</Link>
        <Link to="/admin" style={{ color: 'var(--text-secondary)', textDecoration: 'none', fontWeight: 500 }}>Admin</Link>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.8rem', marginLeft: '1rem', padding: '0.4rem 1rem', background: 'rgba(255,255,255,0.05)', borderRadius: '20px', border: '1px solid var(--glass-border)' }}>
          <div style={{ width: '8px', height: '8px', background: 'var(--accent-neon)', borderRadius: '50%', boxShadow: '0 0 10px var(--accent-neon)' }}></div>
          <span style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.9rem' }}>{studentName}</span>
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
