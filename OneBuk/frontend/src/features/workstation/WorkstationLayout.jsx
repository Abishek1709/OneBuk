import React from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { Compass, BookOpen, Cpu, Activity, Network } from 'lucide-react';
import WorkstationNavbar from './WorkstationNavbar';
import { useTopic } from '../../context/TopicContext';

export default function WorkstationLayout() {
  const location = useLocation();
  const { activeContext } = useTopic();
  const currentConcept = activeContext?.currentConceptId || activeContext?.activeConceptId || 'EC_05';

  const navItems = [
    { label: 'Home', path: '/', icon: Compass, match: (p) => p === '/' },
    { label: 'Learn', path: `/learn/${currentConcept}`, icon: BookOpen, match: (p) => p.startsWith('/learn') },
    { label: 'Lab', path: `/simulate/${currentConcept}`, icon: Cpu, match: (p) => p.startsWith('/simulate') || p.startsWith('/lab') },
    { label: 'Brain Map', path: '/brainmap', icon: Network, match: (p) => p.startsWith('/brain') },
    { label: 'Progress', path: '/progress', icon: Activity, match: (p) => p.startsWith('/graph') || p.startsWith('/progress') }
  ];

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--ob-bg-canvas)',
      color: 'var(--ob-text-primary)',
      display: 'flex',
      flexDirection: 'column'
    }}>
      <WorkstationNavbar />

      <main style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <Outlet />
      </main>

      {/* Tactile Bottom Navigation Bar for 7-inch Raspberry Pi Touchscreen (<= 1024px) */}
      <nav className="ob-bottom-nav" style={{
        display: 'none',
        position: 'fixed',
        bottom: 0,
        left: 0,
        right: 0,
        height: '56px',
        background: 'rgba(17, 24, 39, 0.95)',
        backdropFilter: 'blur(16px)',
        borderTop: '1px solid var(--ob-border-subtle)',
        zIndex: 100,
        justifyContent: 'space-around',
        alignItems: 'center',
        padding: '0 1rem'
      }}>
        {navItems.map(item => {
          const active = item.match(location.pathname);
          const Icon = item.icon;
          return (
            <Link
              key={item.label}
              to={item.path}
              className="ob-touch-target"
              style={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '2px',
                color: active ? 'var(--ob-accent-primary)' : 'var(--ob-text-muted)',
                textDecoration: 'none',
                fontWeight: active ? 700 : 500,
                fontSize: '0.72rem',
                flex: 1,
                height: '100%'
              }}
            >
              <Icon size={20} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <style>{`
        @media (max-width: 1024px) {
          .ob-bottom-nav {
            display: flex !important;
          }
          main {
            padding-bottom: 60px;
          }
        }
      `}</style>
    </div>
  );
}
