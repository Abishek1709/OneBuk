import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Leaderboard from './Leaderboard';
import { useTopic } from '../../context/TopicContext';
import { Zap, Eye, Flame, Compass, Sparkles, ArrowLeft } from 'lucide-react';

const TOPIC_CONCEPT_MAP = {
  'Optics': [
    { id: 'OPT_01', label: '🔭 OPT_01: Reflection & Plane Mirrors' },
    { id: 'OPT_02', label: '🪞 OPT_02: Spherical Mirrors & Ray Diagrams' },
    { id: 'OPT_03', label: '🌊 OPT_03: Snell’s Law & Refraction Index' },
    { id: 'OPT_04', label: '👓 OPT_04: Thin Lenses & Optical Power (Diopters)' }
  ],
  'Chemical Reactions & Equations': [
    { id: 'CHEM_01', label: '🧪 CHEM_01: Types of Chemical Reactions' },
    { id: 'CHEM_02', label: '⚖️ CHEM_02: Balancing Stoichiometric Equations' },
    { id: 'CHEM_03', label: '🔥 CHEM_03: Oxidation, Reduction & Redox' }
  ],
  'Magnetic Effects of Electric Current': [
    { id: 'MAG_01', label: '🧲 MAG_01: Magnetic Field & Flux Lines' },
    { id: 'MAG_02', label: '🌀 MAG_02: Solenoids & Electromagnets' },
    { id: 'MAG_03', label: '⚡ MAG_03: Lorentz Force & Deflection' }
  ],
  'Electric Circuits': [
    { id: 'EC_05', label: '⚡ EC_05: Ohm’s Law & Resistance (Recommended)' },
    { id: 'EC_01', label: '🔋 EC_01: Electric Charge & Potential' },
    { id: 'EC_02', label: '💡 EC_02: Current & Drift Velocity' },
    { id: 'EC_06', label: '🔗 EC_06: Series Circuit Partitioning' },
    { id: 'EC_07', label: '🔀 EC_07: Parallel Circuit Branching' }
  ]
};

const ArenaPage = () => {
  const navigate = useNavigate();
  const { primedTopic, activeConceptId, primeTopic, activeContext } = useTopic();

  // Find matching domain key in TOPIC_CONCEPT_MAP
  const getDomainKey = (topicName) => {
    const t = (topicName || '').toLowerCase();
    if (t.includes('optic')) return 'Optics';
    if (t.includes('chem') || t.includes('reaction')) return 'Chemical Reactions & Equations';
    if (t.includes('magnet')) return 'Magnetic Effects of Electric Current';
    return 'Electric Circuits';
  };

  const currentTopicName = activeContext?.topicLabel || primedTopic;
  const [selectedDomain, setSelectedDomain] = useState(() => getDomainKey(currentTopicName));
  const [conceptId, setConceptId] = useState(() => activeContext?.currentConceptId || activeConceptId || 'EC_05');

  // Synchronize when primedTopic changes
  useEffect(() => {
    const domainKey = getDomainKey(primedTopic);
    setSelectedDomain(domainKey);
    const concepts = TOPIC_CONCEPT_MAP[domainKey] || [];
    if (concepts.length > 0 && !concepts.some(c => c.id === conceptId)) {
      setConceptId(concepts[0].id);
    }
  }, [primedTopic]);

  const handleDomainChange = (domainKey) => {
    setSelectedDomain(domainKey);
    const concepts = TOPIC_CONCEPT_MAP[domainKey] || [];
    if (concepts.length > 0) {
      setConceptId(concepts[0].id);
    }
  };

  const handleMatchmake = () => {
    navigate(`/arena/battle/${conceptId}`);
  };

  const activeConcepts = TOPIC_CONCEPT_MAP[selectedDomain] || TOPIC_CONCEPT_MAP['Electric Circuits'];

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
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1rem' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--ob-text-secondary)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '0.85rem'
            }}
          >
            <ArrowLeft size={16} />
            <span>Workstation</span>
          </button>
          <span style={{ color: 'rgba(255,255,255,0.2)' }}>|</span>
          <span style={{
            fontSize: '0.75rem',
            fontWeight: 700,
            color: '#f59e0b',
            background: 'rgba(245, 158, 11, 0.15)',
            border: '1px solid rgba(245, 158, 11, 0.35)',
            padding: '3px 10px',
            borderRadius: '999px',
            display: 'inline-flex',
            alignItems: 'center',
            gap: '5px'
          }}>
            <Sparkles size={12} />
            <span>Primed: {primedTopic}</span>
          </span>
        </div>

        <h1 style={{ fontSize: '2.8rem', marginBottom: '0.5rem', background: 'linear-gradient(90deg, #f83600, #f9d423)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', letterSpacing: '-0.5px' }}>
          Challenge Arena
        </h1>
        <p style={{ color: '#aaa', fontSize: '1.1rem', marginBottom: '2rem' }}>
          Test your mastery against the Ghosts of your peers in real-time cognitive duels.
        </p>

        <div className="glass-panel" style={{ padding: '2rem', borderRadius: '24px' }}>
          <h2 style={{ marginBottom: '1.2rem', fontSize: '1.3rem' }}>Select Battle Domain</h2>

          {/* Domain Quick-Switch Pills */}
          <div style={{ display: 'flex', gap: '8px', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
            {[
              { id: 'Electric Circuits', label: '⚡ Circuits' },
              { id: 'Optics', label: '🔭 Optics' },
              { id: 'Chemical Reactions & Equations', label: '🧪 Chemistry' },
              { id: 'Magnetic Effects of Electric Current', label: '🧲 Magnetism' }
            ].map(d => {
              const isSelected = selectedDomain === d.id;
              return (
                <button
                  key={d.id}
                  onClick={() => handleDomainChange(d.id)}
                  style={{
                    padding: '6px 14px',
                    borderRadius: '999px',
                    fontSize: '0.82rem',
                    fontWeight: 700,
                    cursor: 'pointer',
                    border: isSelected ? '1px solid #f9d423' : '1px solid rgba(255,255,255,0.1)',
                    background: isSelected ? 'rgba(249, 212, 35, 0.2)' : 'rgba(255,255,255,0.03)',
                    color: isSelected ? '#f9d423' : '#aaa',
                    transition: 'all 0.18s ease'
                  }}
                >
                  {d.label}
                </button>
              );
            })}
          </div>

          <div style={{ marginBottom: '2rem' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: '#888', fontSize: '0.9rem' }}>
              Target Concept Challenge
            </label>
            <select 
              value={conceptId}
              onChange={(e) => setConceptId(e.target.value)}
              style={{
                width: '100%',
                padding: '12px 16px',
                background: '#151c2e',
                border: '1px solid rgba(255,255,255,0.2)',
                borderRadius: '10px',
                color: '#fff',
                fontSize: '0.95rem',
                cursor: 'pointer'
              }}
            >
              {activeConcepts.map(c => (
                <option key={c.id} value={c.id}>{c.label}</option>
              ))}
            </select>
          </div>

          <button 
            onClick={handleMatchmake}
            className="btn-primary"
            style={{ 
              width: '100%', 
              padding: '1.1rem', 
              fontSize: '1.15rem', 
              background: 'linear-gradient(90deg, #f83600, #f9d423)',
              border: 'none',
              borderRadius: '12px',
              cursor: 'pointer',
              fontWeight: 'bold',
              color: '#000',
              textTransform: 'uppercase',
              letterSpacing: '1px',
              boxShadow: '0 4px 16px rgba(248, 54, 0, 0.35)'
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
