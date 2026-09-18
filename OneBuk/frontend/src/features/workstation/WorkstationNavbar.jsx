import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Compass, BookOpen, Cpu, Activity, User, Wifi, WifiOff, Settings } from 'lucide-react';
import axios from 'axios';
import VoltMascot from '../../components/VoltMascot';

export default function WorkstationNavbar() {
  const location = useLocation();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';
  const [profiles, setProfiles] = useState([]);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  const fetchProfiles = async () => {
    try {
      const res = await axios.get('/api/auth/profiles');
      if (res.data?.profiles) {
        setProfiles(res.data.profiles);
      }
    } catch (e) {
      console.warn('Profiles fetch error:', e);
    }
  };

  const handleSwitchProfile = async (p) => {
    try {
      const res = await axios.post('/api/auth/select-profile', { student_id: p.student_id });
      localStorage.setItem('token', res.data.token);
      localStorage.setItem('student_name', res.data.name);
      localStorage.setItem('student_id', res.data.student_id);
      if (res.data.session_id) localStorage.setItem('session_id', res.data.session_id);
      setShowProfileModal(false);
      window.location.reload();
    } catch (e) {
      console.error('Profile select failed:', e);
    }
  };

  const navItems = [
    { label: 'Home', path: '/', icon: Compass, match: (p) => p === '/' },
    { label: 'Learn', path: '/learn/EC_05', icon: BookOpen, match: (p) => p.startsWith('/learn') },
    { label: 'Lab', path: '/simulate/EC_05', icon: Cpu, match: (p) => p.startsWith('/simulate') || p.startsWith('/lab') },
    { label: 'Progress', path: '/graph', icon: Activity, match: (p) => p.startsWith('/graph') || p.startsWith('/progress') }
  ];

  return (
    <>
      {/* Top Header Bar */}
      <header style={{
        height: '60px',
        background: 'rgba(9, 13, 22, 0.92)',
        backdropFilter: 'blur(16px)',
        borderBottom: '1px solid var(--ob-border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.5rem',
        position: 'sticky',
        top: 0,
        zIndex: 100
      }}>
        {/* Brand with Volt Mascot */}
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: '10px', textDecoration: 'none' }}>
          <VoltMascot size="sm" state="idle" style={{ transform: 'scale(0.85)' }} />
          <div style={{ display: 'flex', alignItems: 'baseline', gap: '6px' }}>
            <span style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--ob-text-primary)', letterSpacing: '-0.3px' }}>
              OneBuk
            </span>
            <span style={{
              fontSize: '0.68rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.8px',
              color: '#38bdf8',
              background: 'rgba(56, 189, 248, 0.12)',
              padding: '2px 6px',
              borderRadius: '6px'
            }}>
              Workstation
            </span>
          </div>
        </Link>

        {/* Center Desktop Navigation Tabs */}
        <nav style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          background: 'rgba(255,255,255,0.03)',
          padding: '4px 6px',
          borderRadius: 'var(--ob-radius-full)',
          border: '1px solid var(--ob-border-subtle)'
        }}>
          {navItems.map(item => {
            const active = item.match(location.pathname);
            const Icon = item.icon;
            return (
              <Link
                key={item.label}
                to={item.path}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '6px 14px',
                  borderRadius: 'var(--ob-radius-full)',
                  fontSize: '0.85rem',
                  fontWeight: active ? 700 : 500,
                  color: active ? '#ffffff' : 'var(--ob-text-secondary)',
                  background: active ? 'rgba(56, 189, 248, 0.18)' : 'transparent',
                  border: active ? '1px solid rgba(56, 189, 248, 0.35)' : '1px solid transparent',
                  textDecoration: 'none',
                  transition: 'all 0.2s ease'
                }}
              >
                <Icon size={16} color={active ? 'var(--ob-accent-primary)' : 'var(--ob-text-secondary)'} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Right Status & Profile Pill */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {/* Offline / Online Status Badge */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '4px 10px',
            borderRadius: 'var(--ob-radius-full)',
            background: 'rgba(16, 185, 129, 0.08)',
            border: '1px solid rgba(16, 185, 129, 0.2)',
            fontSize: '0.75rem',
            fontWeight: 600,
            color: '#34d399'
          }}>
            <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: '#10b981' }} />
            <span>Offline Ready</span>
          </div>

          {/* Profile Switcher Trigger */}
          <button
            onClick={() => {
              fetchProfiles();
              setShowProfileModal(true);
            }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '5px 12px',
              background: 'rgba(255,255,255,0.05)',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: 'var(--ob-radius-full)',
              color: 'var(--ob-text-primary)',
              cursor: 'pointer',
              fontSize: '0.85rem',
              fontWeight: 600,
              transition: 'all 0.2s ease'
            }}
          >
            <div style={{
              width: '24px',
              height: '24px',
              borderRadius: '50%',
              background: 'linear-gradient(135deg, #38bdf8, #818cf8)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '0.75rem',
              fontWeight: 800,
              color: '#000'
            }}>
              {studentName[0] || 'E'}
            </div>
            <span>{studentName}</span>
          </button>
        </div>
      </header>

      {/* Profile Switcher Modal */}
      {showProfileModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(5, 8, 15, 0.85)',
          backdropFilter: 'blur(12px)',
          zIndex: 200,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '1rem'
        }}>
          <div className="ob-card" style={{ maxWidth: '440px', width: '100%', padding: '2rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem' }}>
              <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--ob-text-primary)', margin: 0 }}>
                Switch Learner Profile
              </h3>
              <button
                onClick={() => setShowProfileModal(false)}
                style={{ background: 'none', border: 'none', color: 'var(--ob-text-muted)', fontSize: '1.2rem', cursor: 'pointer' }}
              >
                ✕
              </button>
            </div>
            <p style={{ fontSize: '0.85rem', color: 'var(--ob-text-secondary)', marginBottom: '1.5rem', lineHeight: 1.4 }}>
              OneBuk maintains isolated cognitive histories and longitudinal memory traces for each learner.
            </p>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '1.5rem' }}>
              {profiles.map(p => {
                const isCurrent = String(p.student_id) === String(studentId);
                const mastery = Math.round((p.overall_mastery || 0.5) * 100);
                return (
                  <div
                    key={p.student_id}
                    onClick={() => handleSwitchProfile(p)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      padding: '10px 14px',
                      borderRadius: 'var(--ob-radius-md)',
                      background: isCurrent ? 'rgba(56, 189, 248, 0.12)' : 'rgba(255,255,255,0.03)',
                      border: isCurrent ? '1px solid rgba(56, 189, 248, 0.3)' : '1px solid var(--ob-border-subtle)',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <span style={{ fontSize: '1.4rem' }}>{p.avatar || '🎓'}</span>
                      <div>
                        <div style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>{p.name}</div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--ob-text-muted)' }}>{p.grade || 'Grade 10'} Physics</div>
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span style={{ fontSize: '0.85rem', fontWeight: 800, color: '#38bdf8' }}>{mastery}%</span>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ob-text-muted)' }}>Mastery</div>
                    </div>
                  </div>
                );
              })}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '1rem', borderTop: '1px solid var(--ob-border-subtle)' }}>
              <Link to="/login" onClick={() => setShowProfileModal(false)} style={{ fontSize: '0.8rem', color: 'var(--ob-accent-primary)', textDecoration: 'none', fontWeight: 600 }}>
                Sign in with PIN →
              </Link>
              <Link to="/admin" onClick={() => setShowProfileModal(false)} style={{ fontSize: '0.8rem', color: 'var(--ob-text-muted)', textDecoration: 'none' }}>
                Admin & Diagnostic
              </Link>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
