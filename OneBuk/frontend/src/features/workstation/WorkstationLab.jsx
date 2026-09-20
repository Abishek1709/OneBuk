import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, BookOpen, Sparkles, RefreshCw, Zap, Eye, Flame, Compass } from 'lucide-react';
import CircuitLabEngine from '../simulation_lab/engines/CircuitLabEngine';
import RayOpticsEngine from '../simulation_lab/engines/RayOpticsEngine';
import ReactionKineticsEngine from '../simulation_lab/engines/ReactionKineticsEngine';
import LorentzFieldEngine from '../simulation_lab/engines/LorentzFieldEngine';
import { useTopic } from '../../context/TopicContext';

export default function WorkstationLab() {
  const { conceptId = 'EC_05' } = useParams();
  const navigate = useNavigate();
  const { primedTopic } = useTopic();

  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(true);

  // Auto-detect domain from conceptId or primedTopic
  const detectDomain = (cId, topicStr = '') => {
    const id = (cId || '').toUpperCase();
    const t = (topicStr || '').toLowerCase();
    if (id.startsWith('OPT_') || t.includes('optic')) return 'optics';
    if (id.startsWith('CHEM_') || t.includes('chem') || t.includes('reaction')) return 'chemistry';
    if (id.startsWith('MAG_') || id.startsWith('MAGN_') || t.includes('magnet')) return 'magnetism';
    return 'circuits';
  };

  const autoDomain = detectDomain(conceptId, primedTopic);
  const [activeDomain, setActiveDomain] = useState(autoDomain);

  // Synchronize domain if conceptId or primedTopic changes
  useEffect(() => {
    setActiveDomain(detectDomain(conceptId, primedTopic));
  }, [conceptId, primedTopic]);

  useEffect(() => {
    const fetchSchema = async () => {
      setLoading(true);
      try {
        const res = await axios.get(`/api/simulation/${conceptId}`).catch(() => ({
          data: {
            title: "Ohm's Law & Circuit Laboratory",
            description: "Assemble variable resistors and power sources to verify current and potential division.",
            concept_id: conceptId,
            task_id: `SIM_${conceptId}_01`,
            simulation_type: "circuit",
            target_current: 0.09
          }
        }));
        setSchema(res.data);
      } catch (err) {
        console.warn('Simulation schema fetch error:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchSchema();
  }, [conceptId]);

  const domainConfigs = {
    circuits: {
      title: '⚡ Circuit Laboratory',
      subtitle: `Concept: ${conceptId}`,
      color: '#4C7DFF'
    },
    optics: {
      title: '🔬 Ray Optics Bench',
      subtitle: `Concept: ${conceptId}`,
      color: '#38BDF8'
    },
    chemistry: {
      title: '🧪 Chemical Kinetics Chamber',
      subtitle: `Concept: ${conceptId}`,
      color: '#34D399'
    },
    magnetism: {
      title: '🧲 Lorentz Magnetic Field Simulator',
      subtitle: `Concept: ${conceptId}`,
      color: '#F59E0B'
    }
  };

  const currentConfig = domainConfigs[activeDomain] || domainConfigs.circuits;

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 60px)',
      background: 'var(--ob-bg-canvas)',
      overflow: 'hidden'
    }}>
      {/* Top Laboratory Bar */}
      <div style={{
        height: '54px',
        background: 'var(--ob-bg-surface)',
        borderBottom: '1px solid var(--ob-border-subtle)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 1.25rem',
        flexShrink: 0,
        gap: '12px'
      }}>
        {/* Left: Home & Lab Title */}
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
              fontSize: '0.85rem',
              fontWeight: 600,
              padding: 0
            }}
          >
            <ArrowLeft size={16} />
            <span>Home</span>
          </button>
          <span style={{ color: 'var(--ob-border-subtle)' }}>|</span>
          <span style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
            {currentConfig.title}
          </span>
          <span style={{
            fontSize: '0.72rem',
            color: currentConfig.color,
            background: `${currentConfig.color}18`,
            border: `1px solid ${currentConfig.color}40`,
            padding: '2px 8px',
            borderRadius: '12px',
            fontWeight: 700
          }}>
            {conceptId}
          </span>
        </div>

        {/* Center: Domain Switcher Pills */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          {[
            { id: 'circuits', label: '⚡ Circuits', icon: Zap },
            { id: 'optics', label: '🔬 Optics', icon: Eye },
            { id: 'chemistry', label: '🧪 Kinetics', icon: Flame },
            { id: 'magnetism', label: '🧲 Lorentz', icon: Compass }
          ].map(tab => {
            const isSelected = activeDomain === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveDomain(tab.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '5px',
                  padding: '5px 11px',
                  borderRadius: '999px',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  border: isSelected ? `1px solid ${domainConfigs[tab.id].color}` : '1px solid var(--ob-border-subtle)',
                  background: isSelected ? `${domainConfigs[tab.id].color}22` : 'rgba(255, 255, 255, 0.02)',
                  color: isSelected ? '#ffffff' : 'var(--ob-text-secondary)',
                  transition: 'all 0.18s ease'
                }}
              >
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* Right: Switch to Concept Briefing */}
        <button
          onClick={() => navigate(`/learn/${conceptId}`)}
          className="ob-btn-secondary"
          style={{ padding: '6px 14px', fontSize: '0.8rem', minHeight: '34px', gap: '6px' }}
        >
          <BookOpen size={14} color="#38bdf8" />
          <span>Discuss with Coach</span>
        </button>
      </div>

      {/* Main Tactile Simulation Engine Canvas */}
      <div style={{ flex: 1, overflowY: 'auto', position: 'relative' }}>
        {loading ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--ob-text-muted)' }}>
            Initializing tactile simulation engine...
          </div>
        ) : activeDomain === 'optics' ? (
          <RayOpticsEngine conceptId={conceptId} />
        ) : activeDomain === 'chemistry' ? (
          <ReactionKineticsEngine conceptId={conceptId} />
        ) : activeDomain === 'magnetism' ? (
          <LorentzFieldEngine conceptId={conceptId} />
        ) : (
          <CircuitLabEngine schema={schema} conceptId={conceptId} />
        )}
      </div>
    </div>
  );
}
