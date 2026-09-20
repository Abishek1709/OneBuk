import React, { useState } from 'react';
import { X, ArrowUpCircle, ExternalLink, Shield, Zap, Sparkles, CheckCircle2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export default function BuildingDetailModal({
  building,
  residents = [],
  resources = {},
  onClose,
  onUpgrade
}) {
  const navigate = useNavigate();
  const [upgrading, setUpgrading] = useState(false);

  if (!building) return null;

  const costGold = building.upgrade_cost_gold || 500;
  const costSpark = building.upgrade_cost_spark || 300;
  const canAfford = (resources.gold || 0) >= costGold && (resources.mastery_spark || 0) >= costSpark;

  // Find villagers assigned to this building
  const assignedResidents = residents.filter(r => r.assigned_building_id === building.id);

  const handleUpgradeClick = async () => {
    setUpgrading(true);
    try {
      await onUpgrade(building.id);
      onClose();
    } catch (err) {
      alert('Upgrade failed: ' + err.message);
    } finally {
      setUpgrading(false);
    }
  };

  const handleLaunchActivity = () => {
    switch (building.building_type) {
      case 'simulation_lab':
        navigate('/lab');
        break;
      case 'arena_camp':
        navigate('/arena');
        break;
      case 'observatory':
      case 'archive':
        navigate('/brainmap');
        break;
      case 'hardware_shed':
      case 'town_hall':
        navigate('/progress');
        break;
      default:
        navigate('/learn/EC_05');
        break;
    }
    onClose();
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(5px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 9999,
      padding: '1.5rem'
    }}>
      <div style={{
        background: '#131A28',
        border: '2px solid var(--ob-accent-primary)',
        borderRadius: '20px',
        maxWidth: '520px',
        width: '100%',
        padding: '2rem',
        boxShadow: '0 16px 48px rgba(0, 0, 0, 0.7)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.2rem'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span style={{
                background: 'rgba(241, 196, 15, 0.2)',
                color: '#F1C40F',
                fontSize: '0.8rem',
                fontWeight: 800,
                padding: '2px 8px',
                borderRadius: '6px'
              }}>
                ★ Level {building.level}
              </span>
              <span style={{ fontSize: '0.78rem', color: '#8B96AB', textTransform: 'uppercase' }}>
                {building.building_type.replace('_', ' ')}
              </span>
            </div>
            <h3 style={{ margin: 0, fontSize: '1.3rem', color: '#F2F5FA', fontWeight: 800 }}>
              {building.name}
            </h3>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'transparent', border: 'none', color: '#8B96AB', cursor: 'pointer' }}
          >
            <X size={20} />
          </button>
        </div>

        {/* Building Description */}
        <p style={{ margin: 0, fontSize: '0.88rem', color: '#8B96AB', lineHeight: 1.5 }}>
          {building.description || 'Core cognitive facility in OneBuk OS.'}
        </p>

        {/* Assigned Villagers */}
        <div style={{
          background: '#0A0E17',
          border: '1px solid var(--ob-border-subtle)',
          borderRadius: '12px',
          padding: '12px 14px'
        }}>
          <div style={{ fontSize: '0.78rem', color: '#8B96AB', textTransform: 'uppercase', fontWeight: 700, marginBottom: '6px' }}>
            Stationed Villagers ({assignedResidents.length})
          </div>
          {assignedResidents.length === 0 ? (
            <div style={{ fontSize: '0.82rem', color: '#556277', fontStyle: 'italic' }}>
              No villagers currently assigned. Recruit a specialist to boost this facility!
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {assignedResidents.map(r => (
                <div key={r.id} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.84rem' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <span>👤</span>
                    <strong style={{ color: '#F2F5FA' }}>{r.name}</strong>
                    <span style={{ color: r.color, fontSize: '0.75rem' }}>({r.role})</span>
                  </div>
                  <span style={{ color: 'var(--ob-status-success)', fontSize: '0.75rem' }}>✓ Active</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Upgrade Cost Box */}
        <div style={{
          background: 'rgba(255, 255, 255, 0.02)',
          border: '1px solid var(--ob-border-subtle)',
          borderRadius: '12px',
          padding: '12px 14px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div>
            <div style={{ fontSize: '0.75rem', color: '#8B96AB' }}>Upgrade to Level {building.level + 1}</div>
            <div style={{ display: 'flex', gap: '12px', marginTop: '4px' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#F1C40F' }}>
                🟡 {costGold.toLocaleString()} Gold
              </span>
              <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#D980FA' }}>
                🟣 {costSpark.toLocaleString()} Spark
              </span>
            </div>
          </div>

          <button
            onClick={handleUpgradeClick}
            disabled={!canAfford || upgrading}
            style={{
              padding: '8px 16px',
              background: canAfford ? 'linear-gradient(135deg, #F39C12 0%, #E67E22 100%)' : 'rgba(255, 255, 255, 0.1)',
              color: canAfford ? '#FFF' : '#777',
              border: 'none',
              borderRadius: '8px',
              fontSize: '0.82rem',
              fontWeight: 700,
              cursor: canAfford ? 'pointer' : 'not-allowed',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              boxShadow: canAfford ? '0 4px 12px rgba(243, 156, 18, 0.3)' : 'none'
            }}
          >
            <ArrowUpCircle size={15} />
            <span>{upgrading ? 'Upgrading...' : 'Upgrade'}</span>
          </button>
        </div>

        {/* Action Button */}
        <button
          onClick={handleLaunchActivity}
          style={{
            width: '100%',
            padding: '12px',
            background: 'var(--ob-accent-primary)',
            color: '#FFF',
            border: 'none',
            borderRadius: '10px',
            fontSize: '0.9rem',
            fontWeight: 700,
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '8px',
            boxShadow: '0 4px 14px rgba(76, 125, 255, 0.3)'
          }}
        >
          <span>Enter Facility & Start Activity</span>
          <ExternalLink size={16} />
        </button>
      </div>
    </div>
  );
}
