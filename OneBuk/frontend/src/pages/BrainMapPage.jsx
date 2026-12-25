import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import {
  ArrowLeft, RefreshCw, Send, ArrowRight, CheckCircle2, Sparkles, Brain
} from 'lucide-react';
import { useTopic } from '../context/TopicContext';

// Daylight Paper (Oat & Sage) OS Palette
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
  mastered: '#2E7D5B',
  learning: '#B45309',
  fragile: '#B91C1C',
  unstarted: '#9CA3AF'
};

const TOPIC_PRESETS = [
  { id: 'Electric Circuits', label: 'Electric Circuits' },
  { id: 'Optics', label: 'Optics' },
  { id: 'Chemical Reactions & Equations', label: 'Chemical Reactions' },
  { id: 'Magnetic Effects of Electric Current', label: 'Magnetism' },
  { id: 'all', label: 'All Concepts' }
];

const QUICK_PROMPTS = [
  'Summarize my brain state',
  'What should I learn next?',
  'Any fragile concepts?',
  'Simulate 4-week study plan',
  'How is my BKT score calculated?'
];

function nodeTone(bkt) {
  if (bkt >= 0.8) return { color: OS.mastered, label: 'Mastered', bg: '#E6EFEA' };
  if (bkt >= 0.4) return { color: OS.learning, label: 'Learning', bg: '#F7EFE2' };
  if (bkt > 0) return { color: OS.fragile, label: 'Fragile', bg: '#F8E8E8' };
  return { color: OS.unstarted, label: 'Unstarted', bg: '#EFECE6' };
}

export default function BrainMapPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { primedTopic, primeTopic, isPriming, activeContext } = useTopic();

  const studentId = activeContext?.studentId || 1;
  const activeTopic = searchParams.get('topic') || activeContext?.topicLabel || 'Electric Circuits';

  const [graphData, setGraphData] = useState({ nodes: [], edges: [], whats_next: [], acse_alerts: [] });
  const [loading, setLoading] = useState(true);
  const [selectedNodeId, setSelectedNodeId] = useState(null);

  // Digital Brain Agent Chat state
  const [chatMessages, setChatMessages] = useState([
    {
      role: 'assistant',
      text: 'Connected to Mastery Guardian, Diagnostic Arbiter, and Curriculum Lead. Click any concept node or ask about your mastery, fragile topics, or next step.',
      agents: ['student_brain']
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);

  const fetchBrainData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await axios.get('/api/brain_map_data', {
        params: { student_id: studentId, topic: activeTopic }
      });
      const data = res.data || { nodes: [], edges: [] };
      setGraphData(data);
      if (data.nodes && data.nodes.length > 0) {
        setSelectedNodeId((prev) => {
          if (prev && data.nodes.some((n) => n.id === prev)) return prev;
          const active = data.nodes.find((n) => n.is_active) || data.nodes[0];
          return active.id;
        });
      } else {
        setSelectedNodeId(null);
      }
    } catch (err) {
      console.warn('Brain map fetch error:', err);
    } finally {
      setLoading(false);
    }
  }, [studentId, activeTopic]);

  useEffect(() => {
    fetchBrainData();
  }, [fetchBrainData]);

  // Compute deterministic layered SVG layout (no clumping, zero iframe)
  const layout = useMemo(() => {
    const nodes = (graphData.nodes || []).slice(0, 28);
    const nodeIds = new Set(nodes.map((n) => n.id));
    const edges = (graphData.edges || []).filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));

    // Compute topological depth via BFS from roots
    const inDeg = {};
    const adj = {};
    nodes.forEach((n) => {
      inDeg[n.id] = 0;
      adj[n.id] = [];
    });
    edges.forEach((e) => {
      adj[e.source].push(e.target);
      inDeg[e.target] = (inDeg[e.target] || 0) + 1;
    });

    const depth = {};
    const queue = [];
    nodes.forEach((n) => {
      if (inDeg[n.id] === 0) {
        depth[n.id] = 0;
        queue.push(n.id);
      }
    });
    while (queue.length > 0) {
      const curr = queue.shift();
      for (const nxt of adj[curr] || []) {
        depth[nxt] = Math.max(depth[nxt] || 0, (depth[curr] || 0) + 1);
        inDeg[nxt]--;
        if (inDeg[nxt] <= 0) queue.push(nxt);
      }
    }
    nodes.forEach((n) => {
      if (depth[n.id] === undefined) depth[n.id] = 0;
    });

    // Group by layer
    const layers = {};
    nodes.forEach((n) => {
      const d = depth[n.id] || 0;
      if (!layers[d]) layers[d] = [];
      layers[d].push(n);
    });

    const layerKeys = Object.keys(layers).map(Number).sort((a, b) => a - b);
    const colWidth = 190;
    const rowHeight = 88;
    const padX = 110;
    const padY = 64;
    const maxRows = Math.max(1, ...layerKeys.map((k) => layers[k].length));
    const width = Math.max(680, layerKeys.length * colWidth + padX);
    const height = Math.max(360, maxRows * rowHeight + padY);

    const pos = {};
    layerKeys.forEach((layerIdx, colIdx) => {
      const list = layers[layerIdx];
      const totalH = list.length * rowHeight;
      const startY = (height - totalH) / 2 + rowHeight / 2;
      list.forEach((n, rowIdx) => {
        pos[n.id] = {
          x: padX / 2 + 60 + colIdx * colWidth,
          y: startY + rowIdx * rowHeight
        };
      });
    });

    return { nodes, edges, pos, width, height };
  }, [graphData]);

  const stats = useMemo(() => {
    const nodes = graphData.nodes || [];
    const mastered = nodes.filter((n) => n.bkt_score >= 0.8).length;
    const learning = nodes.filter((n) => n.bkt_score >= 0.4 && n.bkt_score < 0.8).length;
    const fragile = nodes.filter((n) => n.bkt_score > 0 && n.bkt_score < 0.4).length;
    const avg = nodes.length
      ? Math.round((nodes.reduce((acc, n) => acc + (n.bkt_score || 0), 0) / nodes.length) * 100)
      : 0;
    return { total: nodes.length, mastered, learning, fragile, avg };
  }, [graphData]);

  const selectedNode = (graphData.nodes || []).find((n) => n.id === selectedNodeId) || null;

  const sendBrainChat = async (textOverride = null) => {
    const text = (textOverride ?? chatInput).trim();
    if (!text || chatLoading) return;
    setChatMessages((prev) => [...prev, { role: 'user', text }]);
    if (!textOverride) setChatInput('');
    setChatLoading(true);
    try {
      const res = await axios.post('/api/brain/chat', {
        student_id: studentId,
        message: text,
        topic: activeTopic,
        concept_id: selectedNodeId
      });
      setChatMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.data.reply,
          agents: res.data.agents_used || ['student_brain'],
          latency: res.data.latency_ms
        }
      ]);
    } catch (err) {
      setChatMessages((prev) => [
        ...prev,
        { role: 'assistant', text: 'Unable to reach Digital Brain agents right now.', agents: [] }
      ]);
    } finally {
      setChatLoading(false);
    }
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
      {/* SINGLE CLEAN OS HEADER */}
      <div style={{
        minHeight: '46px',
        background: OS.sidebar,
        borderBottom: `1px solid ${OS.border}`,
        padding: '8px 20px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '12px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              background: 'transparent',
              border: 'none',
              color: OS.muted,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '5px',
              fontSize: '12px',
              fontWeight: 600,
              padding: 0
            }}
          >
            <ArrowLeft size={14} />
            Workstation
          </button>
          <span style={{ color: OS.subtle }}>/</span>
          <span style={{ fontSize: '13px', fontWeight: 700, color: OS.text, display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Brain size={15} color={OS.accent} />
            Digital Brain
          </span>
        </div>

        {/* TOPIC PILLS */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          {TOPIC_PRESETS.map((p) => {
            const active = activeTopic.toLowerCase() === p.id.toLowerCase();
            return (
              <button
                key={p.id}
                onClick={() => setSearchParams({ topic: p.id })}
                style={{
                  padding: '4px 11px',
                  borderRadius: '6px',
                  fontSize: '12px',
                  fontWeight: active ? 600 : 500,
                  cursor: 'pointer',
                  border: `1px solid ${active ? OS.accent : OS.border}`,
                  background: active ? OS.accent : OS.card,
                  color: active ? OS.accentText : OS.muted
                }}
              >
                {p.label}
              </button>
            );
          })}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {activeTopic !== 'all' && (
            primedTopic?.toLowerCase() === activeTopic.toLowerCase() ? (
              <span style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '5px',
                fontSize: '12px',
                fontWeight: 600,
                color: OS.mastered,
                background: '#E6EFEA',
                border: `1px solid ${OS.border}`,
                padding: '4px 10px',
                borderRadius: '6px'
              }}>
                <CheckCircle2 size={13} />
                Active Topic
              </span>
            ) : (
              <button
                onClick={() => primeTopic(activeTopic)}
                disabled={isPriming}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '5px',
                  fontSize: '12px',
                  fontWeight: 600,
                  background: OS.accent,
                  color: OS.accentText,
                  border: 'none',
                  padding: '5px 11px',
                  borderRadius: '6px',
                  cursor: 'pointer'
                }}
              >
                <Sparkles size={12} />
                {isPriming ? 'Priming...' : 'Set Active'}
              </button>
            )
          )}
          <button
            onClick={fetchBrainData}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '5px',
              background: OS.card,
              border: `1px solid ${OS.border}`,
              color: OS.text,
              padding: '5px 10px',
              borderRadius: '6px',
              fontSize: '12px',
              fontWeight: 500,
              cursor: 'pointer'
            }}
          >
            <RefreshCw size={12} />
            Refresh
          </button>
        </div>
      </div>

      {/* MAIN TWO-COLUMN OS WORKSPACE */}
      <div style={{
        flex: 1,
        display: 'grid',
        gridTemplateColumns: 'minmax(0, 1.65fr) 360px',
        minHeight: 0
      }}>
        {/* LEFT: DIGITAL BRAIN GRAPH & SELECTED CONCEPT INSPECTOR */}
        <div style={{ padding: '18px 22px', display: 'flex', flexDirection: 'column', gap: '16px', overflowY: 'auto' }}>
          {/* STATS BAR */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, minmax(0, 1fr))', gap: '10px' }}>
            {[
              { label: 'Concepts', value: stats.total, color: OS.text },
              { label: 'Avg Mastery', value: `${stats.avg}%`, color: OS.accent },
              { label: 'Mastered', value: stats.mastered, color: OS.mastered },
              { label: 'Learning', value: stats.learning, color: OS.learning },
              { label: 'Fragile', value: stats.fragile, color: OS.fragile }
            ].map((s) => (
              <div key={s.label} style={{ background: OS.card, border: `1px solid ${OS.border}`, borderRadius: '8px', padding: '10px 12px' }}>
                <div style={{ fontSize: '12px', color: OS.muted }}>{s.label}</div>
                <div style={{ fontSize: '18px', fontWeight: 700, color: s.color, marginTop: '2px' }}>{s.value}</div>
              </div>
            ))}
          </div>

          {/* NATIVE SVG CONCEPT GRAPH */}
          <div style={{
            background: OS.card,
            border: `1px solid ${OS.border}`,
            borderRadius: '10px',
            padding: '12px',
            overflowX: 'auto'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px', padding: '0 4px' }}>
              <span style={{ fontSize: '13px', fontWeight: 600, color: OS.text }}>Prerequisite &amp; Mastery Graph</span>
              <div style={{ display: 'flex', gap: '12px', fontSize: '12px', color: OS.muted }}>
                <span><span style={{ color: OS.mastered }}>●</span> Mastered</span>
                <span><span style={{ color: OS.learning }}>●</span> Learning</span>
                <span><span style={{ color: OS.fragile }}>●</span> Fragile</span>
                <span><span style={{ color: OS.unstarted }}>●</span> Unstarted</span>
              </div>
            </div>

            {loading ? (
              <div style={{ padding: '60px', textAlign: 'center', color: OS.muted, fontSize: '13px' }}>
                Loading Digital Brain...
              </div>
            ) : layout.nodes.length === 0 ? (
              <div style={{ padding: '60px', textAlign: 'center', color: OS.muted, fontSize: '13px' }}>
                No concepts found for this topic.
              </div>
            ) : (
              <svg width={layout.width} height={layout.height} style={{ display: 'block' }}>
                <defs>
                  <marker id="brain-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="#BEB8AC" />
                  </marker>
                </defs>

                {layout.edges.map((e, i) => {
                  const p1 = layout.pos[e.source];
                  const p2 = layout.pos[e.target];
                  if (!p1 || !p2) return null;
                  return (
                    <line
                      key={i}
                      x1={p1.x + 68}
                      y1={p1.y}
                      x2={p2.x - 72}
                      y2={p2.y}
                      stroke="#CCC6BA"
                      strokeWidth="1.5"
                      markerEnd="url(#brain-arrow)"
                    />
                  );
                })}

                {layout.nodes.map((n) => {
                  const p = layout.pos[n.id];
                  if (!p) return null;
                  const tone = nodeTone(n.bkt_score || 0);
                  const isSel = selectedNodeId === n.id;
                  const pct = Math.round((n.bkt_score || 0) * 100);
                  const shortName = n.name.length > 18 ? `${n.name.slice(0, 17)}…` : n.name;
                  return (
                    <g
                      key={n.id}
                      transform={`translate(${p.x - 68}, ${p.y - 24})`}
                      onClick={() => setSelectedNodeId(n.id)}
                      style={{ cursor: 'pointer' }}
                    >
                      <rect
                        width="136"
                        height="48"
                        rx="8"
                        fill={isSel ? tone.bg : '#FFFFFF'}
                        stroke={isSel ? OS.accent : OS.border}
                        strokeWidth={isSel ? 2 : 1}
                      />
                      <circle cx="13" cy="17" r="4" fill={tone.color} />
                      <text x="23" y="20" fontSize="12" fontWeight="600" fill={OS.text}>
                        {shortName}
                      </text>
                      <text x="13" y="37" fontSize="11" fill={OS.muted}>
                        {n.id} · {pct}%
                      </text>
                    </g>
                  );
                })}
              </svg>
            )}
          </div>

          {/* SELECTED CONCEPT DETAILS */}
          {selectedNode && (
            <div style={{
              background: OS.card,
              border: `1px solid ${OS.border}`,
              borderRadius: '10px',
              padding: '14px 16px',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '14px'
            }}>
              <div style={{ maxWidth: '640px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '15px', fontWeight: 700, color: OS.text }}>{selectedNode.name}</span>
                  <span style={{ fontSize: '12px', color: OS.muted, fontFamily: 'monospace' }}>{selectedNode.id}</span>
                  <span style={{ fontSize: '12px', fontWeight: 600, color: nodeTone(selectedNode.bkt_score || 0).color }}>
                    {Math.round((selectedNode.bkt_score || 0) * 100)}% ({nodeTone(selectedNode.bkt_score || 0).label})
                  </span>
                </div>
                <p style={{ margin: '4px 0 0 0', fontSize: '13px', color: OS.muted, lineHeight: 1.45 }}>
                  {selectedNode.description || selectedNode.definition}
                </p>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => navigate(`/learn/${selectedNode.id}`)}
                  style={{
                    background: OS.accent,
                    color: OS.accentText,
                    border: 'none',
                    borderRadius: '6px',
                    padding: '7px 12px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '5px'
                  }}
                >
                  Open Lesson <ArrowRight size={13} />
                </button>
                <button
                  onClick={() => navigate(`/simulate/${selectedNode.id}`)}
                  style={{
                    background: OS.sidebar,
                    color: OS.text,
                    border: `1px solid ${OS.border}`,
                    borderRadius: '6px',
                    padding: '7px 12px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  Simulate
                </button>
              </div>
            </div>
          )}
        </div>

        {/* RIGHT: DIGITAL BRAIN AGENT CHAT */}
        <aside style={{
          background: OS.sidebar,
          borderLeft: `1px solid ${OS.border}`,
          display: 'flex',
          flexDirection: 'column',
          height: '100%'
        }}>
          <div style={{ padding: '14px 16px', borderBottom: `1px solid ${OS.border}` }}>
            <div style={{ fontSize: '14px', fontWeight: 700, color: OS.text }}>Digital Brain Agent</div>
            <div style={{ fontSize: '12px', color: OS.muted, marginTop: '2px' }}>
              Mastery Guardian · Diagnostic · Curriculum
            </div>
          </div>

          {/* QUICK PROMPTS */}
          <div style={{ padding: '10px 14px', borderBottom: `1px solid ${OS.border}`, display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                onClick={() => sendBrainChat(q)}
                style={{
                  background: OS.card,
                  border: `1px solid ${OS.border}`,
                  borderRadius: '6px',
                  padding: '4px 8px',
                  fontSize: '12px',
                  color: OS.text,
                  cursor: 'pointer'
                }}
              >
                {q}
              </button>
            ))}
          </div>

          {/* MESSAGES */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '14px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {chatMessages.map((m, idx) => (
              <div
                key={idx}
                style={{
                  alignSelf: m.role === 'user' ? 'flex-end' : 'flex-start',
                  maxWidth: '92%',
                  background: m.role === 'user' ? OS.accent : OS.card,
                  color: m.role === 'user' ? OS.accentText : OS.text,
                  border: m.role === 'user' ? 'none' : `1px solid ${OS.border}`,
                  borderRadius: '8px',
                  padding: '9px 12px',
                  fontSize: '13px',
                  lineHeight: 1.45
                }}
              >
                <div>{m.text}</div>
                {m.role === 'assistant' && m.agents && m.agents.length > 0 && (
                  <div style={{ fontSize: '11px', color: OS.subtle, marginTop: '5px' }}>
                    {m.agents.join(' · ')}{m.latency ? ` (${m.latency}ms)` : ''}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* CHAT INPUT */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendBrainChat();
            }}
            style={{
              padding: '12px 14px',
              borderTop: `1px solid ${OS.border}`,
              display: 'flex',
              gap: '8px',
              background: OS.card
            }}
          >
            <input
              type="text"
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder="Ask about your mastery or next step..."
              style={{
                flex: 1,
                background: OS.inputBg,
                border: `1px solid ${OS.inputBorder}`,
                borderRadius: '6px',
                padding: '7px 10px',
                fontSize: '13px',
                color: OS.text,
                outline: 'none'
              }}
            />
            <button
              type="submit"
              disabled={chatLoading}
              style={{
                background: OS.accent,
                color: OS.accentText,
                border: 'none',
                borderRadius: '6px',
                padding: '7px 11px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center'
              }}
            >
              <Send size={14} />
            </button>
          </form>
        </aside>
      </div>
    </div>
  );
}
