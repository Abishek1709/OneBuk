import React, { useState } from 'react';
import { X, Sparkles, UserCheck, Shield, BookOpen, Cpu, Swords, Zap, Dices } from 'lucide-react';

const ROLES = [
  {
    id: 'Physics Explorer',
    title: 'Physics Explorer',
    icon: '🔬',
    desc: 'Assigned to the Simulation Lab. Accelerates ray optics ray-tracing, reaction kinetics, and Ohm matrix derivations.',
    buildingId: 6,
    color: '#00C6FF'
  },
  {
    id: 'Concept Scribe',
    title: 'Concept Scribe',
    icon: '📖',
    desc: 'Assigned to Knowledge Graph Archive. Documents formulas, indexes chapter chunks, and verifies DAG prerequisite unlocks.',
    buildingId: 3,
    color: '#3498DB'
  },
  {
    id: 'Diagnostic Detective',
    title: 'Diagnostic Detective',
    icon: '🎯',
    desc: 'Assigned to Diagnostic Forge. Scans learner answer patterns for conceptual inversions and authors Socratic probes.',
    buildingId: 7,
    color: '#E67E22'
  },
  {
    id: 'Arena Gladiator',
    title: 'Arena Gladiator',
    icon: '⚔️',
    desc: 'Assigned to Challenge Arena. Runs automated sparring drills against peer Ghost AI and earns extra victory XP.',
    buildingId: 8,
    color: '#E74C3C'
  },
  {
    id: 'Spark Harvester',
    title: 'Spark Harvester',
    icon: '⚡',
    desc: 'Assigned to Mastery Spark Battery. Harvests passive electro-plasma sparks from active focus sessions.',
    buildingId: 4,
    color: '#2ECC71'
  }
];

const RANDOM_NAMES = [
  'Ada Lovelace', 'Aryabhata', 'Marie Curie', 'Nikola Tesla', 
  'Michael Faraday', 'CV Raman', 'Homi Bhabha', 'Rosalind Franklin'
];

export default function RecruitVillagerModal({
  buildings = [],
  onClose,
  onRecruit
}) {
  const [name, setName] = useState('');
  const [selectedRole, setSelectedRole] = useState(ROLES[0]);
  const [assignedBuildingId, setAssignedBuildingId] = useState(ROLES[0].buildingId);
  const [color, setColor] = useState(ROLES[0].color);
  const [submitting, setSubmitting] = useState(false);

  const rollRandomName = () => {
    const random = RANDOM_NAMES[Math.floor(Math.random() * RANDOM_NAMES.length)];
    setName(random);
  };

  const handleRoleSelect = (role) => {
    setSelectedRole(role);
    setAssignedBuildingId(role.buildingId);
    setColor(role.color);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim()) {
      alert('Please give your new villager a name!');
      return;
    }
    setSubmitting(true);
    try {
      await onRecruit({
        name: name.trim(),
        role: selectedRole.id,
        assigned_building_id: parseInt(assignedBuildingId, 10),
        color: color
      });
      onClose();
    } catch (err) {
      alert('Failed to recruit villager: ' + err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      background: 'rgba(0, 0, 0, 0.8)',
      backdropFilter: 'blur(6px)',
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
        maxWidth: '620px',
        width: '100%',
        padding: '2rem',
        boxShadow: '0 16px 48px rgba(0, 0, 0, 0.7)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.2rem',
        maxHeight: '90vh',
        overflowY: 'auto'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '1.8rem' }}>👷</span>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.3rem', color: '#F2F5FA', fontWeight: 800 }}>
                Recruit New Cognitive Villager
              </h3>
              <p style={{ margin: '2px 0 0 0', fontSize: '0.8rem', color: '#8B96AB' }}>
                Deploy a specialist helper agent into your OneBuk Village to accelerate learning.
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            style={{ background: 'transparent', border: 'none', color: '#8B96AB', cursor: 'pointer' }}
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
          {/* Name Input with Randomizer */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: '#8B96AB', marginBottom: '6px', fontWeight: 600 }}>
              Villager Name
            </label>
            <div style={{ display: 'flex', gap: '8px' }}>
              <input
                type="text"
                placeholder="e.g. Marie Curie, Apprentice Alan..."
                value={name}
                onChange={(e) => setName(e.target.value)}
                style={{
                  flex: 1,
                  background: '#0A0E17',
                  border: '1px solid var(--ob-border-subtle)',
                  borderRadius: '10px',
                  padding: '10px 14px',
                  color: '#F2F5FA',
                  fontSize: '0.92rem'
                }}
              />
              <button
                type="button"
                onClick={rollRandomName}
                title="Roll a scientific pioneer name"
                style={{
                  padding: '10px 14px',
                  background: 'rgba(76, 125, 255, 0.15)',
                  border: '1px solid rgba(76, 125, 255, 0.3)',
                  color: 'var(--ob-accent-primary)',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  fontWeight: 600,
                  fontSize: '0.82rem'
                }}
              >
                <Dices size={15} /> Randomize
              </button>
            </div>
          </div>

          {/* Specialization Role Cards */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: '#8B96AB', marginBottom: '8px', fontWeight: 600 }}>
              Specialization Role & Activity
            </label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {ROLES.map((r) => {
                const isSelected = selectedRole.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => handleRoleSelect(r)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '12px',
                      background: isSelected ? 'rgba(76, 125, 255, 0.12)' : '#0A0E17',
                      border: isSelected ? `2px solid ${r.color}` : '1px solid var(--ob-border-subtle)',
                      borderRadius: '12px',
                      padding: '12px 14px',
                      cursor: 'pointer',
                      transition: 'all 0.15s'
                    }}
                  >
                    <div style={{ fontSize: '1.8rem', minWidth: '36px', textAlign: 'center' }}>
                      {r.icon}
                    </div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: '0.92rem', fontWeight: 700, color: isSelected ? '#FFF' : '#F2F5FA' }}>
                        {r.title}
                      </div>
                      <div style={{ fontSize: '0.78rem', color: '#8B96AB', lineHeight: 1.4 }}>
                        {r.desc}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Assigned Facility Selector */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', color: '#8B96AB', marginBottom: '6px', fontWeight: 600 }}>
              Assigned Village Facility
            </label>
            <select
              value={assignedBuildingId}
              onChange={(e) => setAssignedBuildingId(e.target.value)}
              style={{
                width: '100%',
                background: '#0A0E17',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '10px',
                padding: '10px 14px',
                color: '#F2F5FA',
                fontSize: '0.88rem'
              }}
            >
              {buildings.map((b) => (
                <option key={b.id} value={b.id}>
                  ★ Lv.{b.level} {b.name}
                </option>
              ))}
            </select>
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '0.5rem' }}>
            <button
              type="button"
              onClick={onClose}
              style={{
                padding: '10px 18px',
                background: 'transparent',
                border: '1px solid var(--ob-border-subtle)',
                color: '#8B96AB',
                borderRadius: '10px',
                fontSize: '0.88rem',
                cursor: 'pointer'
              }}
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              style={{
                padding: '10px 22px',
                background: 'linear-gradient(135deg, #2ECC71 0%, #27AE60 100%)',
                border: 'none',
                color: '#FFF',
                borderRadius: '10px',
                fontSize: '0.9rem',
                fontWeight: 700,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: '0 4px 14px rgba(46, 204, 113, 0.4)'
              }}
            >
              <UserCheck size={16} />
              <span>{submitting ? 'Summoning...' : 'Summon to Village (Free)'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
