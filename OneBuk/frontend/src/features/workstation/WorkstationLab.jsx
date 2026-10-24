import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, BookOpen, Sparkles, RefreshCw, Zap, Eye, Flame, Compass, Activity } from 'lucide-react';
import CircuitLabEngine from '../simulation_lab/engines/CircuitLabEngine';
import RayOpticsEngine from '../simulation_lab/engines/RayOpticsEngine';
import ReactionKineticsEngine from '../simulation_lab/engines/ReactionKineticsEngine';
import LorentzFieldEngine from '../simulation_lab/engines/LorentzFieldEngine';
import ParticleKineticsEngine from '../simulation_lab/engines/ParticleKineticsEngine';
import VillageActivityPreparingCard from '../../components/VillageActivityPreparingCard';
import { useTopic } from '../../context/TopicContext';

export default function WorkstationLab() {
  const { conceptId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { activeContext, primedTopic, activeTopicId } = useTopic();

  const targetConcept = conceptId || activeContext.activeConceptId || 'MATT_01';
  const facilityParam = searchParams.get('facility') || '';

  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hasReadyActivity, setHasReadyActivity] = useState(false);

  // Detect domain from facility param, active topic, and concept ID
  const detectDomain = (cId, topicStr = '', topicId = '', facility = '') => {
    const fac = (facility || '').toLowerCase();
    const id = (cId || '').toUpperCase();
    const t = (topicStr || '').toLowerCase();
    const tid = (topicId || '').toLowerCase();

    // 1. Facility Parameter priority
    if (fac === 'particle_kinetics' || fac === 'matter') return 'matter';
    if (fac === 'ray_optics' || fac === 'optics') return 'optics';
    if (fac === 'circuit_lab' || fac === 'circuits') return 'circuits';
    if (fac === 'reaction_kinetics' || fac === 'chemistry') return 'chemistry';
    if (fac === 'lorentz_field' || fac === 'magnetism') return 'magnetism';

    // 2. Concept & Topic Matching
    if (id.startsWith('MATT_') || t.includes('matter') || tid.includes('matter') || t.includes('particle')) return 'matter';
    if (id.startsWith('OPT_') || t.includes('optic') || tid.includes('optic') || t.includes('light')) return 'optics';
    if (id.startsWith('CHEM_') || t.includes('chem') || t.includes('reaction') || tid.includes('chem')) return 'chemistry';
    if (id.startsWith('MAG_') || id.startsWith('MAGN_') || t.includes('magnet') || tid.includes('magnet')) return 'magnetism';
    if (id.startsWith('EC_') || t.includes('circuit') || t.includes('electri') || tid.includes('electri')) return 'circuits';

    // 3. Fallback to general/unsupported (do NOT default to circuits for arbitrary topics)
    return 'unsupported';
  };

  const currentDomain = detectDomain(targetConcept, primedTopic, activeTopicId, facilityParam);

  useEffect(() => {
    const checkSimulationReadiness = async () => {
      setLoading(true);
      try {
        // 1. Check if backend ActivityRegistry has a ready simulation for this topic/concept
        const res = await axios.get(`/api/village/activities?topic_id=${encodeURIComponent(activeTopicId)}&activity_type=SIMULATION&status=READY`);
        const activities = res.data?.activities || [];
        const matching = activities.find(a => a.concept_ids?.includes(targetConcept)) || activities[0];

        if (matching) {
          setSchema(matching.payload || {});
          setHasReadyActivity(true);
        } else {
          // If domain engine directly supports it, mark ready
          if (['matter', 'circuits', 'optics', 'magnetism', 'chemistry'].includes(currentDomain)) {
            setHasReadyActivity(true);
          } else {
            setHasReadyActivity(false);
          }
        }
      } catch (err) {
        console.warn('Simulation check notice:', err);
        setHasReadyActivity(['matter', 'circuits', 'optics', 'magnetism', 'chemistry'].includes(currentDomain));
      } finally {
        setLoading(false);
      }
    };

    checkSimulationReadiness();
  }, [targetConcept, activeTopicId, currentDomain]);

  const domainConfigs = {
    matter: {
      title: '🧊 Particle Kinetics & States of Matter',
      subtitle: `Concept: ${targetConcept}`,
      color: '#38BDF8'
    },
    circuits: {
      title: '⚡ Circuit Laboratory',
      subtitle: `Concept: ${targetConcept}`,
      color: '#4C7DFF'
    },
    optics: {
      title: '🔬 Ray Optics Bench',
      subtitle: `Concept: ${targetConcept}`,
      color: '#38BDF8'
    },
    chemistry: {
      title: '🧪 Chemical Kinetics Chamber',
      subtitle: `Concept: ${targetConcept}`,
      color: '#34D399'
    },
    magnetism: {
      title: '🧲 Lorentz Magnetic Field Simulator',
      subtitle: `Concept: ${targetConcept}`,
      color: '#F59E0B'
    },
    unsupported: {
      title: '🧪 Topic Learning Workshop',
      subtitle: `Concept: ${targetConcept}`,
      color: '#A855F7'
    }
  };

  const currentConfig = domainConfigs[currentDomain] || domainConfigs.matter;

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      height: 'calc(100vh - 60px)',
      background: 'var(--ob-bg-canvas, #0A0E17)',
      overflow: 'hidden'
    }}>
      {/* Top Laboratory Bar */}
      <div style={{
        height: '54px',
        background: 'var(--ob-bg-surface, #0d131f)',
        borderBottom: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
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
              color: 'var(--ob-text-secondary, #94a3b8)',
              cursor: 'pointer',
              fontSize: '0.85rem',
              fontWeight: 600,
              padding: 0
            }}
          >
            <ArrowLeft size={16} />
            <span>Books</span>
          </button>
          <span style={{ color: 'var(--ob-border-subtle, rgba(255,255,255,0.15))' }}>|</span>
          <span style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--ob-text-primary, #ffffff)' }}>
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
            {targetConcept}
          </span>
        </div>

        {/* Center: Active Topic Invariant Badge */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          background: 'rgba(255, 255, 255, 0.04)',
          border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
          borderRadius: 'var(--ob-radius-full, 9999px)',
          padding: '4px 14px',
          fontSize: '0.78rem',
          color: '#ffffff'
        }}>
          <span style={{ color: '#38bdf8', fontWeight: 800 }}>ACTIVE TOPIC:</span>
          <span style={{ fontWeight: 600 }}>{primedTopic || 'Science'}</span>
        </div>

        {/* Right: Switch to Socratic Coach */}
        <button
          onClick={() => navigate(`/learn/${targetConcept}`)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(76, 125, 255, 0.12)',
            border: '1px solid rgba(76, 125, 255, 0.35)',
            borderRadius: 'var(--ob-radius-full, 9999px)',
            color: '#38bdf8',
            cursor: 'pointer',
            padding: '5px 12px',
            fontSize: '0.78rem',
            fontWeight: 700
          }}
        >
          <BookOpen size={14} />
          <span>Socratic Coach</span>
        </button>
      </div>

      {/* Main Simulation Viewport or Honest Village Preparation Card */}
      <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
        {loading ? (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#94a3b8' }}>
            <RefreshCw size={24} className="animate-spin" />
            <span style={{ marginLeft: '10px' }}>Loading simulation engine...</span>
          </div>
        ) : !hasReadyActivity ? (
          <VillageActivityPreparingCard
            activityType="simulation"
            topicLabel={primedTopic}
            topicId={activeTopicId}
            conceptId={targetConcept}
            bookId={activeContext.bookId || 'science'}
            onReady={() => setHasReadyActivity(true)}
          />
        ) : currentDomain === 'matter' ? (
          <ParticleKineticsEngine conceptId={targetConcept} />
        ) : currentDomain === 'optics' ? (
          <RayOpticsEngine conceptId={targetConcept} />
        ) : currentDomain === 'chemistry' ? (
          <ReactionKineticsEngine conceptId={targetConcept} />
        ) : currentDomain === 'magnetism' ? (
          <LorentzFieldEngine conceptId={targetConcept} />
        ) : currentDomain === 'circuits' ? (
          <CircuitLabEngine conceptId={targetConcept} initialTargetCurrent={schema?.target_current || 0.09} />
        ) : (
          <VillageActivityPreparingCard
            activityType="simulation"
            topicLabel={primedTopic}
            topicId={activeTopicId}
            conceptId={targetConcept}
            bookId={activeContext.bookId || 'general'}
            onReady={() => setHasReadyActivity(true)}
          />
        )}
      </div>
    </div>
  );
}
