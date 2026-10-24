import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  Cpu, Activity, RefreshCw, Shield, Terminal, Play, 
  CheckCircle2, AlertTriangle, ArrowRight, Filter, 
  Clock, Flame, Layers, Network, Send, Sparkles, Map, Swords,
  Pause, PlayCircle, FastForward, CheckCircle, XCircle
} from 'lucide-react';
import { useTopic } from '../context/TopicContext';

import IsometricVillageCanvas from '../features/village_game/IsometricVillageCanvas';
import VillageHUD from '../features/village_game/VillageHUD';
import RecruitVillagerModal from '../features/village_game/RecruitVillagerModal';
import BuildingDetailModal from '../features/village_game/BuildingDetailModal';

const AGENT_ICONS = {
  governor: '🏛️',
  evidence_engine: '⚡',
  student_brain: '🧠',
  knowledge_graph: '🧬',
  diagnostic: '🎯',
  pedagogy: '🧭',
  coach: '🎙️',
  simulation: '🔬',
  hardware_bridge: '🔌',
  resource_monitor: '🛡️',
  documentation: '📑',
  qa: '🧪'
};

export default function VillageHubPage() {
  const navigate = useNavigate();
  const { activeContext } = useTopic();
  const activeTopicLabel = activeContext?.topicLabel || 'Active Topic';
  const [viewMode, setViewMode] = useState('game'); // 'game' | 'terminal'
  
  // Game State
  const [gameState, setGameState] = useState({
    resources: { level: 21, xp: 8450, xp_next_level: 10000, gold: 171260, mastery_spark: 98901, gems: 188 },
    buildings: [],
    residents: [],
    active_builders: 4,
    max_builders: 4,
    primed_topic: activeTopicLabel
  });
  const [selectedBuilding, setSelectedBuilding] = useState(null);
  const [isRecruiting, setIsRecruiting] = useState(false);
  const [harvestNotification, setHarvestNotification] = useState(null);

  // Technical OS Runtime State
  const [agents, setAgents] = useState([]);
  const [events, setEvents] = useState([]);
  const [telemetry, setTelemetry] = useState(null);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [filterType, setFilterType] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(true);

  // Production Pipeline & Jobs State
  const [activeJobs, setActiveJobs] = useState([]);
  const [completedProjects, setCompletedProjects] = useState([]);
  const [jobActionLoading, setJobActionLoading] = useState(null);

  // Dispatcher State
  const [dispatchType, setDispatchType] = useState('DIAGNOSTIC_EVALUATION_COMPLETED');
  const [dispatchSource, setDispatchSource] = useState('diagnostic');
  const [dispatchTarget, setDispatchTarget] = useState('pedagogy');
  const [dispatching, setDispatching] = useState(false);

  // Benchmark State
  const [benchmarkResult, setBenchmarkResult] = useState(null);
  const [benchmarking, setBenchmarking] = useState(false);

  const terminalEndRef = useRef(null);

  // Fetch Game State
  const fetchGameState = async () => {
    try {
      const res = await axios.get('/api/village/game/state');
      if (res.data) setGameState(res.data);
    } catch (err) {
      console.warn('Game state fetch error:', err);
    }
  };

  // Fetch OS Telemetry, Event Bus & Production Jobs
  const fetchVillageData = async () => {
    try {
      const [statusRes, eventsRes, telemRes, activeJobsRes, completedRes] = await Promise.all([
        axios.get('/api/village/status').catch(() => ({ data: {} })),
        axios.get('/api/village/events', { params: { limit: 60 } }).catch(() => ({ data: {} })),
        axios.get('/api/village/telemetry').catch(() => ({ data: null })),
        axios.get('/api/village/active-jobs').catch(() => ({ data: { active_jobs: [] } })),
        axios.get('/api/village/completed').catch(() => ({ data: { completed_projects: [] } }))
      ]);

      if (statusRes.data?.agents) setAgents(statusRes.data.agents);
      if (eventsRes.data?.events) setEvents(eventsRes.data.events);
      if (telemRes.data) setTelemetry(telemRes.data);
      if (activeJobsRes.data?.active_jobs) setActiveJobs(activeJobsRes.data.active_jobs);
      if (completedRes.data?.completed_projects) setCompletedProjects(completedRes.data.completed_projects);
    } catch (err) {
      console.warn('Village telemetry poll error:', err);
    }
  };

  const handlePrioritizeJob = async (jobId) => {
    setJobActionLoading(jobId);
    try {
      await axios.post(`/api/village/jobs/${jobId}/prioritize`);
      await fetchVillageData();
    } catch (err) {
      alert('Prioritize failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setJobActionLoading(null);
    }
  };

  const handlePauseJob = async (jobId) => {
    setJobActionLoading(jobId);
    try {
      await axios.post(`/api/village/jobs/${jobId}/pause`);
      await fetchVillageData();
    } catch (err) {
      alert('Pause failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setJobActionLoading(null);
    }
  };

  const handleResumeJob = async (jobId) => {
    setJobActionLoading(jobId);
    try {
      await axios.post(`/api/village/jobs/${jobId}/resume`);
      await fetchVillageData();
    } catch (err) {
      alert('Resume failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setJobActionLoading(null);
    }
  };

  const handleCancelJob = async (jobId) => {
    setJobActionLoading(jobId);
    try {
      await axios.post(`/api/village/jobs/${jobId}/cancel`);
      await fetchVillageData();
    } catch (err) {
      alert('Cancel failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setJobActionLoading(null);
    }
  };

  useEffect(() => {
    fetchGameState();
    fetchVillageData();
    const interval = setInterval(() => {
      if (autoRefresh) {
        fetchGameState();
        fetchVillageData();
      }
    }, 4000);
    return () => clearInterval(interval);
  }, [autoRefresh]);

  // Recuriting Villager Handler
  const handleRecruitVillager = async (villagerData) => {
    const res = await axios.post('/api/village/game/recruit', villagerData);
    fetchGameState();
    return res.data;
  };

  // Upgrade Building Handler
  const handleUpgradeBuilding = async (buildingId) => {
    const res = await axios.post('/api/village/game/upgrade', { building_id: buildingId });
    fetchGameState();
    return res.data;
  };

  // Collect Passive Sparks & Gold Handler
  const handleCollectSparks = async () => {
    try {
      const res = await axios.post('/api/village/game/collect');
      fetchGameState();
      setHarvestNotification(`+${res.data.collected_gold} Gold • +${res.data.collected_spark} Mastery Spark Harvested!`);
      setTimeout(() => setHarvestNotification(null), 3500);
    } catch (err) {
      alert('Harvest failed: ' + err.message);
    }
  };

  const handleDispatch = async (e) => {
    e.preventDefault();
    setDispatching(true);
    try {
      await axios.post('/api/village/dispatch', {
        event_type: dispatchType,
        source_agent: dispatchSource,
        target_agent: dispatchTarget,
        payload: {
          timestamp: new Date().toISOString(),
          signal_type: 'INTERACTIVE_DEV_TEST',
          concept_id: 'EC_04',
          test_message: `Interactive bus pulse fired from OneBuk OS Hub.`
        }
      });
      fetchVillageData();
    } catch (err) {
      alert('Dispatch failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setDispatching(false);
    }
  };

  const handleRunBenchmark = async () => {
    setBenchmarking(true);
    try {
      const res = await axios.post('/api/village/benchmark', {
        concept_id: 'EC_04',
        answer: 'V = I * R'
      });
      setBenchmarkResult(res.data);
      fetchVillageData();
    } catch (err) {
      alert('Benchmark failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setBenchmarking(false);
    }
  };

  const filteredEvents = events.filter(evt => {
    if (selectedAgent && evt.source_agent !== selectedAgent && evt.target_agent !== selectedAgent) {
      return false;
    }
    if (filterType && !evt.event_type.toLowerCase().includes(filterType.toLowerCase())) {
      return false;
    }
    return true;
  });

  return (
    <div style={{ padding: '1.5rem 2.5rem', maxWidth: '1480px', margin: '0 auto' }}>
      {/* CLASH OF CLANS TOP HUD */}
      <VillageHUD
        resources={gameState.resources}
        activeBuilders={gameState.active_builders}
        maxBuilders={gameState.max_builders}
        primedTopic={gameState.primed_topic}
        viewMode={viewMode}
        onToggleViewMode={() => setViewMode(viewMode === 'game' ? 'terminal' : 'game')}
        onOpenRecruit={() => setIsRecruiting(true)}
        onCollectSparks={handleCollectSparks}
        onOpenArena={() => navigate('/arena')}
        onOpenBrainMap={() => navigate('/brainmap')}
        onOpenLab={() => navigate('/lab')}
      />

      {/* FLOATING HARVEST NOTIFICATION */}
      {harvestNotification && (
        <div style={{
          position: 'fixed',
          top: '80px',
          right: '32px',
          background: 'linear-gradient(135deg, rgba(241, 196, 15, 0.95), rgba(214, 137, 16, 0.95))',
          color: '#131A28',
          fontWeight: 800,
          padding: '10px 20px',
          borderRadius: '12px',
          boxShadow: '0 8px 24px rgba(241, 196, 15, 0.5)',
          zIndex: 9999,
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          animation: 'bounce 0.5s ease'
        }}>
          <span>💰</span>
          <span>{harvestNotification}</span>
        </div>
      )}

      {/* VIEW 1: ISOMETRIC 2.5D VILLAGE GAME (DEFAULT) */}
      {viewMode === 'game' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <IsometricVillageCanvas
            buildings={gameState.buildings}
            residents={gameState.residents}
            onSelectBuilding={(b) => setSelectedBuilding(b)}
            onCollectSpark={handleCollectSparks}
          />

          {/* Quick Village Stats Bar */}
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            background: 'var(--ob-bg-card)',
            border: '1px solid var(--ob-border-subtle)',
            borderRadius: '12px',
            padding: '12px 20px',
            fontSize: '0.85rem',
            color: 'var(--ob-text-secondary)',
            flexWrap: 'wrap',
            gap: '12px'
          }}>
            <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
              <span>🏰 Buildings Active: <strong style={{ color: '#F2F5FA' }}>{gameState.buildings.length}</strong></span>
              <span>👥 Villagers Wandering: <strong style={{ color: '#4C7DFF' }}>{gameState.residents.length}</strong></span>
              <span>⭐ Village Fortress: <strong style={{ color: '#F1C40F' }}>Level {gameState.resources?.level || 21}</strong></span>
            </div>
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <span>💡 Click any building on the map to inspect, assign villagers, or upgrade facilities!</span>
            </div>
          </div>
        </div>
      )}

      {/* VIEW 2: TECHNICAL OS TERMINAL & EVENT BUS */}
      {viewMode === 'terminal' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
          {/* Hardware & Edge Telemetry Bar */}
          {telemetry && (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: '1rem'
            }}>
              <div style={{
                background: 'var(--ob-bg-card)',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '12px',
                padding: '1.2rem',
                display: 'flex',
                alignItems: 'center',
                gap: '1rem'
              }}>
                <div style={{ background: 'rgba(76, 125, 255, 0.15)', padding: '12px', borderRadius: '10px', color: 'var(--ob-accent-primary)' }}>
                  <Cpu size={24} />
                </div>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>CPU Usage</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: telemetry.cpu_percent > 80 ? '#ff5c5c' : 'var(--ob-text-primary)' }}>
                    {telemetry.cpu_percent}%
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)' }}>Host Process Cores</div>
                </div>
              </div>

              <div style={{
                background: 'var(--ob-bg-card)',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '12px',
                padding: '1.2rem',
                display: 'flex',
                alignItems: 'center',
                gap: '1rem'
              }}>
                <div style={{ background: 'rgba(46, 204, 113, 0.15)', padding: '12px', borderRadius: '10px', color: 'var(--ob-status-success)' }}>
                  <Activity size={24} />
                </div>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>Memory (RAM)</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
                    {(telemetry.ram_used_mb / 1024).toFixed(1)} <span style={{ fontSize: '0.9rem', fontWeight: 500 }}>/ {(telemetry.ram_total_mb / 1024).toFixed(1)} GB</span>
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)' }}>{telemetry.ram_percent}% Allocated</div>
                </div>
              </div>

              <div style={{
                background: 'var(--ob-bg-card)',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '12px',
                padding: '1.2rem',
                display: 'flex',
                alignItems: 'center',
                gap: '1rem'
              }}>
                <div style={{ 
                  background: telemetry.thermal_state === 'CRITICAL' ? 'rgba(255, 92, 92, 0.15)' : telemetry.thermal_state === 'THROTTLED' ? 'rgba(255, 176, 32, 0.15)' : 'rgba(46, 204, 113, 0.15)', 
                  padding: '12px', 
                  borderRadius: '10px', 
                  color: telemetry.thermal_state === 'CRITICAL' ? '#ff5c5c' : telemetry.thermal_state === 'THROTTLED' ? 'var(--ob-accent-warm)' : 'var(--ob-status-success)' 
                }}>
                  <Flame size={24} />
                </div>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>SoC Thermal Guard</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
                    {telemetry.temperature_c}°C
                  </div>
                  <div style={{ 
                    fontSize: '0.72rem', 
                    fontWeight: 700,
                    color: telemetry.thermal_state === 'CRITICAL' ? '#ff5c5c' : telemetry.thermal_state === 'THROTTLED' ? 'var(--ob-accent-warm)' : 'var(--ob-status-success)' 
                  }}>
                    ● {telemetry.thermal_state} ({telemetry.is_pi ? 'Raspberry Pi' : 'Desktop'})
                  </div>
                </div>
              </div>

              <div style={{
                background: 'var(--ob-bg-card)',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '12px',
                padding: '1.2rem',
                display: 'flex',
                alignItems: 'center',
                gap: '1rem'
              }}>
                <div style={{ background: 'rgba(155, 89, 182, 0.15)', padding: '12px', borderRadius: '10px', color: '#9b59b6' }}>
                  <Clock size={24} />
                </div>
                <div>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>Village Uptime</div>
                  <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
                    {Math.floor(telemetry.uptime_seconds / 60)}m {Math.floor(telemetry.uptime_seconds % 60)}s
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)' }}>500 Circular Event Trace</div>
                </div>
              </div>
            </div>
          )}

          {/* Benchmark Banner */}
          {benchmarkResult && (
            <div style={{
              background: 'linear-gradient(135deg, rgba(46, 204, 113, 0.1) 0%, rgba(76, 125, 255, 0.1) 100%)',
              border: '1px solid var(--ob-status-success)',
              borderRadius: '14px',
              padding: '1.5rem 2rem',
              position: 'relative'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <CheckCircle2 size={24} color="#2ECC71" />
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.2rem', color: 'var(--ob-text-primary)' }}>
                      Deterministic Cognitive Cycle Benchmark Complete
                    </h3>
                    <span style={{ fontSize: '0.82rem', color: 'var(--ob-text-secondary)' }}>
                      Total Latency: <strong>{benchmarkResult.total_latency_ms} ms</strong> • Edge Budget: <strong>15.0 ms</strong> (Compliance: 100%, Headroom: <strong>{benchmarkResult.headroom_pct}%</strong>)
                    </span>
                  </div>
                </div>
                <button
                  onClick={() => setBenchmarkResult(null)}
                  style={{ background: 'transparent', border: 'none', color: 'var(--ob-text-secondary)', cursor: 'pointer', fontSize: '1rem' }}
                >
                  ✕
                </button>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '10px' }}>
                {Object.entries(benchmarkResult.stages || {}).map(([stage, latency]) => (
                  <div key={stage} style={{ background: '#0A0E17', padding: '10px', borderRadius: '8px', border: '1px solid var(--ob-border-subtle)' }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--ob-text-secondary)', textTransform: 'capitalize' }}>
                      {stage.replace('_', ' ')}
                    </div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--ob-accent-primary)' }}>
                      {latency} ms
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 12-Agent Grid */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h3 style={{ margin: 0, fontSize: '1.25rem', color: 'var(--ob-text-primary)' }}>
                Active Village Agents ({agents.length})
              </h3>
              <button
                onClick={handleRunBenchmark}
                disabled={benchmarking}
                style={{
                  padding: '8px 16px',
                  background: 'var(--ob-accent-primary)',
                  color: '#fff',
                  border: 'none',
                  borderRadius: '8px',
                  fontSize: '0.82rem',
                  fontWeight: 700,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Play size={13} />
                <span>{benchmarking ? 'Running...' : 'Run Cognitive Benchmark'}</span>
              </button>
            </div>

            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(310px, 1fr))',
              gap: '1rem'
            }}>
              {agents.map((agent) => {
                const isSelected = selectedAgent === agent.id;
                return (
                  <div
                    key={agent.id}
                    onClick={() => setSelectedAgent(isSelected ? null : agent.id)}
                    style={{
                      background: isSelected ? 'rgba(76, 125, 255, 0.08)' : 'var(--ob-bg-card)',
                      border: isSelected ? '2px solid var(--ob-accent-primary)' : '1px solid var(--ob-border-subtle)',
                      borderRadius: '12px',
                      padding: '1.2rem',
                      cursor: 'pointer',
                      transition: 'all 0.2s',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '0.8rem'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <div style={{
                          fontSize: '1.6rem',
                          width: '40px',
                          height: '40px',
                          background: 'rgba(255, 255, 255, 0.04)',
                          borderRadius: '10px',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          border: `1px solid ${agent.color}40`
                        }}>
                          {AGENT_ICONS[agent.id] || '🤖'}
                        </div>
                        <div>
                          <h4 style={{ margin: '0 0 2px 0', fontSize: '0.98rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                            {agent.name}
                          </h4>
                          <div style={{ fontSize: '0.76rem', color: agent.color, fontWeight: 600 }}>
                            {agent.role}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                        <span style={{
                          display: 'inline-block',
                          width: '8px',
                          height: '8px',
                          borderRadius: '50%',
                          background: agent.status === 'ACTIVE' ? 'var(--ob-status-success)' : '#ff5c5c',
                          boxShadow: agent.status === 'ACTIVE' ? '0 0 8px #2ecc71' : 'none'
                        }} />
                        <span style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)', fontWeight: 600 }}>
                          {agent.status}
                        </span>
                      </div>
                    </div>

                    <p style={{
                      margin: 0,
                      fontSize: '0.82rem',
                      color: 'var(--ob-text-secondary)',
                      lineHeight: 1.45,
                      minHeight: '48px'
                    }}>
                      {agent.description}
                    </p>

                    <div style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      background: 'rgba(0, 0, 0, 0.25)',
                      padding: '6px 10px',
                      borderRadius: '6px',
                      fontSize: '0.75rem',
                      color: 'var(--ob-text-secondary)'
                    }}>
                      <span>Mem: <strong>{agent.memory_mb} MB</strong></span>
                      <span>Latency: <strong>{agent.latency_ms} ms</strong></span>
                      <span>Events: <strong style={{ color: 'var(--ob-accent-primary)' }}>{agent.total_events_processed}</strong></span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Village Autonomous Production Pipeline & Job Queue */}
          <div style={{
            background: 'var(--ob-bg-card)',
            border: '1px solid var(--ob-border-subtle)',
            borderRadius: '14px',
            padding: '1.5rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.25rem'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <div style={{
                  background: 'rgba(243, 156, 18, 0.15)',
                  padding: '8px',
                  borderRadius: '10px',
                  color: '#F39C12'
                }}>
                  <Layers size={22} />
                </div>
                <div>
                  <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--ob-text-primary)' }}>
                    Autonomous Production Pipeline & Job Queue
                  </h3>
                  <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)' }}>
                    Bounded P0–P4 Priority Queue • Throttled during active student chat • Offline Edge Synthesis
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => fetchVillageData()}
                  style={{
                    padding: '6px 12px',
                    background: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid var(--ob-border-subtle)',
                    borderRadius: '8px',
                    color: 'var(--ob-text-secondary)',
                    fontSize: '0.78rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px'
                  }}
                >
                  <RefreshCw size={13} />
                  <span>Refresh Queue</span>
                </button>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.2rem' }}>
              {/* Left Column: Active / Queued Jobs */}
              <div style={{
                background: '#0A0E17',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '10px',
                padding: '1rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.75rem'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                    Active & Queued Tasks ({activeJobs.length})
                  </span>
                  <span style={{ fontSize: '0.72rem', color: '#8B96AB' }}>P0 (Urgent) → P4 (Idle Background)</span>
                </div>

                {activeJobs.length === 0 ? (
                  <div style={{
                    padding: '2rem 1rem',
                    textAlign: 'center',
                    color: 'var(--ob-text-secondary)',
                    fontSize: '0.82rem',
                    border: '1px dashed rgba(255,255,255,0.08)',
                    borderRadius: '8px'
                  }}>
                    ✨ All queues idle. Pre-synthesized activities ready for active topics.
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '340px', overflowY: 'auto' }}>
                    {activeJobs.map((job) => {
                      const isPaused = job.status === 'PAUSED';
                      const isLoading = jobActionLoading === job.job_id;
                      const priorityColor = job.priority === 0 ? '#ff5c5c' : job.priority === 1 ? '#F39C12' : '#4C7DFF';

                      return (
                        <div
                          key={job.job_id}
                          style={{
                            background: 'rgba(255, 255, 255, 0.02)',
                            border: `1px solid ${job.priority === 0 ? 'rgba(255, 92, 92, 0.4)' : 'rgba(255, 255, 255, 0.06)'}`,
                            borderRadius: '8px',
                            padding: '10px 12px',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '6px'
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                              <span style={{
                                background: `${priorityColor}25`,
                                color: priorityColor,
                                padding: '2px 6px',
                                borderRadius: '4px',
                                fontSize: '0.7rem',
                                fontWeight: 800
                              }}>
                                P{job.priority}
                              </span>
                              <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#F2F5FA' }}>
                                {job.activity_type || 'ACTIVITY'}
                              </span>
                              <span style={{ fontSize: '0.75rem', color: '#8B96AB' }}>
                                • {job.concept_id}
                              </span>
                            </div>

                            <span style={{
                              fontSize: '0.7rem',
                              fontWeight: 700,
                              color: isPaused ? '#F39C12' : job.status === 'GENERATING' ? '#4C7DFF' : '#2ECC71'
                            }}>
                              ● {job.status}
                            </span>
                          </div>

                          <div style={{ fontSize: '0.75rem', color: '#8B96AB' }}>
                            Topic: {job.topic_id || 'Curriculum'}
                          </div>

                          {/* Real-time job controls */}
                          <div style={{ display: 'flex', gap: '6px', marginTop: '4px', justifyContent: 'flex-end' }}>
                            {job.priority > 0 && (
                              <button
                                onClick={() => handlePrioritizeJob(job.job_id)}
                                disabled={isLoading}
                                title="Elevate to P0 (Immediate Execution)"
                                style={{
                                  background: 'rgba(255, 92, 92, 0.15)',
                                  border: '1px solid rgba(255, 92, 92, 0.35)',
                                  color: '#ff5c5c',
                                  borderRadius: '5px',
                                  padding: '3px 8px',
                                  fontSize: '0.7rem',
                                  fontWeight: 700,
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <FastForward size={11} />
                                <span>P0 Top</span>
                              </button>
                            )}

                            {isPaused ? (
                              <button
                                onClick={() => handleResumeJob(job.job_id)}
                                disabled={isLoading}
                                style={{
                                  background: 'rgba(46, 204, 113, 0.15)',
                                  border: '1px solid rgba(46, 204, 113, 0.35)',
                                  color: '#2ECC71',
                                  borderRadius: '5px',
                                  padding: '3px 8px',
                                  fontSize: '0.7rem',
                                  fontWeight: 700,
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <PlayCircle size={11} />
                                <span>Resume</span>
                              </button>
                            ) : (
                              <button
                                onClick={() => handlePauseJob(job.job_id)}
                                disabled={isLoading}
                                style={{
                                  background: 'rgba(243, 156, 18, 0.15)',
                                  border: '1px solid rgba(243, 156, 18, 0.35)',
                                  color: '#F39C12',
                                  borderRadius: '5px',
                                  padding: '3px 8px',
                                  fontSize: '0.7rem',
                                  fontWeight: 700,
                                  cursor: 'pointer',
                                  display: 'flex',
                                  alignItems: 'center',
                                  gap: '4px'
                                }}
                              >
                                <Pause size={11} />
                                <span>Pause</span>
                              </button>
                            )}

                            <button
                              onClick={() => handleCancelJob(job.job_id)}
                              disabled={isLoading}
                              style={{
                                background: 'rgba(255, 255, 255, 0.05)',
                                border: '1px solid var(--ob-border-subtle)',
                                color: 'var(--ob-text-secondary)',
                                borderRadius: '5px',
                                padding: '3px 8px',
                                fontSize: '0.7rem',
                                cursor: 'pointer'
                              }}
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* Right Column: Completed Production Projects */}
              <div style={{
                background: '#0A0E17',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '10px',
                padding: '1rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '0.75rem'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                    Completed Artifacts ({completedProjects.length})
                  </span>
                  <span style={{ fontSize: '0.72rem', color: '#2ECC71' }}>● Validated by Gate</span>
                </div>

                {completedProjects.length === 0 ? (
                  <div style={{
                    padding: '2rem 1rem',
                    textAlign: 'center',
                    color: 'var(--ob-text-secondary)',
                    fontSize: '0.82rem',
                    border: '1px dashed rgba(255,255,255,0.08)',
                    borderRadius: '8px'
                  }}>
                    No standalone project artifacts generated in this session yet.
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '340px', overflowY: 'auto' }}>
                    {completedProjects.map((proj, idx) => (
                      <div
                        key={proj.activity_id || idx}
                        style={{
                          background: 'rgba(255, 255, 255, 0.02)',
                          border: '1px solid rgba(46, 204, 113, 0.25)',
                          borderRadius: '8px',
                          padding: '10px 12px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center'
                        }}
                      >
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                            <CheckCircle size={13} color="#2ECC71" />
                            <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#F2F5FA' }}>
                              {proj.activity_type || 'Activity'}
                            </span>
                            <span style={{ fontSize: '0.75rem', color: '#8B96AB' }}>
                              • {proj.concept_id}
                            </span>
                          </div>
                          <div style={{ fontSize: '0.72rem', color: '#8B96AB', marginTop: '2px' }}>
                            ID: {proj.activity_id ? proj.activity_id.slice(0, 16) : 'ACT_DONE'}...
                          </div>
                        </div>

                        <button
                          onClick={() => {
                            if (proj.activity_type === 'SIMULATION') navigate(`/lab/${proj.concept_id}`);
                            else if (proj.activity_type === 'QUIZ') navigate(`/arena/battle/${proj.concept_id}`);
                            else navigate('/games');
                          }}
                          style={{
                            background: 'rgba(76, 125, 255, 0.15)',
                            border: '1px solid rgba(76, 125, 255, 0.35)',
                            color: 'var(--ob-accent-primary)',
                            borderRadius: '6px',
                            padding: '4px 10px',
                            fontSize: '0.72rem',
                            fontWeight: 700,
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '4px'
                          }}
                        >
                          <span>Launch</span>
                          <ArrowRight size={11} />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Event Bus Terminal & Dispatcher */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: '2fr 1fr',
            gap: '1.5rem',
            alignItems: 'start'
          }}>
            {/* Terminal */}
            <div style={{
              background: '#0A0E17',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: '14px',
              overflow: 'hidden',
              display: 'flex',
              flexDirection: 'column',
              height: '520px'
            }}>
              <div style={{
                background: '#131A28',
                padding: '10px 16px',
                borderBottom: '1px solid var(--ob-border-subtle)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Terminal size={16} color="var(--ob-accent-primary)" />
                  <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                    Village Event Bus Trace ({filteredEvents.length} events)
                  </span>
                  {selectedAgent && (
                    <span style={{
                      background: 'rgba(76, 125, 255, 0.2)',
                      color: 'var(--ob-accent-primary)',
                      fontSize: '0.72rem',
                      padding: '2px 8px',
                      borderRadius: '10px'
                    }}>
                      Filtered: {selectedAgent}
                    </span>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <input
                    type="text"
                    placeholder="Filter events..."
                    value={filterType}
                    onChange={(e) => setFilterType(e.target.value)}
                    style={{
                      background: '#0A0E17',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '6px',
                      padding: '4px 8px',
                      fontSize: '0.75rem',
                      color: 'var(--ob-text-primary)',
                      width: '130px'
                    }}
                  />
                  {selectedAgent && (
                    <button
                      onClick={() => setSelectedAgent(null)}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--ob-text-secondary)',
                        fontSize: '0.75rem',
                        cursor: 'pointer'
                      }}
                    >
                      Clear
                    </button>
                  )}
                </div>
              </div>

              <div style={{
                padding: '1rem',
                overflowY: 'auto',
                flex: 1,
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
                fontFamily: 'monospace',
                fontSize: '0.8rem'
              }}>
                {filteredEvents.length === 0 ? (
                  <div style={{ color: 'var(--ob-text-secondary)', textAlign: 'center', padding: '2rem' }}>
                    No events recorded matching criteria.
                  </div>
                ) : (
                  filteredEvents.slice().reverse().map((evt) => (
                    <div
                      key={evt.event_id}
                      style={{
                        background: 'rgba(255, 255, 255, 0.02)',
                        border: '1px solid rgba(255, 255, 255, 0.05)',
                        borderRadius: '6px',
                        padding: '8px 12px',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '4px'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <span style={{ color: '#8B96AB', fontSize: '0.72rem' }}>
                            {evt.timestamp.slice(11, 19)}
                          </span>
                          <span style={{
                            background: 'rgba(76, 125, 255, 0.2)',
                            color: 'var(--ob-accent-primary)',
                            padding: '1px 6px',
                            borderRadius: '4px',
                            fontSize: '0.72rem',
                            fontWeight: 700
                          }}>
                            {evt.event_type}
                          </span>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.74rem' }}>
                          <span style={{ color: '#2ECC71', fontWeight: 600 }}>{evt.source_agent}</span>
                          <span style={{ color: '#8B96AB' }}>➔</span>
                          <span style={{ color: '#F39C12', fontWeight: 600 }}>{evt.target_agent || 'all'}</span>
                          <span style={{ color: '#8B96AB' }}>({evt.latency_ms} ms)</span>
                        </div>
                      </div>

                      {evt.payload && Object.keys(evt.payload).length > 0 && (
                        <div style={{
                          background: 'rgba(0, 0, 0, 0.4)',
                          padding: '4px 8px',
                          borderRadius: '4px',
                          fontSize: '0.72rem',
                          color: '#a0aec0',
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis'
                        }}>
                          {JSON.stringify(evt.payload)}
                        </div>
                      )}
                    </div>
                  ))
                )}
                <div ref={terminalEndRef} />
              </div>
            </div>

            {/* Event Dispatcher */}
            <div style={{
              background: 'var(--ob-bg-card)',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: '14px',
              padding: '1.5rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '1.2rem'
            }}>
              <div>
                <h4 style={{ margin: '0 0 4px 0', fontSize: '1.05rem', color: 'var(--ob-text-primary)' }}>
                  Interactive Event Dispatcher
                </h4>
                <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--ob-text-secondary)' }}>
                  Inject custom signals into the live Village event bus to test inter-agent reactions.
                </p>
              </div>

              <form onSubmit={handleDispatch} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                    Event Type
                  </label>
                  <select
                    value={dispatchType}
                    onChange={(e) => setDispatchType(e.target.value)}
                    style={{
                      width: '100%',
                      background: '#0A0E17',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      padding: '8px 10px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.85rem'
                    }}
                  >
                    <option value="DIAGNOSTIC_EVALUATION_COMPLETED">DIAGNOSTIC_EVALUATION_COMPLETED</option>
                    <option value="EVIDENCE_SIGNAL_INGESTED">EVIDENCE_SIGNAL_INGESTED</option>
                    <option value="MASTERY_STATE_UPDATED">MASTERY_STATE_UPDATED</option>
                    <option value="CIRCUIT_SOLVER_TASK">CIRCUIT_SOLVER_TASK</option>
                    <option value="PREREQUISITE_UNLOCK_CHECK">PREREQUISITE_UNLOCK_CHECK</option>
                    <option value="THERMAL_THROTTLE_ALERT">THERMAL_THROTTLE_ALERT</option>
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                    Source Agent
                  </label>
                  <select
                    value={dispatchSource}
                    onChange={(e) => setDispatchSource(e.target.value)}
                    style={{
                      width: '100%',
                      background: '#0A0E17',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      padding: '8px 10px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.85rem'
                    }}
                  >
                    {agents.map(a => (
                      <option key={a.id} value={a.id}>{a.name} ({a.role})</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.78rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                    Target Agent
                  </label>
                  <select
                    value={dispatchTarget}
                    onChange={(e) => setDispatchTarget(e.target.value)}
                    style={{
                      width: '100%',
                      background: '#0A0E17',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      padding: '8px 10px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.85rem'
                    }}
                  >
                    <option value="all">Broadcast (All Agents)</option>
                    {agents.map(a => (
                      <option key={a.id} value={a.id}>{a.name}</option>
                    ))}
                  </select>
                </div>

                <button
                  type="submit"
                  disabled={dispatching}
                  style={{
                    padding: '10px',
                    background: 'var(--ob-accent-primary)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '8px',
                    fontWeight: 700,
                    fontSize: '0.85rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    marginTop: '0.5rem'
                  }}
                >
                  <Send size={14} />
                  <span>{dispatching ? 'Broadcasting...' : 'Fire Event Pulse'}</span>
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 1: RECRUIT NEW VILLAGER */}
      {isRecruiting && (
        <RecruitVillagerModal
          buildings={gameState.buildings}
          onClose={() => setIsRecruiting(false)}
          onRecruit={handleRecruitVillager}
        />
      )}

      {/* MODAL 2: BUILDING DETAIL & UPGRADE */}
      {selectedBuilding && (
        <BuildingDetailModal
          building={selectedBuilding}
          residents={gameState.residents}
          resources={gameState.resources}
          onClose={() => setSelectedBuilding(null)}
          onUpgrade={handleUpgradeBuilding}
        />
      )}
    </div>
  );
}
