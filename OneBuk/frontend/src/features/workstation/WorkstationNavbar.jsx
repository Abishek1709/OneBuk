import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Compass, BookOpen, Cpu, Activity, User, Wifi, WifiOff, Settings, Network, Sparkles, LayoutGrid, Sun, Moon, Layers } from 'lucide-react';
import axios from 'axios';
import VoltMascot from '../../components/VoltMascot';
import { useTopic } from '../../context/TopicContext';

export default function WorkstationNavbar() {
  const location = useLocation();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';
  const [profiles, setProfiles] = useState([]);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [showTopicModal, setShowTopicModal] = useState(false);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [theme, setTheme] = useState(() => localStorage.getItem('onebuk_theme') || 'dark');
  const [mascotMode, setMascotMode] = useState(() => localStorage.getItem('onebuk_mascot_mode') || 'contextual');

  const { primedTopic, activeConceptId, availableTopics, primeTopic } = useTopic();

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('onebuk_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
  };

  const cycleMascotMode = () => {
    const next = mascotMode === 'contextual' ? 'always' : mascotMode === 'always' ? 'minimal' : 'contextual';
    setMascotMode(next);
    localStorage.setItem('onebuk_mascot_mode', next);
    window.dispatchEvent(new CustomEvent('onebuk:mascot:mode', { detail: next }));
  };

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
    { label: 'OS Apps', path: '/apps', icon: LayoutGrid, match: (p) => p.startsWith('/apps') || p.startsWith('/os') || p.startsWith('/app/') },
    { label: 'Learn', path: `/learn/${activeConceptId || 'EC_05'}`, icon: BookOpen, match: (p) => p.startsWith('/learn') },
    { label: 'Lab', path: `/simulate/${activeConceptId || 'EC_05'}`, icon: Cpu, match: (p) => p.startsWith('/simulate') || p.startsWith('/lab') },
    { label: 'Brain Map', path: `/brainmap?topic=${encodeURIComponent(primedTopic || 'Electric Circuits')}`, icon: Network, match: (p) => p.startsWith('/brain') },
    { label: 'Progress', path: '/progress', icon: Activity, match: (p) => p.startsWith('/graph') || p.startsWith('/progress') },
    { label: '3D Pet', path: '/pet', icon: Sparkles, match: (p) => p.startsWith('/pet') || p.startsWith('/companion') },
    { label: 'Village OS', path: '/village', icon: Layers, match: (p) => p.startsWith('/village') }
  ];

  return (
    <>
      {/* Top Header Bar */}
      <header style={{
        height: '60px',
        background: 'var(--ob-bg-surface-elevated)',
        backdropFilter: 'blur(16px)',
        borderBottom: '1px solid var(--ob-border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.5rem',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        transition: 'background 0.25s ease'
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
              color: 'var(--ob-accent-primary)',
              background: 'rgba(76, 125, 255, 0.12)',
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
                  color: active ? 'var(--ob-accent-primary)' : 'var(--ob-text-secondary)',
                  background: active ? 'rgba(76, 125, 255, 0.15)' : 'transparent',
                  border: active ? '1px solid rgba(76, 125, 255, 0.35)' : '1px solid transparent',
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

        {/* Right Status & Controls Pill */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {/* Universal Primed Topic Selector */}
          <div style={{ position: 'relative' }}>
            <button
              onClick={() => setShowTopicModal(!showTopicModal)}
              title="Active Primed Learning Domain - Click to switch entire OS"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '5px 12px',
                background: 'linear-gradient(135deg, rgba(76, 125, 255, 0.22), rgba(31, 219, 150, 0.16))',
                border: '1px solid rgba(76, 125, 255, 0.45)',
                borderRadius: 'var(--ob-radius-full)',
                color: '#ffffff',
                cursor: 'pointer',
                fontSize: '0.76rem',
                fontWeight: 700,
                boxShadow: '0 0 14px rgba(76, 125, 255, 0.25)',
                transition: 'all 0.2s ease'
              }}
            >
              <span style={{ fontSize: '0.85rem' }}>⚡</span>
              <span>{primedTopic || 'Electric Circuits'}</span>
              <span style={{ fontSize: '0.62rem', opacity: 0.7 }}>▼</span>
            </button>

            {showTopicModal && (
              <div style={{
                position: 'absolute',
                top: 'calc(100% + 8px)',
                right: 0,
                width: '260px',
                background: 'var(--ob-bg-surface-elevated, #131A28)',
                border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.12))',
                borderRadius: '12px',
                padding: '8px',
                boxShadow: '0 12px 32px rgba(0,0,0,0.65)',
                zIndex: 250,
                backdropFilter: 'blur(16px)'
              }}>
                <div style={{
                  padding: '6px 8px 8px',
                  fontSize: '0.68rem',
                  fontWeight: 800,
                  textTransform: 'uppercase',
                  color: 'var(--ob-text-muted, #8B96AB)',
                  letterSpacing: '0.5px'
                }}>
                  Prime Learning Domain
                </div>
                {availableTopics.map(t => {
                  const isSelected = t.id.toLowerCase() === (primedTopic || '').toLowerCase();
                  return (
                    <div
                      key={t.id}
                      onClick={() => {
                        primeTopic(t.id);
                        setShowTopicModal(false);
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: '8px 10px',
                        borderRadius: '8px',
                        cursor: 'pointer',
                        background: isSelected ? 'rgba(76, 125, 255, 0.18)' : 'transparent',
                        color: isSelected ? '#ffffff' : 'var(--ob-text-secondary, #8B96AB)',
                        fontSize: '0.78rem',
                        fontWeight: isSelected ? 700 : 500,
                        transition: 'background 0.15s'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span>{t.icon || '📚'}</span>
                        <span>{t.label?.replace(/^[^\s]+\s/, '') || t.id}</span>
                      </div>
                      {isSelected && <span style={{ color: '#1fdb96', fontSize: '0.8rem', fontWeight: 800 }}>✓</span>}
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Mascot Mode Switcher */}
          <button
            onClick={cycleMascotMode}
            title={`Mascot Mode: ${mascotMode === 'contextual' ? 'Contextual (Active in Learn & Lab)' : mascotMode === 'always' ? 'Always Active' : 'Minimalist (Mascot-Free)'}`}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              padding: '5px 10px',
              background: 'rgba(255,255,255,0.04)',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: 'var(--ob-radius-full)',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              fontSize: '0.75rem',
              fontWeight: 600,
              transition: 'all 0.2s ease'
            }}
          >
            <span>{mascotMode === 'contextual' ? '🐲 Contextual' : mascotMode === 'always' ? '🐲 Always' : '🍃 Minimal'}</span>
          </button>

          {/* Dark / Light Theme Toggle */}
          <button
            onClick={toggleTheme}
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
            style={{
              background: 'rgba(255,255,255,0.04)',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: 'var(--ob-radius-full)',
              color: 'var(--ob-text-primary)',
              cursor: 'pointer',
              width: '32px',
              height: '32px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'all 0.2s ease'
            }}
          >
            {theme === 'dark' ? <Sun size={15} color="#FFB020" /> : <Moon size={15} color="#4C7DFF" />}
          </button>

          {/* Offline / Online Status Badge */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '4px 10px',
            borderRadius: 'var(--ob-radius-full)',
            background: 'rgba(46, 204, 113, 0.1)',
            border: '1px solid rgba(46, 204, 113, 0.25)',
            fontSize: '0.75rem',
            fontWeight: 600,
            color: 'var(--ob-status-mastered)'
          }}>
            <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: 'var(--ob-status-mastered)' }} />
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
              background: 'rgba(255,255,255,0.04)',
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
              background: 'linear-gradient(135deg, #4C7DFF, #818cf8)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '0.75rem',
              fontWeight: 800,
              color: '#fff'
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
