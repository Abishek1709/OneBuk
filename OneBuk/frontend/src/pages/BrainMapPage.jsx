import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Maximize2, Minimize2, RefreshCw, ArrowLeft, Layers, Compass, Sparkles, CheckCircle2 } from 'lucide-react';
import { useTopic } from '../context/TopicContext';

const TOPIC_PRESETS = [
  { id: 'Electric Circuits', label: '⚡ Electric Circuits' },
  { id: 'Optics', label: '🔭 Optics' },
  { id: 'Chemical Reactions & Equations', label: '🧪 Chemical Reactions' },
  { id: 'Magnetic Effects of Electric Current', label: '🧲 Magnetism' },
  { id: 'all', label: '🌐 All Concepts' }
];

export default function BrainMapPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [iframeKey, setIframeKey] = useState(0);
  const { primedTopic, primeTopic, isPriming, activeContext } = useTopic();

  const activeTopic = searchParams.get('topic') || activeContext?.topicLabel || 'Electric Circuits';

  useEffect(() => {
    const handleMessage = (event) => {
      if (event.data && typeof event.data === 'object') {
        if (event.data.type === 'NAVIGATE_TO_LEARN') {
          const conceptId = event.data.conceptId || 'EC_05';
          navigate(`/learn/${conceptId}`);
        } else if (event.data.type === 'NAVIGATE_HOME') {
          navigate('/');
        }
      }
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [navigate]);

  const toggleFullscreen = () => {
    setIsFullscreen(!isFullscreen);
  };

  const handleRefresh = () => {
    setIframeKey(k => k + 1);
  };

  const selectTopic = (topicId) => {
    setSearchParams({ topic: topicId });
  };

  const iframeSrc = `/brain_map?topic=${encodeURIComponent(activeTopic)}`;

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: isFullscreen ? '100vh' : 'calc(100vh - 60px)',
      position: isFullscreen ? 'fixed' : 'relative',
      top: isFullscreen ? 0 : 'auto',
      left: isFullscreen ? 0 : 'auto',
      width: '100%',
      zIndex: isFullscreen ? 9999 : 1,
      background: '#07090f',
      overflow: 'hidden'
    }}>
      {/* Sub-header Controls & Topic Selector Bar */}
      <div style={{
        minHeight: '48px',
        background: 'rgba(14, 18, 32, 0.95)',
        backdropFilter: 'blur(12px)',
        borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.25rem',
        zIndex: 10,
        flexShrink: 0,
        gap: '12px',
        flexWrap: 'wrap'
      }}>
        {/* Left: Nav & Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'none',
              border: 'none',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              fontSize: '0.82rem',
              fontWeight: 600,
              padding: 0
            }}
          >
            <ArrowLeft size={15} />
            <span>Workstation</span>
          </button>
          <span style={{ color: 'rgba(255, 255, 255, 0.15)' }}>|</span>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '1rem' }}>🧠</span>
            <span style={{ fontSize: '0.88rem', fontWeight: 800, color: '#f8fafc', letterSpacing: '-0.2px' }}>
              Interactive D3 Brain Map
            </span>
            <span style={{
              fontSize: '0.65rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.6px',
              color: '#1fdb96',
              background: 'rgba(31, 219, 150, 0.12)',
              border: '1px solid rgba(31, 219, 150, 0.25)',
              padding: '1px 6px',
              borderRadius: '4px',
              marginLeft: '4px'
            }}>
              Anti-Clumping v2
            </span>
          </div>
        </div>

        {/* Center: Topic Quick-Select Filter Pills */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          overflowX: 'auto',
          padding: '4px 0'
        }}>
          {TOPIC_PRESETS.map((preset) => {
            const isSelected = activeTopic.toLowerCase() === preset.id.toLowerCase() ||
              (preset.id === 'all' && activeTopic.toLowerCase() === 'all concepts');
            return (
              <button
                key={preset.id}
                onClick={() => selectTopic(preset.id)}
                style={{
                  padding: '4px 11px',
                  borderRadius: '999px',
                  fontSize: '0.74rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: isSelected
                    ? '1px solid #4C7DFF'
                    : '1px solid rgba(255, 255, 255, 0.08)',
                  background: isSelected
                    ? 'rgba(76, 125, 255, 0.2)'
                    : 'rgba(255, 255, 255, 0.03)',
                  color: isSelected ? '#ffffff' : 'var(--ob-text-secondary)',
                  whiteSpace: 'nowrap',
                  transition: 'all 0.18s ease',
                  boxShadow: isSelected ? '0 0 10px rgba(76, 125, 255, 0.3)' : 'none'
                }}
              >
                {preset.label}
              </button>
            );
          })}
        </div>

        {/* Right: Actions */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {activeTopic !== 'all' && (
            primedTopic.toLowerCase() === activeTopic.toLowerCase() ? (
              <span style={{
                display: 'flex',
                alignItems: 'center',
                gap: '5px',
                background: 'rgba(46, 204, 113, 0.15)',
                border: '1px solid rgba(46, 204, 113, 0.35)',
                color: '#2ecc71',
                borderRadius: '6px',
                padding: '4px 9px',
                fontSize: '0.74rem',
                fontWeight: 700
              }}>
                <CheckCircle2 size={13} />
                <span>Primed Active</span>
              </span>
            ) : (
              <button
                onClick={() => primeTopic(activeTopic)}
                disabled={isPriming}
                title={`Prime ${activeTopic} as the global active domain`}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                  background: 'linear-gradient(135deg, #4C7DFF 0%, #38BDF8 100%)',
                  border: 'none',
                  color: '#ffffff',
                  borderRadius: '6px',
                  padding: '4px 10px',
                  fontSize: '0.74rem',
                  fontWeight: 800,
                  cursor: isPriming ? 'not-allowed' : 'pointer',
                  boxShadow: '0 0 12px rgba(76, 125, 255, 0.45)',
                  transition: 'all 0.18s ease'
                }}
              >
                <Sparkles size={12} />
                <span>{isPriming ? 'Priming...' : `⚡ Prime: ${activeTopic}`}</span>
              </button>
            )
          )}
          <button
            onClick={handleRefresh}
            title="Reload Graph"
            style={{
              background: 'rgba(255, 255, 255, 0.04)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '6px',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              padding: '4px 8px',
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              fontSize: '0.75rem',
              fontWeight: 600
            }}
          >
            <RefreshCw size={13} />
            <span>Reset</span>
          </button>
          <button
            onClick={toggleFullscreen}
            title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
            style={{
              background: 'rgba(255, 255, 255, 0.04)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              borderRadius: '6px',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              padding: '4px 8px',
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              fontSize: '0.75rem',
              fontWeight: 600
            }}
          >
            {isFullscreen ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
            <span>{isFullscreen ? 'Exit' : 'Fullscreen'}</span>
          </button>
        </div>
      </div>

      {/* Embedded Bespoke D3 Brain Map with Active Topic */}
      <iframe
        key={`${iframeKey}_${activeTopic}`}
        src={iframeSrc}
        title="Bespoke Brain Map"
        style={{
          width: '100%',
          height: '100%',
          border: 'none',
          flex: 1,
          display: 'block',
          background: '#07090f'
        }}
      />
    </div>
  );
}
