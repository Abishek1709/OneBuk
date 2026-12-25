import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  Users, ListChecks, Wrench, Terminal, Map as MapIcon,
  Play, RefreshCw, ArrowRight, Zap, Send
} from 'lucide-react';
import { useTopic } from '../context/TopicContext';

import IsometricVillageCanvas from '../features/village_game/IsometricVillageCanvas';
import VillageHUD from '../features/village_game/VillageHUD';
import RecruitVillagerModal from '../features/village_game/RecruitVillagerModal';
import BuildingDetailModal from '../features/village_game/BuildingDetailModal';

// Daylight Paper (Oat & Sage) — Long-Session OS Palette
const OS = {
  bg: '#F4F2EC',
  sidebar: '#EAE7DF',
  card: '#FAF9F5',
  border: '#DDD8CE',
  inputBg: '#FFFFFF',
  inputBorder: '#CCC6BA',
  text: '#22252A',
  muted: '#5C626B',
  subtle: '#828891',
  accent: '#3B6E5C',
  accentText: '#FAF9F5',
  activeDot: '#2E7D5B',
  warnDot: '#B45309',
  errDot: '#B91C1C'
};

const AGENT_META = {
  governor: {
    fn: 'coordinate_intervention',
    fields: [
      { key: 'concept_id', label: 'Concept ID', type: 'text' },
      { key: 'intent', label: 'Intent', type: 'select', options: ['CONFUSION', 'MISCONCEPTION', 'SIMULATION_REQUEST', 'TEST_REQUEST', 'PRACTICE_REQUEST'] },
      { key: 'message', label: 'Request', type: 'text', defaultValue: 'I do not understand how current flows here' }
    ]
  },
  pedagogy: {
    fn: 'evaluate_pedagogical_safety',
    fields: [
      { key: 'concept_id', label: 'Concept ID', type: 'text' },
      { key: 'student_answer', label: 'Student Input', type: 'text', defaultValue: 'Just give me the final answer' },
      { key: 'is_test_active', label: 'Test Mode Active', type: 'boolean', defaultValue: false }
    ]
  },
  documentation: {
    fn: 'retrieve_grounded_material',
    fields: [
      { key: 'book_id', label: 'Book ID', type: 'text' },
      { key: 'topic_id', label: 'Topic ID', type: 'text' },
      { key: 'query', label: 'Query', type: 'text', defaultValue: 'Ohm law resistance' }
    ]
  },
  student_brain: {
    fn: 'inspect_mastery',
    fields: [
      { key: 'student_id', label: 'Student ID', type: 'number', defaultValue: 1 },
      { key: 'concept_id', label: 'Concept ID', type: 'text' }
    ]
  },
  simulation: {
    fn: 'prepare_circuit_simulation',
    fields: [
      { key: 'concept_id', label: 'Concept ID', type: 'text' },
      { key: 'target_voltage', label: 'Voltage (V)', type: 'number', defaultValue: 9.0 }
    ]
  },
  qa: {
    fn: 'award_verified_learning_reward',
    fields: [
      { key: 'student_id', label: 'Student ID', type: 'number', defaultValue: 1 },
      { key: 'concept_id', label: 'Concept ID', type: 'text' },
      { key: 'evidence_strength', label: 'Evidence (0–1)', type: 'number', defaultValue: 0.85 }
    ]
  },
  diagnostic: {
    fn: 'analyze_learning_gap',
    fields: [
      { key: 'student_id', label: 'Student ID', type: 'number', defaultValue: 1 },
      { key: 'concept_id', label: 'Concept ID', type: 'text' }
    ]
  },
  coach: {
    fn: 'check_fatigue_and_wellness',
    fields: [
      { key: 'session_turn_count', label: 'Session Turns', type: 'number', defaultValue: 6 },
      { key: 'elapsed_minutes', label: 'Elapsed Minutes', type: 'number', defaultValue: 12 }
    ]
  },
  evidence_engine: {
    fn: 'generate_parent_digest',
    fields: [
      { key: 'student_id', label: 'Student ID', type: 'number', defaultValue: 1 }
    ]
  },
  knowledge_graph: {
    fn: 'get_next_topic_objective',
    fields: [
      { key: 'book_id', label: 'Book ID', type: 'text' },
      { key: 'topic_id', label: 'Topic ID', type: 'text' },
      { key: 'concept_id', label: 'Concept ID', type: 'text' }
    ]
  },
  hardware_bridge: {
    fn: 'ensure_activity_ready',
    fields: [
      { key: 'book_id', label: 'Book ID', type: 'text' },
      { key: 'topic_id', label: 'Topic ID', type: 'text' },
      { key: 'concept_id', label: 'Concept ID', type: 'text' },
      { key: 'activity_type', label: 'Activity Type', type: 'select', options: ['SIMULATION', 'QUIZ', 'GAME', 'CHALLENGE', 'EXPERIMENT'] }
    ]
  },
  resource_monitor: {
    fn: 'check_hardware_budget',
    fields: []
  }
};

const statusColor = (status) => {
  const s = (status || 'IDLE').toUpperCase();
  if (['ACTIVE', 'WORKING', 'TASK_COMPLETED', 'COMPLETED', 'ACTIVITY_REGISTERED', 'READY', 'NOMINAL'].includes(s)) {
    return OS.activeDot;
  }
  if (['THROTTLED', 'PAUSED', 'PENDING', 'GENERATING'].includes(s)) {
    return OS.warnDot;
  }
  if (['FAILED', 'ERROR', 'TASK_FAILED', 'CRITICAL'].includes(s)) {
    return OS.errDot;
  }
  return OS.subtle;
};

function formatValue(val) {
  if (val === null || val === undefined) return '—';
  if (typeof val === 'boolean') return val ? 'Yes' : 'No';
  if (Array.isArray(val)) return val.length === 0 ? 'None' : val.map((v) => (typeof v === 'object' ? JSON.stringify(v) : String(v))).join(', ');
  if (typeof val === 'object') return JSON.stringify(val);
  return String(val);
}

export default function VillageHubPage() {
  const navigate = useNavigate();
  const { activeContext } = useTopic();
  const activeTopicLabel = activeContext?.topicLabel || 'Electric Circuits';
  const activeTopicId = activeContext?.topicId || 'ncert_physics_class10_electricity';
  const activeConceptId = activeContext?.activeConceptId || 'EC_04';
  const activeBookId = String(activeContext?.bookId || '1');
  const activeStudentId = activeContext?.studentId || 1;

  const [activeView, setActiveView] = useState('council'); // 'council' | 'tasks' | 'factory' | 'bus' | 'map'
  const [autoRefresh, setAutoRefresh] = useState(true);

  const [councilAgents, setCouncilAgents] = useState([]);
  const [councilTasks, setCouncilTasks] = useState([]);
  const [selectedAgentId, setSelectedAgentId] = useState('governor');
  const [agentParams, setAgentParams] = useState({});
  const [invokeLoading, setInvokeLoading] = useState(false);
  const [invokeResult, setInvokeResult] = useState(null);

  const [events, setEvents] = useState([]);
  const [telemetry, setTelemetry] = useState(null);
  const [filterAgent, setFilterAgent] = useState('');
  const [filterType, setFilterType] = useState('');
  const [dispatchType, setDispatchType] = useState('DIAGNOSTIC_EVALUATION_COMPLETED');
  const [dispatchSource, setDispatchSource] = useState('diagnostic');
  const [dispatchTarget, setDispatchTarget] = useState('pedagogy');
  const [dispatching, setDispatching] = useState(false);
  const [benchmarkResult, setBenchmarkResult] = useState(null);
  const [benchmarking, setBenchmarking] = useState(false);

  const [activeJobs, setActiveJobs] = useState([]);
  const [completedProjects, setCompletedProjects] = useState([]);
  const [jobActionLoading, setJobActionLoading] = useState(null);
  const [newReqType, setNewReqType] = useState('SIMULATION');
  const [newReqConcept, setNewReqConcept] = useState(activeConceptId);
  const [newReqPriority, setNewReqPriority] = useState(1);
  const [creatingJob, setCreatingJob] = useState(false);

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

  useEffect(() => {
    const meta = AGENT_META[selectedAgentId] || { fields: [] };
    const defaults = {};
    meta.fields.forEach((f) => {
      if (f.key === 'concept_id') defaults.concept_id = activeConceptId;
      else if (f.key === 'topic_id') defaults.topic_id = activeTopicId;
      else if (f.key === 'book_id') defaults.book_id = activeBookId;
      else if (f.key === 'student_id') defaults.student_id = activeStudentId;
      else if (f.defaultValue !== undefined) defaults[f.key] = f.defaultValue;
      else if (f.options) defaults[f.key] = f.options[0];
    });
    setAgentParams(defaults);
    setInvokeResult(null);
  }, [selectedAgentId, activeConceptId, activeTopicId, activeBookId, activeStudentId]);

  useEffect(() => {
    setNewReqConcept(activeConceptId);
  }, [activeConceptId]);

  const fetchAllData = useCallback(async () => {
    try {
      const [
        councilRes,
        tasksRes,
        eventsRes,
        telemRes,
        activeJobsRes,
        completedRes,
        gameRes
      ] = await Promise.all([
        axios.get('/api/village/council/agents').catch(() => ({ data: { agents: [] } })),
        axios.get('/api/village/council/tasks', { params: { limit: 25 } }).catch(() => ({ data: { tasks: [] } })),
        axios.get('/api/village/events', { params: { limit: 60 } }).catch(() => ({ data: { events: [] } })),
        axios.get('/api/village/telemetry').catch(() => ({ data: null })),
        axios.get('/api/village/active-jobs').catch(() => ({ data: { active_jobs: [] } })),
        axios.get('/api/village/completed').catch(() => ({ data: { completed_projects: [] } })),
        axios.get('/api/village/game/state').catch(() => ({ data: null }))
      ]);

      if (councilRes.data?.agents) setCouncilAgents(councilRes.data.agents);
      if (tasksRes.data?.tasks) setCouncilTasks(tasksRes.data.tasks);
      if (eventsRes.data?.events) setEvents(eventsRes.data.events);
      if (telemRes.data) setTelemetry(telemRes.data);
      if (activeJobsRes.data?.active_jobs) setActiveJobs(activeJobsRes.data.active_jobs);
      if (completedRes.data?.completed_projects) setCompletedProjects(completedRes.data.completed_projects);
      if (gameRes.data) setGameState(gameRes.data);
    } catch (err) {
      console.warn('Village fetch error:', err);
    }
  }, []);

  useEffect(() => {
    fetchAllData();
    if (!autoRefresh) return;
    const id = setInterval(fetchAllData, 4000);
    return () => clearInterval(id);
  }, [fetchAllData, autoRefresh]);

  const handleInvokeAgent = async (e) => {
    if (e) e.preventDefault();
    setInvokeLoading(true);
    try {
      const res = await axios.post('/api/village/council/invoke', {
        agent_id: selectedAgentId,
        params: agentParams
      });
      setInvokeResult(res.data);
      await fetchAllData();
    } catch (err) {
      setInvokeResult({ status: 'error', error: err.response?.data?.detail || err.message });
    } finally {
      setInvokeLoading(false);
    }
  };

  const handleRequestActivity = async (e) => {
    e.preventDefault();
    setCreatingJob(true);
    try {
      await axios.post('/api/village/request', {
        book_id: activeBookId,
        topic_id: activeTopicId,
        concept_id: newReqConcept || activeConceptId,
        activity_type: newReqType,
        priority: Number(newReqPriority)
      });
      await fetchAllData();
    } catch (err) {
      alert('Failed to queue activity: ' + (err.response?.data?.detail || err.message));
    } finally {
      setCreatingJob(false);
    }
  };

  const handleJobAction = async (jobId, action) => {
    setJobActionLoading(jobId);
    try {
      await axios.post(`/api/village/jobs/${jobId}/${action}`);
      await fetchAllData();
    } catch (err) {
      alert(`Job ${action} failed: ` + (err.response?.data?.detail || err.message));
    } finally {
      setJobActionLoading(null);
    }
  };

  const handleDispatchEvent = async (e) => {
    e.preventDefault();
    setDispatching(true);
    try {
      await axios.post('/api/village/dispatch', {
        event_type: dispatchType,
        source_agent: dispatchSource,
        target_agent: dispatchTarget,
        payload: { concept_id: activeConceptId, student_id: activeStudentId, manual: true }
      });
      await fetchAllData();
    } catch (err) {
      console.error('Dispatch error:', err);
    } finally {
      setDispatching(false);
    }
  };

  const handleRunBenchmark = async () => {
    setBenchmarking(true);
    try {
      const res = await axios.post('/api/village/benchmark', {
        concept_id: activeConceptId,
        answer: 'V = I * R'
      });
      setBenchmarkResult(res.data);
      await fetchAllData();
    } catch (err) {
      console.error('Benchmark error:', err);
    } finally {
      setBenchmarking(false);
    }
  };

  const handleRecruitVillager = async (villagerData) => {
    const res = await axios.post('/api/village/game/recruit', villagerData);
    if (res.data?.status === 'success') await fetchAllData();
  };

  const handleUpgradeBuilding = async (buildingId) => {
    const res = await axios.post('/api/village/game/upgrade', { building_id: buildingId });
    if (res.data?.status === 'success') {
      await fetchAllData();
      setSelectedBuilding(null);
    }
  };

  const handleCollectSparks = async () => {
    try {
      const res = await axios.post('/api/village/game/collect');
      if (res.data?.status === 'success') {
        setHarvestNotification(`+${res.data.collected_gold} Gold · +${res.data.collected_spark} Spark`);
        setTimeout(() => setHarvestNotification(null), 3500);
        await fetchAllData();
      }
    } catch (err) {
      console.warn('Harvest error:', err);
    }
  };

  const selectedAgent = councilAgents.find((a) => a.id === selectedAgentId) || councilAgents[0];
  const selectedMeta = AGENT_META[selectedAgentId] || { fn: 'execute_task', fields: [] };

  const filteredEvents = events.filter((evt) => {
    if (filterAgent && evt.source_agent !== filterAgent && evt.target_agent !== filterAgent) return false;
    if (filterType && !evt.event_type.toLowerCase().includes(filterType.toLowerCase())) return false;
    return true;
  });

  const navItems = [
    { id: 'council', label: 'Council', icon: Users, count: councilAgents.length || 12 },
    { id: 'tasks', label: 'Tasks', icon: ListChecks, count: councilTasks.length },
    { id: 'factory', label: 'Factory', icon: Wrench, count: activeJobs.length },
    { id: 'bus', label: 'Event Bus', icon: Terminal, count: events.length },
    { id: 'map', label: 'Village Map', icon: MapIcon, count: null }
  ];

  const inputStyle = {
    width: '100%',
    boxSizing: 'border-box',
    background: OS.inputBg,
    border: `1px solid ${OS.inputBorder}`,
    borderRadius: '6px',
    padding: '7px 10px',
    color: OS.text,
    fontSize: '13px',
    outline: 'none'
  };

  return (
    <div style={{
      background: OS.bg,
      color: OS.text,
      minHeight: 'calc(100vh - 56px)',
      display: 'flex',
      flexDirection: 'column',
      fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    }}>
      {/* OS TOP STATUS BAR */}
      <div style={{
        height: '44px',
        background: OS.sidebar,
        borderBottom: `1px solid ${OS.border}`,
        padding: '0 20px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '16px',
        fontSize: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontWeight: 700, color: OS.text, fontSize: '13px' }}>OneBuk OS</span>
          <span style={{ color: OS.subtle }}>/</span>
          <span style={{ color: OS.muted }}>Agent Village</span>
          <span style={{ color: OS.subtle }}>·</span>
          <span style={{ color: OS.text, fontWeight: 500 }}>{activeTopicLabel} ({activeConceptId})</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', color: OS.muted }}>
          {telemetry && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
              <span>CPU {telemetry.cpu_percent}%</span>
              <span>RAM {telemetry.ram_percent}%</span>
              <span style={{ color: statusColor(telemetry.thermal_state), fontWeight: 600 }}>
                {telemetry.temperature_c}°C {telemetry.thermal_state}
              </span>
            </div>
          )}

          <button
            onClick={handleRunBenchmark}
            disabled={benchmarking}
            style={{
              background: OS.card,
              border: `1px solid ${OS.border}`,
              color: OS.text,
              padding: '5px 11px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 500,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '5px'
            }}
          >
            <Zap size={12} />
            {benchmarking ? 'Running...' : 'Benchmark'}
          </button>

          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            style={{
              background: 'transparent',
              border: `1px solid ${OS.border}`,
              color: autoRefresh ? OS.activeDot : OS.muted,
              padding: '5px 10px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 500,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '5px'
            }}
          >
            <RefreshCw size={12} />
            {autoRefresh ? 'Live' : 'Paused'}
          </button>
        </div>
      </div>

      {/* BENCHMARK STRIP (WHEN RUN) */}
      {benchmarkResult && (
        <div style={{
          background: OS.card,
          borderBottom: `1px solid ${OS.border}`,
          padding: '8px 20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: '12px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <span style={{ color: OS.activeDot, fontWeight: 600 }}>
              Cycle: {benchmarkResult.total_latency_ms}ms / {benchmarkResult.budget_ms}ms
            </span>
            <span style={{ color: OS.muted }}>
              {Object.entries(benchmarkResult.stages || {}).map(([k, v]) => `${k}: ${v}ms`).join(' · ')}
            </span>
          </div>
          <button
            onClick={() => setBenchmarkResult(null)}
            style={{ background: 'transparent', border: 'none', color: OS.muted, cursor: 'pointer', fontSize: '12px' }}
          >
            Dismiss
          </button>
        </div>
      )}

      {/* OS WORKSPACE SHELL */}
      <div style={{
        flex: 1,
        display: 'grid',
        gridTemplateColumns: activeView === 'council' ? '196px minmax(0, 1fr) 330px' : '196px minmax(0, 1fr)'
      }}>
        {/* LEFT OS SIDEBAR */}
        <aside style={{
          background: OS.sidebar,
          borderRight: `1px solid ${OS.border}`,
          padding: '16px 10px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between'
        }}>
          <div>
            <div style={{ fontSize: '12px', fontWeight: 600, color: OS.subtle, padding: '0 10px 8px 10px' }}>
              Workspace
            </div>
            <nav style={{ display: 'flex', flexDirection: 'column', gap: '3px' }}>
              {navItems.map((item) => {
                const Icon = item.icon;
                const active = activeView === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveView(item.id)}
                    style={{
                      width: '100%',
                      textAlign: 'left',
                      padding: '8px 10px',
                      borderRadius: '6px',
                      border: 'none',
                      background: active ? OS.card : 'transparent',
                      color: active ? OS.text : OS.muted,
                      fontWeight: active ? 600 : 500,
                      fontSize: '13px',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      boxShadow: active ? '0 1px 2px rgba(0,0,0,0.04)' : 'none'
                    }}
                  >
                    <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <Icon size={15} color={active ? OS.accent : OS.muted} />
                      {item.label}
                    </span>
                    {item.count !== null && (
                      <span style={{ fontSize: '12px', color: OS.subtle }}>{item.count}</span>
                    )}
                  </button>
                );
              })}
            </nav>
          </div>

          <div style={{ padding: '12px 10px 0 10px', borderTop: `1px solid ${OS.border}`, fontSize: '12px', color: OS.muted }}>
            <div style={{ color: OS.text, fontWeight: 600 }}>12 Agents Online</div>
            <div style={{ marginTop: '2px' }}>Student #{activeStudentId}</div>
          </div>
        </aside>

        {/* CENTER OS WORKSPACE */}
        <main style={{ padding: '20px 24px', overflowY: 'auto' }}>
          {/* VIEW 1: COUNCIL */}
          {activeView === 'council' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                  <h2 style={{ margin: 0, fontSize: '15px', fontWeight: 600, color: OS.text }}>Council Agents</h2>
                  <span style={{ fontSize: '12px', color: OS.muted }}>Select an agent to inspect or run</span>
                </div>

                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fill, minmax(225px, 1fr))',
                  gap: '10px'
                }}>
                  {councilAgents.map((agent) => {
                    const active = selectedAgentId === agent.id;
                    const dot = statusColor(agent.status);
                    return (
                      <div
                        key={agent.id}
                        onClick={() => setSelectedAgentId(agent.id)}
                        style={{
                          cursor: 'pointer',
                          background: OS.card,
                          border: `1px solid ${active ? OS.accent : OS.border}`,
                          boxShadow: active ? '0 0 0 1px #3B6E5C' : '0 1px 2px rgba(34,37,42,0.03)',
                          borderRadius: '8px',
                          padding: '12px 14px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: '10px'
                        }}
                      >
                        <div style={{ minWidth: 0 }}>
                          <div style={{ fontSize: '13px', fontWeight: 600, color: OS.text, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            {agent.name}
                          </div>
                          <div style={{ fontSize: '12px', color: OS.muted, marginTop: '2px' }}>
                            {agent.building} · {agent.total_tasks_executed} runs
                          </div>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
                          <span style={{ fontSize: '12px', color: OS.subtle }}>{agent.latency_ms}ms</span>
                          <span style={{ width: '7px', height: '7px', borderRadius: '99px', background: dot }} title={agent.status} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* RECENT TASKS COMPACT LIST */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                  <h3 style={{ margin: 0, fontSize: '14px', fontWeight: 600, color: OS.text }}>Recent Chat → Village Tasks</h3>
                  <button
                    onClick={() => setActiveView('tasks')}
                    style={{ background: 'transparent', border: 'none', color: OS.accent, fontSize: '12px', fontWeight: 600, cursor: 'pointer' }}
                  >
                    View all
                  </button>
                </div>

                <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', overflow: 'hidden' }}>
                  {councilTasks.length === 0 ? (
                    <div style={{ padding: '16px', fontSize: '13px', color: OS.muted }}>No tasks recorded yet.</div>
                  ) : (
                    councilTasks.slice(0, 5).map((t, idx) => (
                      <div
                        key={t.task_id}
                        style={{
                          padding: '10px 14px',
                          borderTop: idx > 0 ? `1px solid ${OS.border}` : 'none',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: '12px',
                          fontSize: '12px'
                        }}
                      >
                        <div style={{ minWidth: 0, display: 'flex', alignItems: 'center', gap: '10px' }}>
                          <span style={{ fontFamily: 'monospace', color: OS.subtle }}>{t.task_id}</span>
                          <span style={{ color: OS.text, fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '340px' }}>
                            {t.request_text}
                          </span>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexShrink: 0 }}>
                          <span style={{ color: OS.muted }}>{t.selected_agent}</span>
                          <span style={{ color: statusColor(t.status), fontWeight: 600 }}>{t.status}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          )}

          {/* VIEW 2: FULL TASKS TABLE */}
          {activeView === 'tasks' && (
            <div>
              <h2 style={{ margin: '0 0 12px 0', fontSize: '15px', fontWeight: 600, color: OS.text }}>
                Chat → Village Task History
              </h2>
              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', overflow: 'hidden' }}>
                {councilTasks.length === 0 ? (
                  <div style={{ padding: '20px', fontSize: '13px', color: OS.muted }}>No tasks recorded yet.</div>
                ) : (
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
                    <thead>
                      <tr style={{ textAlign: 'left', color: OS.muted, borderBottom: `1px solid ${OS.border}`, background: OS.sidebar }}>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Task ID</th>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Request</th>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Concept</th>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Agent</th>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Status</th>
                        <th style={{ padding: '10px 14px', fontWeight: 600 }}>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {councilTasks.map((t) => {
                        const route = t.output_reference?.route;
                        return (
                          <tr key={t.task_id} style={{ borderBottom: `1px solid ${OS.border}` }}>
                            <td style={{ padding: '10px 14px', fontFamily: 'monospace', fontSize: '12px', color: OS.subtle }}>{t.task_id}</td>
                            <td style={{ padding: '10px 14px', color: OS.text }}>{t.request_text}</td>
                            <td style={{ padding: '10px 14px', color: OS.muted }}>{t.concept_id || '—'}</td>
                            <td style={{ padding: '10px 14px', color: OS.muted }}>{t.selected_agent}</td>
                            <td style={{ padding: '10px 14px', color: statusColor(t.status), fontWeight: 600, fontSize: '12px' }}>{t.status}</td>
                            <td style={{ padding: '10px 14px' }}>
                              {route ? (
                                <button
                                  onClick={() => navigate(route)}
                                  style={{
                                    background: OS.accent,
                                    color: OS.accentText,
                                    border: 'none',
                                    borderRadius: '5px',
                                    padding: '4px 10px',
                                    fontSize: '12px',
                                    fontWeight: 500,
                                    cursor: 'pointer',
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                >
                                  Open <ArrowRight size={12} />
                                </button>
                              ) : (
                                <span style={{ color: OS.subtle, fontSize: '12px' }}>—</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}

          {/* VIEW 3: ACTIVITY FACTORY */}
          {activeView === 'factory' && (
            <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: '20px', alignItems: 'start' }}>
              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '16px' }}>
                <h2 style={{ margin: '0 0 12px 0', fontSize: '14px', fontWeight: 600, color: OS.text }}>Queue Activity</h2>
                <form onSubmit={handleRequestActivity} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Type</label>
                    <select value={newReqType} onChange={(e) => setNewReqType(e.target.value)} style={inputStyle}>
                      <option value="SIMULATION">SIMULATION</option>
                      <option value="QUIZ">QUIZ</option>
                      <option value="GAME">GAME</option>
                      <option value="CHALLENGE">CHALLENGE</option>
                      <option value="EXPERIMENT">EXPERIMENT</option>
                    </select>
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Concept ID</label>
                    <input type="text" value={newReqConcept} onChange={(e) => setNewReqConcept(e.target.value)} style={inputStyle} />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Priority</label>
                    <select value={newReqPriority} onChange={(e) => setNewReqPriority(Number(e.target.value))} style={inputStyle}>
                      <option value={0}>P0 — Immediate</option>
                      <option value={1}>P1 — High</option>
                      <option value={2}>P2 — Normal</option>
                    </select>
                  </div>
                  <button
                    type="submit"
                    disabled={creatingJob}
                    style={{
                      marginTop: '4px',
                      background: OS.accent,
                      color: OS.accentText,
                      border: 'none',
                      borderRadius: '6px',
                      padding: '8px 12px',
                      fontSize: '13px',
                      fontWeight: 600,
                      cursor: 'pointer'
                    }}
                  >
                    {creatingJob ? 'Queueing...' : 'Queue Job'}
                  </button>
                </form>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '16px' }}>
                  <h3 style={{ margin: '0 0 10px 0', fontSize: '14px', fontWeight: 600, color: OS.text }}>
                    Active Jobs ({activeJobs.length})
                  </h3>
                  {activeJobs.length === 0 ? (
                    <div style={{ fontSize: '13px', color: OS.muted }}>No active jobs in queue.</div>
                  ) : (
                    activeJobs.map((job) => (
                      <div key={job.job_id} style={{
                        padding: '10px 0',
                        borderTop: `1px solid ${OS.border}`,
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        gap: '10px'
                      }}>
                        <div>
                          <div style={{ fontSize: '13px', fontWeight: 600, color: OS.text }}>{job.activity_type} · {job.concept_id}</div>
                          <div style={{ fontSize: '12px', color: OS.muted }}>{job.job_id} · P{job.priority} · {job.status}</div>
                        </div>
                        <div style={{ display: 'flex', gap: '6px' }}>
                          <button disabled={jobActionLoading === job.job_id} onClick={() => handleJobAction(job.job_id, 'prioritize')} style={{ background: OS.sidebar, border: `1px solid ${OS.border}`, borderRadius: '5px', padding: '4px 8px', fontSize: '12px', color: OS.text, cursor: 'pointer' }}>P0</button>
                          <button disabled={jobActionLoading === job.job_id} onClick={() => handleJobAction(job.job_id, job.status === 'PAUSED' ? 'resume' : 'pause')} style={{ background: OS.sidebar, border: `1px solid ${OS.border}`, borderRadius: '5px', padding: '4px 8px', fontSize: '12px', color: OS.text, cursor: 'pointer' }}>{job.status === 'PAUSED' ? 'Resume' : 'Pause'}</button>
                          <button disabled={jobActionLoading === job.job_id} onClick={() => handleJobAction(job.job_id, 'cancel')} style={{ background: OS.sidebar, border: `1px solid ${OS.border}`, borderRadius: '5px', padding: '4px 8px', fontSize: '12px', color: OS.errDot, cursor: 'pointer' }}>Cancel</button>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '16px' }}>
                  <h3 style={{ margin: '0 0 10px 0', fontSize: '14px', fontWeight: 600, color: OS.text }}>
                    Completed Activities ({completedProjects.length})
                  </h3>
                  {completedProjects.length === 0 ? (
                    <div style={{ fontSize: '13px', color: OS.muted }}>No completed activities yet.</div>
                  ) : (
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: '8px' }}>
                      {completedProjects.slice(0, 12).map((p, i) => (
                        <div key={p.activity_id || p.job_id || i} style={{ padding: '10px', borderRadius: '6px', background: OS.bg, border: `1px solid ${OS.border}` }}>
                          <div style={{ fontSize: '13px', fontWeight: 600, color: OS.text }}>{p.title || `${p.activity_type}: ${p.concept_id}`}</div>
                          <div style={{ fontSize: '12px', color: OS.muted, marginTop: '2px' }}>{p.activity_type} · {p.status}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* VIEW 4: EVENT BUS */}
          {activeView === 'bus' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 290px', gap: '20px', alignItems: 'start' }}>
              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', gap: '10px', flexWrap: 'wrap' }}>
                  <h2 style={{ margin: 0, fontSize: '14px', fontWeight: 600, color: OS.text }}>Event Stream ({filteredEvents.length})</h2>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    <select value={filterAgent} onChange={(e) => setFilterAgent(e.target.value)} style={{ ...inputStyle, width: '140px', padding: '5px 8px', fontSize: '12px' }}>
                      <option value="">All Agents</option>
                      {councilAgents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                    <input type="text" placeholder="Filter event..." value={filterType} onChange={(e) => setFilterType(e.target.value)} style={{ ...inputStyle, width: '140px', padding: '5px 8px', fontSize: '12px' }} />
                  </div>
                </div>
                <div style={{ maxHeight: '480px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '12px' }}>
                  {[...filteredEvents].reverse().map((evt) => (
                    <div key={evt.event_id} style={{ padding: '8px 10px', borderRadius: '6px', background: OS.bg, border: `1px solid ${OS.border}` }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600, color: OS.text }}>
                        <span>{evt.event_type}</span>
                        <span style={{ color: OS.subtle }}>{evt.latency_ms}ms</span>
                      </div>
                      <div style={{ color: OS.muted, marginTop: '2px' }}>{evt.source_agent} → {evt.target_agent || 'all'}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '16px' }}>
                <h3 style={{ margin: '0 0 12px 0', fontSize: '14px', fontWeight: 600, color: OS.text }}>Dispatch Event</h3>
                <form onSubmit={handleDispatchEvent} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Event Type</label>
                    <input type="text" value={dispatchType} onChange={(e) => setDispatchType(e.target.value)} style={inputStyle} />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Source</label>
                    <select value={dispatchSource} onChange={(e) => setDispatchSource(e.target.value)} style={inputStyle}>
                      {councilAgents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>Target</label>
                    <select value={dispatchTarget} onChange={(e) => setDispatchTarget(e.target.value)} style={inputStyle}>
                      <option value="all">All Agents</option>
                      {councilAgents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
                    </select>
                  </div>
                  <button
                    type="submit"
                    disabled={dispatching}
                    style={{
                      marginTop: '4px',
                      background: OS.accent,
                      color: OS.accentText,
                      border: 'none',
                      borderRadius: '6px',
                      padding: '8px 12px',
                      fontSize: '13px',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px'
                    }}
                  >
                    <Send size={13} />
                    {dispatching ? 'Sending...' : 'Send Event'}
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* VIEW 5: ISOMETRIC VILLAGE MAP */}
          {activeView === 'map' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <VillageHUD
                resources={gameState.resources}
                activeBuilders={gameState.active_builders}
                maxBuilders={gameState.max_builders}
                primedTopic={gameState.primed_topic}
                viewMode="game"
                onToggleViewMode={() => setActiveView('council')}
                onOpenRecruit={() => setIsRecruiting(true)}
                onCollectSparks={handleCollectSparks}
                onOpenArena={() => navigate('/arena')}
                onOpenBrainMap={() => navigate('/brainmap')}
                onOpenLab={() => navigate('/lab')}
              />
              {harvestNotification && (
                <div style={{ background: OS.accent, color: OS.accentText, padding: '8px 14px', borderRadius: '6px', fontSize: '13px', fontWeight: 600 }}>
                  {harvestNotification}
                </div>
              )}
              <IsometricVillageCanvas
                buildings={gameState.buildings}
                residents={gameState.residents}
                onSelectBuilding={(b) => setSelectedBuilding(b)}
                onCollectSpark={handleCollectSparks}
              />
            </div>
          )}
        </main>

        {/* RIGHT OS INSPECTOR (SHOWN IN COUNCIL VIEW) */}
        {activeView === 'council' && (
          <aside style={{
            background: OS.sidebar,
            borderLeft: `1px solid ${OS.border}`,
            padding: '20px 16px',
            display: 'flex',
            flexDirection: 'column',
            gap: '16px',
            overflowY: 'auto'
          }}>
            {selectedAgent ? (
              <>
                <div>
                  <div style={{ fontSize: '12px', color: OS.subtle, marginBottom: '4px' }}>Inspector</div>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: OS.text }}>{selectedAgent.name}</div>
                  <div style={{ fontSize: '12px', color: OS.muted, marginTop: '2px' }}>
                    {selectedAgent.building} · {selectedAgent.id}
                  </div>
                </div>

                {/* FUNCTION RUNNER */}
                <form onSubmit={handleInvokeAgent} style={{
                  background: OS.card,
                  border: `1px solid ${OS.border}`,
                  borderRadius: '8px',
                  padding: '14px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px'
                }}>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: OS.text, fontFamily: 'monospace' }}>
                    {selectedMeta.fn}()
                  </div>

                  {selectedMeta.fields.map((field) => (
                    <div key={field.key}>
                      <label style={{ display: 'block', fontSize: '12px', color: OS.muted, marginBottom: '4px' }}>
                        {field.label}
                      </label>
                      {field.type === 'select' ? (
                        <select
                          value={agentParams[field.key] ?? ''}
                          onChange={(e) => setAgentParams({ ...agentParams, [field.key]: e.target.value })}
                          style={inputStyle}
                        >
                          {field.options.map((opt) => (
                            <option key={opt} value={opt}>{opt}</option>
                          ))}
                        </select>
                      ) : field.type === 'boolean' ? (
                        <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: OS.text, cursor: 'pointer' }}>
                          <input
                            type="checkbox"
                            checked={Boolean(agentParams[field.key])}
                            onChange={(e) => setAgentParams({ ...agentParams, [field.key]: e.target.checked })}
                          />
                          Enabled
                        </label>
                      ) : (
                        <input
                          type={field.type === 'number' ? 'number' : 'text'}
                          step={field.type === 'number' ? 'any' : undefined}
                          value={agentParams[field.key] ?? ''}
                          onChange={(e) => setAgentParams({ ...agentParams, [field.key]: e.target.value })}
                          style={inputStyle}
                        />
                      )}
                    </div>
                  ))}

                  <button
                    type="submit"
                    disabled={invokeLoading}
                    style={{
                      background: OS.accent,
                      color: OS.accentText,
                      border: 'none',
                      borderRadius: '6px',
                      padding: '8px 12px',
                      fontSize: '13px',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px'
                    }}
                  >
                    <Play size={13} />
                    {invokeLoading ? 'Running...' : 'Run'}
                  </button>
                </form>

                {/* STRUCTURED OUTPUT */}
                {invokeResult && (
                  <div>
                    <div style={{ fontSize: '12px', color: OS.muted, marginBottom: '6px', display: 'flex', justifyContent: 'space-between' }}>
                      <span>Output</span>
                      <span style={{ color: invokeResult.status === 'error' ? OS.errDot : OS.activeDot, fontWeight: 600 }}>
                        {invokeResult.status === 'error' ? 'Error' : `OK (${invokeResult.latency_ms}ms)`}
                      </span>
                    </div>
                    <div style={{
                      background: OS.card,
                      border: `1px solid ${OS.border}`,
                      borderRadius: '8px',
                      padding: '10px 12px',
                      fontSize: '12px',
                      display: 'grid',
                      gap: '7px',
                      maxHeight: '220px',
                      overflowY: 'auto'
                    }}>
                      {invokeResult.status === 'error' ? (
                        <div style={{ color: OS.errDot }}>{invokeResult.error}</div>
                      ) : (
                        Object.entries(invokeResult.result || {}).map(([k, v]) => (
                          <div key={k} style={{ display: 'flex', justifyContent: 'space-between', gap: '10px', borderBottom: `1px solid ${OS.bg}`, paddingBottom: '4px' }}>
                            <span style={{ color: OS.muted }}>{k}</span>
                            <span style={{ color: OS.text, fontWeight: 500, textAlign: 'right', wordBreak: 'break-word' }}>
                              {formatValue(v)}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}

                {/* RECENT HISTORY */}
                {selectedAgent.history && selectedAgent.history.length > 0 && (
                  <div>
                    <div style={{ fontSize: '12px', color: OS.muted, marginBottom: '6px' }}>Recent Activity</div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                      {[...selectedAgent.history].reverse().slice(0, 4).map((h, i) => (
                        <div key={i} style={{
                          background: OS.card,
                          border: `1px solid ${OS.border}`,
                          borderRadius: '6px',
                          padding: '7px 10px',
                          fontSize: '12px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          gap: '8px'
                        }}>
                          <span style={{ color: OS.text }}>{h.task}</span>
                          <span style={{ color: OS.subtle, flexShrink: 0 }}>{h.latency_ms}ms</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div style={{ fontSize: '13px', color: OS.muted }}>Loading...</div>
            )}
          </aside>
        )}
      </div>

      {isRecruiting && (
        <RecruitVillagerModal
          buildings={gameState.buildings}
          onClose={() => setIsRecruiting(false)}
          onRecruit={handleRecruitVillager}
        />
      )}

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
