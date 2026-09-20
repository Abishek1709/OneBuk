import React from 'react';
import { 
  Trophy, Hammer, Sparkles, Zap, Shield, Swords, 
  Map, Compass, Plus, Terminal, RefreshCw, Layers
} from 'lucide-react';

export default function VillageHUD({
  resources = {},
  activeBuilders = 3,
  maxBuilders = 4,
  primedTopic = 'Electric Current & Circuits',
  viewMode = 'game',
  onToggleViewMode,
  onOpenRecruit,
  onCollectSparks,
  onOpenArena,
  onOpenBrainMap,
  onOpenLab
}) {
  const level = resources.level || 21;
  const xp = resources.xp || 8450;
  const xpNext = resources.xp_next_level || 10000;
  const gold = resources.gold || 171260;
  const spark = resources.mastery_spark || 98901;
  const gems = resources.gems || 188;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem', marginBottom: '1.2rem' }}>
      {/* TOP CLASH-OF-CLANS HUD BAR */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        background: 'rgba(19, 26, 40, 0.95)',
        border: '1px solid var(--ob-border-subtle)',
        borderRadius: '16px',
        padding: '10px 18px',
        boxShadow: '0 8px 24px rgba(0, 0, 0, 0.4)',
        backdropFilter: 'blur(10px)',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        {/* Left: Level Star & Active Builders */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          {/* Level Star Badge */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{
              width: '42px',
              height: '42px',
              background: 'linear-gradient(135deg, #00C6FF 0%, #0072FF 100%)',
              border: '2px solid #FFF',
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: 900,
              fontSize: '1.1rem',
              color: '#FFF',
              boxShadow: '0 4px 12px rgba(0, 114, 255, 0.5)'
            }}>
              {level}
            </div>
            <div>
              <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)', fontWeight: 600 }}>XP LEVEL</div>
              <div style={{ 
                width: '90px', 
                height: '8px', 
                background: 'rgba(255, 255, 255, 0.1)', 
                borderRadius: '4px', 
                overflow: 'hidden',
                marginTop: '2px' 
              }}>
                <div style={{ 
                  width: `${Math.min(100, (xp / xpNext) * 100)}%`, 
                  height: '100%', 
                  background: 'linear-gradient(90deg, #2ECC71, #00C6FF)' 
                }} />
              </div>
            </div>
          </div>

          {/* Builder / Villagers Count */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'rgba(0, 0, 0, 0.3)',
            padding: '6px 12px',
            borderRadius: '10px',
            border: '1px solid rgba(255, 255, 255, 0.08)'
          }}>
            <span style={{ fontSize: '1.2rem' }}>👷</span>
            <div>
              <div style={{ fontSize: '0.68rem', color: 'var(--ob-text-secondary)', textTransform: 'uppercase' }}>Villagers</div>
              <div style={{ fontSize: '0.9rem', fontWeight: 800, color: '#FFF' }}>
                {activeBuilders}/{maxBuilders}
              </div>
            </div>
            <button
              onClick={onOpenRecruit}
              title="Recruit new Villager"
              style={{
                width: '24px',
                height: '24px',
                background: 'var(--ob-status-success)',
                border: 'none',
                borderRadius: '6px',
                color: '#FFF',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 900,
                fontSize: '0.9rem'
              }}
            >
              +
            </button>
          </div>
        </div>

        {/* Center: Primed Topic Status */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          background: 'rgba(76, 125, 255, 0.12)',
          border: '1px solid rgba(76, 125, 255, 0.3)',
          padding: '6px 14px',
          borderRadius: '20px'
        }}>
          <Zap size={14} color="var(--ob-accent-primary)" />
          <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
            ⚡ Primed: {primedTopic}
          </span>
        </div>

        {/* Right: Gold, Mastery Spark/Elixir, Gems */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {/* Gold Bank */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(0, 0, 0, 0.4)',
            padding: '6px 12px',
            borderRadius: '10px',
            border: '1px solid rgba(241, 196, 15, 0.3)'
          }}>
            <span style={{ fontSize: '1.1rem' }}>🟡</span>
            <div>
              <div style={{ fontSize: '0.65rem', color: '#F1C40F', fontWeight: 700 }}>GOLD</div>
              <div style={{ fontSize: '0.88rem', fontWeight: 800, color: '#FFF', fontFamily: 'monospace' }}>
                {gold.toLocaleString()}
              </div>
            </div>
          </div>

          {/* Mastery Spark / Elixir */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(0, 0, 0, 0.4)',
            padding: '6px 12px',
            borderRadius: '10px',
            border: '1px solid rgba(155, 89, 182, 0.3)'
          }}>
            <span style={{ fontSize: '1.1rem' }}>🟣</span>
            <div>
              <div style={{ fontSize: '0.65rem', color: '#D980FA', fontWeight: 700 }}>SPARK</div>
              <div style={{ fontSize: '0.88rem', fontWeight: 800, color: '#FFF', fontFamily: 'monospace' }}>
                {spark.toLocaleString()}
              </div>
            </div>
          </div>

          {/* Gems */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(0, 0, 0, 0.4)',
            padding: '6px 12px',
            borderRadius: '10px',
            border: '1px solid rgba(46, 204, 113, 0.3)'
          }}>
            <span style={{ fontSize: '1.1rem' }}>🟢</span>
            <div>
              <div style={{ fontSize: '0.65rem', color: '#2ECC71', fontWeight: 700 }}>GEMS</div>
              <div style={{ fontSize: '0.88rem', fontWeight: 800, color: '#FFF', fontFamily: 'monospace' }}>
                {gems}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* QUICK LAUNCH & GAMIFIED ACTIONS BAR */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: '10px'
      }}>
        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <button
            onClick={onOpenArena}
            style={{
              padding: '8px 16px',
              background: 'linear-gradient(135deg, #E74C3C 0%, #C0392B 100%)',
              color: '#FFF',
              border: 'none',
              borderRadius: '10px',
              fontSize: '0.82rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 4px 12px rgba(192, 57, 43, 0.4)'
            }}
          >
            <Swords size={15} />
            <span>⚔️ 1v1 Battle Arena</span>
          </button>

          <button
            onClick={onOpenLab}
            style={{
              padding: '8px 16px',
              background: 'linear-gradient(135deg, #00C6FF 0%, #0072FF 100%)',
              color: '#FFF',
              border: 'none',
              borderRadius: '10px',
              fontSize: '0.82rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 4px 12px rgba(0, 114, 255, 0.3)'
            }}
          >
            <Sparkles size={15} />
            <span>🔬 Simulation Lab</span>
          </button>

          <button
            onClick={onOpenBrainMap}
            style={{
              padding: '8px 16px',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid var(--ob-border-subtle)',
              color: 'var(--ob-text-primary)',
              borderRadius: '10px',
              fontSize: '0.82rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Map size={15} />
            <span>🗺️ Brain Map</span>
          </button>

          <button
            onClick={onCollectSparks}
            style={{
              padding: '8px 16px',
              background: 'rgba(241, 196, 15, 0.15)',
              border: '1px solid rgba(241, 196, 15, 0.4)',
              color: '#F1C40F',
              borderRadius: '10px',
              fontSize: '0.82rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Zap size={15} />
            <span>💰 Harvest Sparks</span>
          </button>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <button
            onClick={onOpenRecruit}
            style={{
              padding: '8px 16px',
              background: 'linear-gradient(135deg, #F39C12 0%, #D68910 100%)',
              color: '#FFF',
              border: 'none',
              borderRadius: '10px',
              fontSize: '0.82rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: '0 4px 12px rgba(243, 156, 18, 0.3)'
            }}
          >
            <Hammer size={15} />
            <span>Recruit Villager / Shop</span>
          </button>

          {/* Toggle between Game View & OS Terminal */}
          <button
            onClick={onToggleViewMode}
            style={{
              padding: '8px 14px',
              background: viewMode === 'game' ? 'rgba(76, 125, 255, 0.12)' : 'var(--ob-accent-primary)',
              border: '1px solid var(--ob-accent-primary)',
              color: viewMode === 'game' ? 'var(--ob-accent-primary)' : '#FFF',
              borderRadius: '10px',
              fontSize: '0.8rem',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            <Terminal size={14} />
            <span>{viewMode === 'game' ? '💻 OS Terminal View' : '🏰 Village Game View'}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
